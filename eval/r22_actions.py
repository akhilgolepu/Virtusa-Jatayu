"""Round 22, part B: what a reviewer has to do per session, with and without the drug suggestion.

    python -m eval.r22_actions base A B             # steps of eval.r22, in order

Counted from the saved session views, not from a person with a stopwatch. One action is one decision the review screen demands, as in
eval.r20_actions, with the one-patient confirm of round 20 already in it:
    an entry that stays     the patient if it was carried over or is unassigned, the intent if unclear, each empty required value, each high
                            check to tick, confirm: 1 each. All the carried-over patients of a session: 1, if the view offers the one confirm
    a false entry           reject: 1
    an unknown word that stands for a real order which no other entry has:
        the suggestion is the drug that was said       take it: 1, then as an entry that stays (without the tick for the unknown drug)
        no suggestion, or a wrong one                  reject: 1, and add it by hand: the patient, the drug, the time in the recording, the
                                                       intent and each value that was said (dose, unit, route), the button, then confirm
The right drug is what was said in the lines that the segment overlaps. The reviewer is assumed to know it and never to take a wrong
suggestion; how often a person would take one is not measured here."""
from __future__ import annotations

import csv
import json
import sys

from eval import r20, r22
from eval.blind_scenes import scene_start
from eval.r22_threshold import said
from eval.scenes import RATE, predictions
from jatayu.extract import rules
from jatayu.lexicon import Lexicon

LEX = Lexicon.load()
X = rules.RulesExtractor(LEX)


def exact(text: str) -> set[str]:
    return {m.canon for m in X._mentions(rules.normalise(text), set()) if m.kind == "drug" and m.known and m.score is None}


def stays(e: dict, skip: str = "") -> int:
    high = {f["code"] for f in e["flags"] if f["severity"] == "high"} - {"field_missing", skip}
    return (e["intent"] == "unclear") + len(e["missing_required"]) + len(high) + 1


def session(name: str, scene: dict, view: dict) -> dict:
    judged, _ = r20.judge(name, scene, view)
    t0 = () if name in ("devA", "devB") else (scene_start(scene),)
    order = sorted(r20.all_entries(view), key=lambda e: (e["segment"]["start_sample"], e["segment"]["end_sample"]))
    assert [e["patient"] for e in order] == [p["patient"] for p in predictions(view, *t0)] == [j["patient"] for j in judged]
    offer = set((view.get("one_patient") or {}).get("entry_ids", []))
    r = {"actions": 0, "unknown_words": 0, "real_order": 0, "taken": 0, "by_hand": 0, "suggestions": 0, "suggestion_right": 0, "suggestion_wrong": 0}
    covered = False
    have = [(e["entry"]["drug"]["value"], e["segment"]["start_sample"]) for e, j in zip(order, judged) if j["status"] != "false" and e["entry"].get("drug")]
    for e, j in zip(order, judged):
        patient = e["basis"] in ("carry_over", "unassigned") and e["entry"]["id"] not in offer
        unknown = any(f["code"] == "drug_not_in_lexicon" for f in e["flags"])
        s = e.get("suggestion")
        a, b = e["segment"]["start_sample"], e["segment"]["end_sample"]
        truth = said(scene, a / RATE, b / RATE, exact) if unknown else set()
        missing = {d for d in truth if not any(d == v and abs(a - x) <= 30 * RATE for v, x in have)}
        r["unknown_words"] += unknown
        if s:
            r["suggestions"] += 1
            r["suggestion_right" if s["drug"] in truth else "suggestion_wrong"] += 1
        if unknown and j["status"] == "false" and missing:
            r["real_order"] += 1
            if s and s["drug"] in missing:
                r["taken"] += 1
                r["actions"] += 1 + patient + stays(e, "drug_not_in_lexicon")
                covered |= e["entry"]["id"] in offer
            else:
                r["by_hand"] += 1
                x = e["entry"]
                r["actions"] += 1 + 4 + sum(x[f]["value"] is not None for f in ("dose_value", "dose_unit", "route")) + 1 + 1
                have.append((sorted(missing)[0], a))  # added once, not again for its repeat
        elif j["status"] == "false":
            r["actions"] += 1
        else:
            r["actions"] += patient + stays(e)
            covered |= e["entry"]["id"] in offer
        if unknown and s and s["drug"] in missing:
            have.append((s["drug"], a))
    r["actions"] += covered
    return r


def main(steps: list[str]) -> int:
    rows = [{"step": t, "set": r22.NAMES[s], "scene": scene["id"], **session(s, scene, view)}
            for t in steps for s in r22.NAMES for scene, view in json.loads((r22.WORK / t / f"{s}.json").read_text())]
    with open(r22.OUT / "reviewer_actions.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("| Set | Sessions | " + " | ".join(f"Actions per session, {t}" for t in steps) + " |\n|---|---|" + "---|" * len(steps))
    for name in [*r22.NAMES.values(), "All"]:
        x = {t: [r for r in rows if r["step"] == t and name in ("All", r["set"])] for t in steps}
        print(f"| {name} | {len(x[steps[0]])} | " + " | ".join(f"{sum(r['actions'] for r in x[t]) / len(x[t]):.2f} ({sum(r['actions'] for r in x[t])})" for t in steps) + " |")
    print("\n| All sets | " + " | ".join(steps) + " |\n|---|" + "---|" * len(steps))
    for k, label in (("unknown_words", "Entries with an unknown word as the drug"), ("real_order", "... that stand for a real order which no other entry has"),
                     ("taken", "... fixed with one tap on the suggestion"), ("by_hand", "... rejected and added by hand"), ("suggestions", "Suggestions shown"),
                     ("suggestion_right", "... the drug that was said"), ("suggestion_wrong", "... another drug, or no lexicon drug was said")):
        print(f"| {label} | " + " | ".join(str(sum(r[k] for r in rows if r["step"] == t)) for t in steps) + " |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
