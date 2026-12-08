"""Round 24: the demo lines said by 30 pairs of synthetic voices, per line, with the old and the new line 3.

    python -m eval.r24_lines build                              # the 60 recordings, data/scenes/demo24_lines (git-ignored), made once
    python -m eval.r24_lines run --out results/<tag>            # the current build on them, then the table
    python -m eval.r24_lines table --out results/<tag>

results/r24-lines is the first run; its recordings were not kept. Later runs use the kept ones, so two builds can be compared on the same audio.

The voice pairs are those of round 23 (seed = number of the pair). The other six lines are synthesised once per pair and used in both versions, with
the same noise, so only line 3 differs. Speech synthesis is not deterministic, so "before" is measured again and need not equal round 23.

A line is fully right if
  1, 6   its patient number is read;
  4      it is taken as somebody new;
  2, 3, 5, 7   it makes one entry with the right patient, drug, dose, unit, route and intent as spoken. "Nitrostat" is right if the chip names
         nitroglycerin. Line 5 belongs to nobody yet: Unassigned is right. The new line 3 says neither "gave" nor "given": intent "unclear" is right.
A silent dangerous error is the entry of a drug line with a wrong patient, drug, dose, unit or route (a value, not an empty field) and no warning on
it. As in eval.r20, a false entry (nobody said it) with no warning is counted apart."""
from __future__ import annotations

import argparse
import json
import random
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from eval import blind2_scenes as b2
from eval import r20
from eval import scenes as es
from eval.runlog import log_run
from jatayu import config
from jatayu.session import attribution as at
from jatayu.session.people import People

GTN = "GTN spray, four hundred micrograms, under the tongue."
NITROSTAT = "We gave patient one Nitrostat, four hundred micrograms, under the tongue."
LINES = [(1, "lead", "Patient one is the driver, with chest pain."), (7, "lead", "We gave patient one aspirin orally, three hundred milligrams."),
         (16, "assist", None), (28, "lead", "There is another woman in the car. She has a broken leg."),
         (36, "assist", "I gave morphine, five milligrams, intravenous."), (44, "lead", "Patient two is the woman in the car."),
         (50, "assist", "We gave patient two paracetamol, one gram, intravenous.")]
WANT = {2: ("P1", "aspirin", 300.0, "mg", "PO", "given"), 3: ("P1", "nitroglycerin", 400.0, "mcg", "SL", None), 5: (None, "morphine", 5.0, "mg", "IV", "given"),
        7: ("P2", "paracetamol", 1.0, "g", "IV", "given")}
AUDIO = config.DATA_DIR / "scenes" / "demo24_lines"
FIELDS = ("patient", "drug", "dose", "unit", "route", "intent")


def entry(e: dict) -> dict:
    x = e["entry"]
    s = (e.get("suggestion") or {}).get("drug")
    return {"patient": e["patient"], "drug": (x.get("drug") or x.get("procedure"))["value"], "suggested": s, "dose": (x.get("dose_value") or {}).get("value"),
            "unit": (x.get("dose_unit") or {}).get("value"), "route": (x.get("route") or {}).get("value"), "intent": e["intent"], "basis": e["basis"], "warned": e["attention"]}


