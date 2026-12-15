"""python -m eval.r27_misses [--out results/packets/round27]

Round 27, closing step: the vitals and injuries of blind vitals v1 that the one untuned speech run (results/r27-blindvitals-speech, build df49f8b)
did not find, each with the words said, the raw recogniser text and the cause. Reads saved outputs only; runs no model and changes no score.

The cause was decided by hand, by giving the reader the heard line with the misheard word put right ("repair"):
  ASR         the recogniser lost the word or the number; repaired, the reader reads it
  EXTRACTION  the words were heard right and the reader still does not read them
  PATIENT     read, but put on the wrong patient (none: it is never the first cause here)
The script refuses to write if the list and the scorer's own misses differ, or if a quote is not in the saved transcript."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import yaml

from jatayu import config

RUN = config.ROOT / "results/r27-blindvitals-speech"
SCENES = config.ROOT / "eval/scenes_blind_vitals_v1.yaml"
LOST = "Patient too: the name on line 1 was heard as \"{}\", so it would have been Unassigned."

# (scene, line, type, truth, words in the raw transcript, cause, why, second problem)
VITALS = [
    ("V1", 2, "hr", "108", "Plus 108", "ASR", "\"pulse\" heard as \"Plus\"", ""),
    ("V1", 3, "bp", "158/96", "BP150, Y8 over 96", "ASR", "158 split into \"150, Y8\"", ""),
    ("V2", 2, "bp", "122/78", "pp. 122, over 70", "ASR", "\"BP\" heard as \"pp.\", 78 as 70",
     "With only \"BP\" put right, the comma before \"over\" still blocks it; with the comma gone too it would read a wrong 122/70."),
    ("V2", 4, "hr", "114", "PoS 114", "ASR", "\"pulse\" heard as \"PoS\"", ""),
    ("V2", 4, "bp", "100/62", "BT100, although 62", "ASR", "\"BP\" heard as \"BT\", \"over\" as \"although\"", ""),
    ("V2", 4, "rr", "24", "plus 24", "ASR", "\"resps\" heard as \"plus\"", ""),
    ("V3", 2, "glucose", "54 mg/dL", "Sugar is 54 milligrams per deciliter", "EXTRACTION",
     "a number followed by \"milligrams\" or \"mg\" is taken for a drug dose, so no glucose said in mg/dL is read (\"Sugar is 54.\" is)", ""),
    ("V4", 2, "gcs", "11", "VCS11", "ASR", "\"GCS\" heard as \"VCS\"", LOST.format("Efficient one")),
    ("V4", 4, "rr", "18", "Rescrate 18", "ASR", "\"resp rate\" heard as \"Rescrate\"; it also made a false drug entry, with a warning",
     LOST.format("Efficient one")),
    ("V4", 5, "gcs", "9", "Just see as normal", "ASR", "word and number both lost", "Patient too: more than 60 s after the last name, so Unassigned. It was in the typed run."),
    ("V5", 3, "temp", "35.4 C", "Temps are the 5.4", "ASR", "35.4 heard as \"the 5.4\"", "The reader also does not take \"Temps\": \"Temps 35.4.\" is not read."),
    ("V6", 2, "temp", "39.8 C", "1039.8", "ASR", "word lost, its end joined to the number", ""),
    ("V6", 4, "bp", "82/46", "Bp80, 2 over 46", "ASR", "82 split into \"80, 2\"", ""),
    ("V6", 5, "rr", "30", "Rescs 30", "ASR", "\"resps\" heard as \"Rescs\"; it also made a false drug entry, with a warning", ""),
    ("V8", 2, "spo2", "91", "Zach's 89, sorry, 91", "ASR", "\"sats\" heard as \"Zach's\"",
     "Extraction too: \"Sats 89, sorry, 91.\" reads 89, the corrected value. " + LOST.format("Haitian one")),
    ("V8", 4, "rr", "38", "Press 38", "ASR", "\"resps\" heard as \"Press\"", LOST.format("Haitian one")),
    ("V8", 6, "rr", "26", "rest now 26", "ASR", "\"resps\" heard as \"rest\", which the reader leaves out on purpose (too common)",
     "Patient too: more than 60 s after the last name, so Unassigned. It was in the typed run."),
]
INJURIES = [
    ("V2", 1, "injury", "graze right elbow", "grazed to the right elbow", "ASR", "\"graze\" heard as \"grazed\"; \"graze to the right elbow\" is read", ""),
    ("V2", 3, "injury", "pain left hip", "pain in the left hip", "EXTRACTION", "pain with a body site is not one of the injury forms", ""),
    ("V4", 1, "injury", "laceration back head", "lascivation to the back of the head", "ASR + EXTRACTION",
     "\"laceration\" heard as \"lascivation\"; with the right word the reader gives the wrong site, \"back\" for \"back of the head\" (as in the typed run)",
     LOST.format("Efficient one")),
    ("V5", 6, "injury", "pain right wrist", "Pain 4 out of 10 in the right wrist", "EXTRACTION",
     "pain with a body site is not one of the injury forms; only the pain score was read", ""),
    ("V7", 1, "injury", "burn left hand and forearm", "left hand and forearm", "EXTRACTION",
     "only \"left hand\" was read; the second site, the forearm, was dropped, so the scorer counts it as not found", ""),
]


def rows() -> list[dict]:
    said = {s["id"].split("_")[0]: {n: text for n, _, _, text in s["lines"]} for s in yaml.safe_load(SCENES.read_text())["scenes"]}
    raw = {p.name.split("_")[0]: json.loads(p.read_text()) for p in sorted((RUN / "raw").glob("*.json"))}
    out = []
    for kind, items in (("vital", VITALS), ("injury", INJURIES)):
        for n, (scene, line, typ, truth, words, cause, why, also) in enumerate(items, 1):
            heard = [g["transcript"] for g in raw[scene]["segments"] if words in g["transcript"]]
            if len(heard) != 1:
                raise SystemExit(f"{scene} line {line}: {words!r} is in {len(heard)} transcripts")
            out.append({"n": n, "kind": kind, "scene": scene, "line": line, "type": typ, "truth": truth, "said": said[scene][line],
                        "raw_asr": heard[0], "words": words, "cause": cause, "why": why, "also": also})
    return out


def check(found: list[dict]) -> None:
    scores = json.loads((RUN / "scores.json").read_text())
    with (RUN / "vitals.csv").open() as f:
        missed = Counter((r["scene"].split("_")[0], json.loads(r["lines"])[-1], r["type"], r["truth"]) for r in csv.DictReader(f) if r["found"] == "False")
    missed += Counter((r["scene"].split("_")[0], r["lines"][-1], "injury", r["truth"]) for r in scores["injury_rows"] if not r["found"])
    listed = Counter((r["scene"], r["line"], r["type"], r["truth"]) for r in found)
    if missed != listed:
        raise SystemExit(f"the scorer's misses and this list differ: {missed - listed} / {listed - missed}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=config.ROOT / "results/packets/round27")
    out = ap.parse_args(argv).out
    found = rows()
    check(found)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "blind_vitals_misses.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(found[0]))
        w.writeheader()
        w.writerows(found)
    md = ["# Blind vitals v1, first run: what was missed and why", "",
          "The one untuned speech run (build `df49f8b`, synthetic voices). **No fix was made.** Written by `eval/r27_misses.py` from the saved outputs; "
          "it checks that this list is exactly the scorer's misses and that every transcript below is the saved one. The causes were decided by hand.", "",
          "- **ASR:** the recogniser lost the word or the number. With the words as they were said, the reader reads it (exceptions: last column).",
          "- **Extraction:** the words were heard right and the reader still does not read them.",
          "- **Patient:** never the first cause. Where the patient would also have been lost, the last column says so.", "",
          "| Cause | Vitals | Injuries |", "|---|---|---|"]
    count = Counter((r["kind"], r["cause"]) for r in found)
    for c in ("ASR", "EXTRACTION", "ASR + EXTRACTION", "PATIENT"):
        md.append(f"| {c.capitalize() if c not in ('ASR', 'ASR + EXTRACTION') else c.replace('EXTRACTION', 'extraction')} | {count['vital', c]} | {count['injury', c]} |")
    md.append(f"| **Total** | **{len(VITALS)}** | **{len(INJURIES)}** |")
    for kind, title in (("vital", "## The 17 missed vitals"), ("injury", "## The 5 missed injuries")):
        md += ["", title, "", "| # | Scene, line | Truth | Said | Raw ASR text | Cause | Why | Also |", "|---|---|---|---|---|---|---|---|"]
        md += [f"| {r['n']} | {r['scene']} line {r['line']} | {'' if kind == 'injury' else r['type'] + ' '}{r['truth']} | {r['said']} | {r['raw_asr']} | **{r['cause']}** | {r['why']} | {r['also'] or '—'} |"
               for r in found if r["kind"] == kind]
    (out / "blind_vitals_misses.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(dict(count))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
