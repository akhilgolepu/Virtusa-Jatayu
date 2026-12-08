"""Round 24: the demo lines said by 30 pairs of synthetic voices, per line, with the old and the new line 3.

    python -m eval.r24_lines run --out results/r24-lines      # 60 sessions, then the table
    python -m eval.r24_lines table --out results/r24-lines

The voice pairs are those of round 23 (seed = number of the pair). The other six lines are synthesised once per pair and used in both versions, with
the same noise, so only line 3 differs. Speech synthesis is not deterministic, so "before" is measured again and need not equal round 23.

A line is fully right if
  1, 6   its patient number is read;
  4      it is taken as somebody new;
  2, 3, 5, 7   it makes one entry with the right patient, drug, dose, unit, route and intent as spoken. "Nitrostat" is right if the chip names
         nitroglycerin. Line 5 belongs to nobody yet: Unassigned is right. The new line 3 says neither "gave" nor "given": intent "unclear" is right.
A silent dangerous error is an entry with a wrong patient, drug, dose, unit or route (a value, not an empty field) and no warning on it."""
from __future__ import annotations

import argparse
import json
import random
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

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


def judge(version: str, spans: list[tuple[float, float]], v: dict) -> dict:
    want = dict(WANT)
    want[3] = (*WANT[3][:5], "given" if version == "before" else "unclear")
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
        wrong, silent = [], False
        if n in want:
            if len(es_) != 1:
                wrong = [f"{len(es_)} entries"]
            for e in es_:
                name = e["suggested"] or e["drug"]
                bad = [f for f, w in zip(FIELDS, want[n]) if (name if f == "drug" else e[f]) != w]
                wrong += [f"no {f}" if e[f] is None else f"{f} {name if f == 'drug' else e[f]}" for f in bad]
                # an entry that stays Unassigned or has an empty field is incomplete, not wrong; a suggestion always comes with a warning
                danger = [f for f in bad if f != "intent" and e[f] is not None]
                silent |= bool(danger) and not e["warned"]
        else:
            wrong = [f"{len(es_)} entries"] * bool(es_)
            silent = any(not e["warned"] for e in es_)  # an entry that nobody said
            if n == 4 and 4 not in new:
                wrong.append("nobody new")
            if n in (1, 6) and tags[n] != {"P1" if n == 1 else "P2"}:
                wrong.append("number not read")
        out[n] = {"heard": " / ".join(heard[n]), "entries": es_, "wrong": wrong, "silent": silent}
    return out


def run(out: Path, pairs: int) -> None:
    import numpy as np

    from datagen.scenes import _noise_track, _speech
    from datagen.voices import VOICES
    from eval.blind2_scenes import INDIAN, US, gb_voices
    from jatayu.asr import Transcriber
    from jatayu.lexicon import Lexicon

    if (out / "pairs.json").exists():
        raise SystemExit(f"{out} has a run already")
    out.mkdir(parents=True, exist_ok=True)
    log_run(config.ROOT / "results", runner="eval.r24_lines", split="demo lines, synthetic", tag=out.name, n=pairs)
    asr, pool, rows = Transcriber(lexicon=Lexicon.load()), INDIAN + US + gb_voices() + VOICES, []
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
            row[version] = judge(version, [(a / 16000, (a + len(x)) / 16000) for a, x in parts], session(asr, (y * 32767).astype(np.int16)))
        rows.append(row)
        print(k, {v: [n for n, x in row[v].items() if x["wrong"]] for v in ("before", "after")}, flush=True)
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
    silent = {v: [(r["pair"], n) for r in rows for n, x in r[v].items() if x["silent"]] for v in names}
    L.append("| | **Silent dangerous errors** (entries) | " + " | ".join(str(len(silent[v])) for v in names) + " |")
    L += ["", "Every line that was not fully right:", "", "| Pair | Voices | Version | Line | Heard | What was wrong | Warning |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        for n in r["before"]:
            for v in names:
                x = r[v][n]
                if x["wrong"] and (n == "3" or v == "before" or x["heard"] != r["before"][n]["heard"] or x["wrong"] != r["before"][n]["wrong"]):
                    same = n != "3" and v == "before" and r["after"][n]["heard"] == x["heard"] and r["after"][n]["wrong"] == x["wrong"]
                    warn = "**none: silent dangerous error**" if x["silent"] else ", ".join(sorted({w for e in x["entries"] for w in e["warned"]})) or "none"
                    L.append(f"| {r['pair']} | {r['voices']['lead']} + {r['voices']['assist']} | {'both' if same else v} | {n} | {x['heard']} | {'; '.join(x['wrong'])} | {warn} |")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("part", choices=["run", "table"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pairs", type=int, default=30)
    a = ap.parse_args(argv)
    if a.part == "run":
        run(a.out, a.pairs)
    (a.out / "table.md").write_text(table(a.out), encoding="utf-8")
    print((a.out / "table.md").read_text())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