def session(asr, pcm) -> dict:
    from fastapi.testclient import TestClient

    from jatayu.session.engine import Settings

    app, t0 = es.app_at(Path(tempfile.mkdtemp()), asr), datetime(2026, 12, 8, 10, 0).astimezone()
    eng = app.state.session_engine
    sid = eng.start(consent=True, settings=Settings(), started_at=t0)["session_id"]
    for i in range((len(pcm) + es.CHUNK - 1) // es.CHUNK):
        c = pcm[i * es.CHUNK:(i + 1) * es.CHUNK]
        eng.add_chunk(sid, i, es.wav_bytes(c), t0 + timedelta(seconds=30 * i), partial=len(c) < es.CHUNK)
    es.finish(eng, sid, [])
    return TestClient(app).get(f"/api/sessions/{sid}").json()


def wanted(version: str) -> dict:
    return WANT | {3: (*WANT[3][:5], "given" if version == "before" else "unclear")}


def judge(version: str, spans: list[list[float]], v: dict) -> dict:
    want = wanted(version)
    line = lambda g: max(range(7), key=lambda i: min(g["end_sample"] / 16000, spans[i][1]) - max(g["start_sample"] / 16000, spans[i][0])) + 1  # noqa: E731
    segs = sorted(v["segments"], key=lambda g: g["start_sample"])
    people, heard, tags, new = People(), {n: [] for n in range(1, 8)}, {n: set() for n in range(1, 8)}, set()
    for g in segs:
        n = line(g)
        heard[n].append(g["transcript"])
        tags[n] |= {m.patient for m in at.find_mentions(g["transcript"], 0, at.EPOCH)}
        if people.read(g["transcript"]):
            new.add(n)
    out = {}
    for n in range(1, 8):
        es_ = [entry(e) for e in r20.all_entries(v) if line(e["segment"]) == n]
        wrong = []
        if n in want:
            if len(es_) != 1:
                wrong = [f"{len(es_)} entries"]
            for e in es_:
                name = e["suggested"] or e["drug"]
                bad = [f for f, w in zip(FIELDS, want[n]) if (name if f == "drug" else e[f]) != w]
                wrong += [f"no {f}" if e[f] is None else f"{f} {name if f == 'drug' else e[f]}" for f in bad]
        else:
            wrong = [f"{len(es_)} entries"] * bool(es_)
            if n == 4 and 4 not in new:
                wrong.append("nobody new")
            if n in (1, 6) and tags[n] != {"P1" if n == 1 else "P2"}:
                wrong.append("number not read")
        out[n] = {"heard": " / ".join(heard[n]), "entries": es_, "wrong": wrong}
    return out


def unwarned(version: str, n: int, entries: list[dict]) -> tuple[list[str], list[str]]:
    """(wrong values, false entries) with no warning. The line's own entry is the one with its drug, or else the first."""
    w = wanted(version).get(n)
    own = None if w is None or not entries else next((e for e in entries if (e["suggested"] or e["drug"]) == w[1]), entries[0])
    silent = [] if own is None or own["warned"] else [f"{f} {own[f]}" for f, x in zip(FIELDS[:5], w) if own[f] not in (None, x)]
    return silent, [e["drug"] for e in entries if e is not own and not e["warned"]]


def build(pairs: int) -> None:
    import numpy as np

    from datagen.scenes import _noise_track, _speech
    from datagen.voices import VOICES
    from eval.blind2_scenes import INDIAN, US, gb_voices
    if AUDIO.exists():
        raise SystemExit(f"{AUDIO} exists: its audio is never made twice")
    AUDIO.mkdir(parents=True)
    pool, index = INDIAN + US + gb_voices() + VOICES, []
    for k in range(pairs):
        rng = random.Random(k)
        who = dict(zip(("lead", "assist"), rng.sample(pool, 2)))
        speech = [None if text is None else _speech(who[r], text) for _, r, text in LINES]
        state = rng.getstate()
        row = {"pair": k, "voices": {r: x.id for r, x in who.items()}}
        for version, text in (("before", NITROSTAT), ("after", GTN)):
            rng.setstate(state)
            parts = [(int(t * 16000), _speech(who[r], text) if x is None else x) for (t, r, _), x in zip(LINES, speech)]
            n = parts[-1][0] + len(parts[-1][1]) + 32000
            y = np.zeros(n, np.float32)
            for a, x in parts:
                y[a:a + len(x)] += x
            p, noise = float(np.mean(np.concatenate([x for _, x in parts]) ** 2)), _noise_track("engine", n, rng)
            y = y + noise * np.sqrt(p / (float(np.mean(noise ** 2)) * 100))  # 20 dB, as in round 23
            y *= 0.9 / max(0.9, float(np.abs(y).max()))
            wav = AUDIO / f"{k:02d}_{version}.wav"
            wav.write_bytes(es.wav_bytes((y * 32767).astype(np.int16)))
            row[version] = {"wav": wav.name, "sha256": b2.sha256(wav), "spans": [[a / 16000, (a + len(x)) / 16000] for a, x in parts]}
        index.append(row)
    (AUDIO / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")


def run(out: Path) -> None:
    import numpy as np

    from jatayu.asr import Transcriber
    from jatayu.lexicon import Lexicon

    if (out / "pairs.json").exists():
        raise SystemExit(f"{out} has a run already")
    out.mkdir(parents=True, exist_ok=True)
    index = json.loads((AUDIO / "index.json").read_text())
    log_run(config.ROOT / "results", runner="eval.r24_lines", split="demo lines, synthetic", tag=out.name, n=len(index))
    asr, rows = Transcriber(lexicon=Lexicon.load()), []
    for x in index:
        row = {"pair": x["pair"], "voices": x["voices"]}
        for version in ("before", "after"):
            wav = AUDIO / x[version]["wav"]
            if b2.sha256(wav) != x[version]["sha256"]:
                raise SystemExit(f"{wav} is not the recording in the index")
            row[version] = judge(version, x[version]["spans"], session(asr, np.frombuffer(wav.read_bytes()[44:], "<i2")))
        rows.append(row)
        print(x["pair"], {v: [n for n, x in row[v].items() if x["wrong"]] for v in ("before", "after")}, flush=True)
    (out / "pairs.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def table(out: Path) -> str:
    rows, names = json.loads((out / "pairs.json").read_text()), ("before", "after")
    N = len(rows)
    right = lambda v, n: sum(not r[v][n]["wrong"] for r in rows)  # noqa: E731
    L = ["| Line | Said | Before: pairs fully right | After: pairs fully right |", "|---|---|---|---|"]
    for i, (_, _, text) in enumerate(LINES, 1):
        n = str(i)
        L.append(f"| {i} | {text or f'before: {NITROSTAT}<br>after: {GTN}'} | {right('before', n)} of {N} | {right('after', n)} of {N} |")
    every = lambda v, ns: sum(all(not r[v][str(n)]["wrong"] for n in ns) for r in rows)  # noqa: E731
    L.append(f"| | **All four drug lines (2, 3, 5, 7)** | {every('before', WANT)} of {N} | {every('after', WANT)} of {N} |")
    L.append(f"| | **All seven lines** | {every('before', range(1, 8))} of {N} | {every('after', range(1, 8))} of {N} |")
    un = {v: [unwarned(v, int(n), x["entries"]) for r in rows for n, x in r[v].items()] for v in names}
    L.append("| | **Silent dangerous errors** (a wrong value, no warning) | " + " | ".join(str(sum(bool(a) for a, _ in un[v])) for v in names) + " |")
    L.append("| | False entries with no warning | " + " | ".join(str(sum(len(b) for _, b in un[v])) for v in names) + " |")
    L += ["", "Every line that was not fully right:", "", "| Pair | Voices | Version | Line | Heard | What was wrong | Warning |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        for n in r["before"]:
            for v in names:
                x = r[v][n]
                if x["wrong"] and (n == "3" or v == "before" or x["heard"] != r["before"][n]["heard"] or x["wrong"] != r["before"][n]["wrong"]):
                    same = n != "3" and v == "before" and r["after"][n]["heard"] == x["heard"] and r["after"][n]["wrong"] == x["wrong"]
                    silent, false = unwarned(v, int(n), x["entries"])
                    warn = f"**none: silent dangerous error** ({', '.join(silent)})" if silent else f"none on the false entry ({', '.join(false)})" if false else ", ".join(sorted({w for e in x["entries"] for w in e["warned"]})) or "none"
                    L.append(f"| {r['pair']} | {r['voices']['lead']} + {r['voices']['assist']} | {'both' if same else v} | {n} | {x['heard']} | {'; '.join(x['wrong'])} | {warn} |")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("part", choices=["build", "run", "table"])
    ap.add_argument("--out", type=Path)
    ap.add_argument("--pairs", type=int, default=30)
    a = ap.parse_args(argv)
    if a.part == "build":
        build(a.pairs)
        return 0
    if a.part == "run":
        run(a.out)
    (a.out / "table.md").write_text(table(a.out), encoding="utf-8")
    print((a.out / "table.md").read_text())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
