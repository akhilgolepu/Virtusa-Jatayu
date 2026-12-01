"""python -m scripts.import_real --split dev|test --speaker S01 --refs refs.tsv [--root data]
   python -m scripts.import_real --from-recordings --speaker S01 [--root data]
   python -m scripts.import_real --split test --speaker S07 --refs refs.tsv --prompt-ids --device phone

Imports real recordings: refs.tsv has one line per clip, "<path to audio file><TAB><reference text>" (what the
speaker was asked to say, written as on the prompt card). Each clip is decoded to 16 kHz mono WAV and stored as
data/real/<split>/<speaker>/<sha8>.wav; data/real/<split>/manifest.jsonl gets {id, speaker, path, sha256, reference,
duration_s, source, imported}, and data/real/<split>/manifest.sha256 lists every clip's SHA-256.

--from-recordings takes the clips recorded on the app's /record page (data/recordings/: the prompt says whether it
is a dev or a test sentence, and carries the gold text and entries); takes marked "rerecord" are skipped.

--prompt-ids (round 14 fallback for phone voice-recorder files, m4a or mp3): the second column of refs.tsv is a prompt
id; the reference text and gold entries come from data/recordings/prompts.jsonl. Every clip goes through convert()
(ffmpeg -> 16 kHz mono 16-bit WAV, 0.5-30 s, at most 5 MB) and add_clip(), the one locked write path shared with the
remote collection server: the manifest row records the original codec and the device type.

Real TEST clips are sealed: importing them is allowed, evaluating them is not (eval/real_wer.py refuses) until the
evaluator says so. Re-importing the same audio is a no-op (same SHA-256). Round 14: a speaker never has clips in both
splits (test speakers are disjoint from dev speakers), and once the real test manifest hash is frozen (collection
closed) no test clip is added."""
from __future__ import annotations

import argparse
import csv
import fcntl
import hashlib
import json
import subprocess
import sys
import tempfile
import wave
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from jatayu import config

SPLITS = ("dev", "test")
MAX_BYTES = 5 * 1024 * 1024
MIN_S, MAX_S = 0.5, 30.0
# accepted original codecs: browser recordings (webm/opus, iOS mp4/aac, wav) and phone recorder files (m4a/aac, mp3)
CODECS = {"opus", "aac", "mp3", "pcm_s16le", "pcm_s24le", "pcm_f32le", "pcm_u8"}


class ClipRejected(ValueError):
    """An audio file that may not be stored (size, format, codec or length)."""


def convert(data: bytes) -> tuple[bytes, dict]:
    """ffmpeg -> 16 kHz mono 16-bit PCM WAV. Returns (wav bytes, {"codec", "container", "duration_s"}).
    Refuses over MAX_BYTES, an unknown container or codec, and a result under MIN_S or over MAX_S."""
    if len(data) > MAX_BYTES:
        raise ClipRejected(f"file over {MAX_BYTES // (1024 * 1024)} MB")
    if len(data) < 64:
        raise ClipRejected("not an audio file")
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "in", Path(tmp) / "out.wav"
        src.write_bytes(data)
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name:format=format_name",
                                "-of", "json", str(src)], capture_output=True, text=True, timeout=20)
        try:
            info = json.loads(probe.stdout or "{}")
        except json.JSONDecodeError:
            info = {}
        audio = [st for st in info.get("streams", []) if st.get("codec_type") == "audio"]
        if probe.returncode != 0 or not audio:
            raise ClipRejected("not an audio file")
        codec = audio[0].get("codec_name", "")
        if codec not in CODECS:
            raise ClipRejected(f"audio codec {codec!r} not accepted")
        run = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-vn",
                              "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", "-f", "wav", str(dst)],
                             capture_output=True, timeout=60)
        if run.returncode != 0 or not dst.exists():
            raise ClipRejected("could not convert the audio")
        wav = dst.read_bytes()
    with wave.open(io_bytes(wav)) as w:
        duration = w.getnframes() / w.getframerate()
    if duration < MIN_S:
        raise ClipRejected(f"clip shorter than {MIN_S} s")
    if duration > MAX_S:
        raise ClipRejected(f"clip longer than {MAX_S:g} s")
    return wav, {"codec": codec, "container": info.get("format", {}).get("format_name", ""),
                 "duration_s": round(duration, 3)}


