"""Import one long recording (one incident) plus its ground-truth YAML, as a scene, with split=dev. (round 18)

    python -m eval.import_recording --audio incident.m4a --truth incident.yaml [--id R01] [--offset-s 0] [--root data/scenes/real_dev]
    python -m eval.blind_scenes run   --root data/scenes/real_dev --out results/r18-real --label "REAL dev recording"

The YAML is the evaluator's scene format: either a `scenes:` list with one scene, or the scene mapping itself:

    id: R01                       # optional if --id is given
    start_clock: "14:05"          # the clock time shown by the recorder at the start of the recording
    setting: ...                  # optional
    lines:                        # [number, t, role, "what was said, as said"]; t = seconds on the recording
      - [1, 0, lead, "Patient one, aspirin three hundred milligrams by mouth."]
    truth:  [ {patient: P1, kind: drug, name: aspirin, dose: 300, unit: mg, route: PO, intent: unclear, lines: [1]} ]
    no_entry: [ {line: 4, tag: chatter} ]

`--offset-s` is how many seconds after the start of the file scene-clock 0 lies (the line times are then t + offset).
A real recording has no per-line audio, so a line's end is estimated from its word count (blind.estimate_end) and
the scene is marked `estimated_ends`; scoring overlaps use a 0.3 s margin each side. Only split dev is accepted:
test recordings are sealed. The file is decoded to 16 kHz mono; an existing id is never overwritten."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
import yaml

from eval.blind_scenes import estimate_end, sha256
from jatayu import config

ROOT = config.ROOT / "data" / "scenes" / "real_dev"
KINDS = {"drug", "procedure"}


class ImportError_(ValueError):
    pass


def load_truth(path: Path, scene_id: str | None) -> dict:
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    sc = doc["scenes"][0] if isinstance(doc, dict) and "scenes" in doc else doc
    if isinstance(doc, dict) and "scenes" in doc and len(doc["scenes"]) != 1:
        raise ImportError_("one recording, one incident: the YAML must hold exactly one scene")
    sc["id"] = scene_id or sc.get("id")
    if not sc["id"]:
        raise ImportError_("no scene id (put id: in the YAML or pass --id)")
    return sc


def validate(sc: dict, duration_s: float, offset_s: float) -> None:
    for k in ("start_clock", "lines", "truth"):
        if k not in sc:
            raise ImportError_(f"the YAML has no {k}")
    nums = [ln[0] for ln in sc["lines"]]
    if len(set(nums)) != len(nums):
        raise ImportError_("line numbers are not unique")
    ts = [ln[1] for ln in sc["lines"]]
    if ts != sorted(ts):
        raise ImportError_("line times must not go backwards")
    if ts and offset_s + ts[-1] > duration_s:
        raise ImportError_(f"the last line is at {offset_s + ts[-1]:.0f} s but the recording is {duration_s:.0f} s")
    for tr in sc["truth"]:
        if tr.get("kind") not in KINDS:
            raise ImportError_(f"truth kind must be one of {sorted(KINDS)}: {tr}")
        if not set(tr.get("lines", [])) <= set(nums) or not tr.get("lines"):
            raise ImportError_(f"truth refers to lines that do not exist: {tr}")
    for x in sc.get("no_entry", []):
        if x["line"] not in nums:
            raise ImportError_(f"no_entry refers to a line that does not exist: {x}")
    h, m = (int(v) for v in str(sc["start_clock"]).split(":"))
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ImportError_("start_clock must be HH:MM")


def decode(audio: Path, out: Path) -> float:
    r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(audio), "-ac", "1", "-ar", "16000", "-sample_fmt", "s16",
                        "-f", "wav", str(out)], capture_output=True, text=True)
    if r.returncode:
        raise ImportError_(f"ffmpeg could not read the audio: {r.stderr.strip()[:200]}")
    with wave.open(str(out)) as w:
        return w.getnframes() / w.getframerate()


def import_recording(audio: Path, truth: Path, *, split: str = "dev", scene_id: str | None = None, offset_s: float = 0.0,
                     root: Path = ROOT, date: str = "2026-12-06") -> Path:
    if split != "dev":
        raise ImportError_("only split=dev can be imported here; test recordings are sealed")
    sc = load_truth(truth, scene_id)
    root.mkdir(parents=True, exist_ok=True)
    wav = root / f"{sc['id']}.wav"
    if wav.exists():
        raise ImportError_(f"{sc['id']} is already imported; refusing to overwrite")
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / "x.wav"
        duration = decode(audio, tmp)
        validate(sc, duration, offset_s)
        wav.write_bytes(tmp.read_bytes())
    lines = []
    for n, t, role, text in sc["lines"]:
        start = offset_s + t
        lines.append({"n": n, "t": t, "role": role, "voice": None, "accent": None, "text": text, "start_s": round(start, 3),
                      "end_s": round(estimate_end(text, start), 3)})
    scene = {"id": sc["id"], "setting": sc.get("setting", ""), "noise_stated": sc.get("noise", "not stated"), "snr_db": None,
             "start_clock": str(sc["start_clock"]), "lead_in_s": offset_s, "yaml_sha256": sha256(truth),
             "audio_sha256": hashlib.sha256(Path(audio).read_bytes()).hexdigest(), "duration_s": round(duration, 1), "voices": [],
             "accents": [], "lines": lines, "truth": sc["truth"], "no_entry": sc.get("no_entry", []), "overlapping_lines": [],
             "date": date, "set": "real-dev", "split": "dev", "estimated_ends": True, "source_file": Path(audio).name}
    (root / f"{sc['id']}.json").write_text(json.dumps(scene, indent=1), encoding="utf-8")
    idx = root / "index.json"
    rows = json.loads(idx.read_text()) if idx.exists() else []
    rows.append({"id": sc["id"], "duration_s": scene["duration_s"], "split": "dev"})
    idx.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"imported {sc['id']}: {duration:.0f} s, {len(lines)} lines, {len(sc['truth'])} truth entries, split=dev -> {wav}")
    return wav


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--audio", type=Path, required=True)
    ap.add_argument("--truth", type=Path, required=True)
    ap.add_argument("--id")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--offset-s", type=float, default=0.0)
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    try:
        import_recording(a.audio, a.truth, split=a.split, scene_id=a.id, offset_s=a.offset_s, root=a.root)
    except ImportError_ as e:
        print(f"refused: {e}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