def io_bytes(b: bytes):
    import io

    return io.BytesIO(b)


def _rows(manifest: Path) -> list[dict]:
    return [json.loads(l) for l in manifest.read_text().splitlines() if l.strip()] if manifest.exists() else []


@contextmanager
def _locked(base: Path):
    """One writer at a time per split folder (the remote server, a phone-file import and /record imports alike)."""
    base.mkdir(parents=True, exist_ok=True)
    with open(base / ".manifest.lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def test_is_closed(root: Path) -> bool:
    """True once the real test manifest hash is frozen (scripts/close_collection.py, eval/real_test.py)."""
    from eval.real_test import MANIFEST_KEY, _frozen

    return MANIFEST_KEY in _frozen(root) or (root / "remote" / "CLOSED").exists()


def check_speaker(split: str, speaker: str, root: Path) -> None:
    if not speaker.replace("-", "").replace("_", "").isalnum():
        raise ValueError("speaker id: letters, digits, - and _ only (no names)")
    other = "dev" if split == "test" else "test"
    if any(r["speaker"] == speaker for r in _rows(root / "real" / other / "manifest.jsonl")):
        raise ValueError(f"{speaker} already has {other} clips: test speakers must be disjoint from dev speakers")


def add_clip(split: str, speaker: str, wav: bytes, *, reference: str, root: Path, source: str,
             extra: dict | None = None) -> dict | None:
    """The one write path for real clips: 16 kHz mono WAV in, a manifest row out (None if this audio is already
    stored). Locked; refuses a closed test collection and a speaker who already has clips in the other split."""
    if split not in SPLITS:
        raise ValueError(f"split must be one of {SPLITS}")
    check_speaker(split, speaker, root)
    base = root / "real" / split
    with _locked(base):
        if split == "test" and test_is_closed(root):
            raise PermissionError("the real test collection is closed (its manifest hash is frozen): no new clips")
        manifest = base / "manifest.jsonl"
        rows = _rows(manifest)
        sha = hashlib.sha256(wav).hexdigest()
        if any(r["sha256"] == sha for r in rows):
            return None
        (base / speaker).mkdir(parents=True, exist_ok=True)
        rel = Path(speaker) / f"{sha[:8]}.wav"
        (base / rel).write_bytes(wav)
        with wave.open(str(base / rel)) as w:
            duration = w.getnframes() / w.getframerate()
        row = {"id": f"real-{split}-{speaker}-{sha[:8]}", "speaker": speaker, "path": str(rel), "sha256": sha,
               "reference": reference.strip(), "duration_s": round(duration, 3), "source": source, **(extra or {}),
               "imported": datetime.now().astimezone().isoformat()}
        rows.append(row)
        manifest.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        (base / "manifest.sha256").write_text("".join(f"{r['sha256']}  {r['path']}\n" for r in rows), encoding="utf-8")
    return row


def import_clips(split: str, speaker: str, refs: Path, root: Path, prompt_ids: bool = False,
                 device: str | None = None) -> list[dict]:
    """refs.tsv: "<audio file><TAB><reference text>", or with prompt_ids "<audio file><TAB><prompt id>" (the text and
    gold entries then come from the prompt list). Every file goes through convert() and add_clip()."""
    if split not in SPLITS:
        raise ValueError(f"split must be one of {SPLITS}")
    check_speaker(split, speaker, root)
    prompts = {}
    if prompt_ids:
        from jatayu.corpus import CorpusStore

        prompts = CorpusStore(root / "recordings").prompts()
    added = []
    with open(refs, encoding="utf-8", newline="") as fh:
        for src, second in csv.reader(fh, delimiter="\t"):
            extra = {"device": device} if device else {}
            if prompt_ids:
                p = prompts.get(second.strip())
                if p is None or p.get("split") != split:
                    raise ValueError(f"prompt {second.strip()!r} is not a {split} prompt")
                reference = p["text"]
                extra.update(prompt_id=p["prompt_id"], entries=p.get("entries", []))
            else:
                reference = second
            wav, info = convert(Path(src).read_bytes())
            row = add_clip(split, speaker, wav, reference=reference, root=root, source=Path(src).name,
                           extra={**extra, "codec": info["codec"]})
            if row is not None:
                added.append(row)
    return added


def import_recordings(speaker: str, root: Path, part: int | None = None, parts: int = 3) -> dict[str, int]:
    """Takes from the /record page -> data/real/<prompt split>/, with prompt id, condition and gold entries. With
    `part`, only the takes of that speaker's share of the prompts (/record?part=N), so each speaker keeps their own id."""
    from jatayu.corpus import CorpusStore, assign_parts

    store = CorpusStore(root / "recordings")
    mine = assign_parts(store.prompts(), parts) if part is not None else None
    counts = {"dev": 0, "test": 0}
    prompts = store.prompts()
    for split in SPLITS:
        for take in store.rows():
            p = prompts.get(take["prompt_id"], {})
            if p.get("split") != split or take.get("status") == "rerecord":
                continue
            if mine is not None and mine.get(take["prompt_id"]) != part:
                continue
            row = add_clip(split, speaker, (store.root / take["path"]).read_bytes(), reference=take["gold_text"],
                           root=root, source=take["path"],
                           extra={"prompt_id": take["prompt_id"], "condition": take["condition"],
                                  "entries": take["entries"], "device": "laptop (/record page)"})
            counts[split] += row is not None
    return counts


def load_real(split: str, root: Path = config.DATA_DIR, sealed_ok: bool = False) -> list[dict]:
    """Real clips with their manifest checked. Test is sealed until the evaluator releases it."""
    if split == "test" and not sealed_ok:
        raise PermissionError("real test recordings are sealed until the evaluator says so")
    base = root / "real" / split
    manifest = base / "manifest.jsonl"
    if not manifest.exists():
        return []
    rows = [json.loads(l) for l in manifest.read_text().splitlines() if l.strip()]
    for r in rows:
        if hashlib.sha256((base / r["path"]).read_bytes()).hexdigest() != r["sha256"]:
            raise ValueError(f"real {split} clip changed since import: {r['path']}")
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--split", choices=SPLITS)
    ap.add_argument("--speaker", required=True, help="an anonymous id such as S01 (never a name)")
    ap.add_argument("--refs", type=Path)
    ap.add_argument("--from-recordings", action="store_true", help="import the takes recorded on the /record page")
    ap.add_argument("--root", type=Path, default=config.DATA_DIR)
    ap.add_argument("--part", type=int, help="with --from-recordings: only this speaker's share (/record?part=N)")
    ap.add_argument("--parts", type=int, default=3)
    ap.add_argument("--prompt-ids", action="store_true", help="refs.tsv second column is a prompt id (phone files)")
    ap.add_argument("--device", choices=["phone", "laptop"], help="recorded on: stored in the manifest")
    args = ap.parse_args(argv)
    if args.from_recordings:
        if not args.speaker.replace("-", "").replace("_", "").isalnum():
            raise ValueError("speaker id: letters, digits, - and _ only (no names)")
        counts = import_recordings(args.speaker, args.root, args.part, args.parts)
        print(f"imported {counts['dev']} dev and {counts['test']} test take(s) (test is sealed)")
        return 0
    if not (args.split and args.refs):
        ap.error("--split and --refs are required unless --from-recordings")
    added = import_clips(args.split, args.speaker, args.refs, args.root, args.prompt_ids, args.device)
    print(f"imported {len(added)} new clip(s) into {args.root / 'real' / args.split}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
