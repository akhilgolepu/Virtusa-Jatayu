"""results/packets/round18/{first_run_tables.md,part_b_tables.md} from the saved metrics (python -m eval.r18_report). No scoring here."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from jatayu import config

R = config.ROOT / "results"
OUT = R / "packets" / "round18"
NUM = ["truth_entries", "entries_found", "correct", "right_but_incomplete", "wrong_entries", "missed", "predicted",
       "false_entries_headline", "false_known_gap_negation", "false_known_gap_vitals", "false_unmerged_repeat",
       "wrong_patient_flagged", "wrong_patient_silent", "wrong_drug_flagged", "wrong_drug_silent", "wrong_dose_flagged",
       "wrong_dose_silent", "wrong_unit_flagged", "wrong_unit_silent", "wrong_route_flagged", "wrong_route_silent", "route_missing",
       "merge_expected", "merged_correctly", "false_merges", "silent_dangerous_errors", "mentions"]


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *["| " + " | ".join(str(c) for c in r) + " |" for r in rows], ""]


def pct(n, d):
    return "n/a" if not d else f"{100 * n / d:.1f}%"


def first_run() -> list[str]:
    rows = list(csv.DictReader(open(R / "r18-blind" / "per_scene.csv")))
    m = json.load(open(R / "r18-blind" / "metrics.json"))
    L = ["# BLIND v1, first run: per-scene tables", "",
         f"Build `{m['commit']}`, rules mode, no tuning, recogniser output not cached before this run. Evaluator file SHA-256 "
         "`76293c23f6cb90a9317c8758aeac81920129352681ca83a9e8bf0832a6ba8513`. Synthetic voices (3 per scene, one Indian-accented). "
         "Label: BLIND v1 first run. No headline.", ""]
    head = ["Scene", "Truth", "Found", "Correct", "Right but a value missing", "Wrong", "Missed", "Predicted", "False (headline)",
            "False (known gap)", "Wrong patient fl/silent", "Wrong drug fl/silent", "Wrong dose fl/silent", "Wrong unit fl/silent",
            "Wrong route fl/silent", "Route not read", "Merged right / expected", "False merges", "Time error median / max (s)"]
    body = []
    for r in rows:
        gap = int(r["false_known_gap_negation"]) + int(r["false_known_gap_vitals"])
        body.append([r["scene"], r["truth_entries"], r["entries_found"], r["correct"], r["right_but_incomplete"], r["wrong_entries"],
                     r["missed"], r["predicted"], r["false_entries_headline"], gap,
                     f"{r['wrong_patient_flagged']}/{r['wrong_patient_silent']}", f"{r['wrong_drug_flagged']}/{r['wrong_drug_silent']}",
                     f"{r['wrong_dose_flagged']}/{r['wrong_dose_silent']}", f"{r['wrong_unit_flagged']}/{r['wrong_unit_silent']}",
                     f"{r['wrong_route_flagged']}/{r['wrong_route_silent']}", r["route_missing"],
                     f"{r['merged_correctly']} / {r['merge_expected']}", r["false_merges"],
                     f"{r['time_error_median_s']} / {r['time_error_max_s']}"])
    s = lambda k: sum(int(r[k]) for r in rows)  # noqa: E731
    body.append(["**All 9**", s("truth_entries"), s("entries_found"), s("correct"), s("right_but_incomplete"), s("wrong_entries"), s("missed"),
                 s("predicted"), s("false_entries_headline"), s("false_known_gap_negation") + s("false_known_gap_vitals"),
                 f"{s('wrong_patient_flagged')}/{s('wrong_patient_silent')}", f"{s('wrong_drug_flagged')}/{s('wrong_drug_silent')}",
                 f"{s('wrong_dose_flagged')}/{s('wrong_dose_silent')}", f"{s('wrong_unit_flagged')}/{s('wrong_unit_silent')}",
                 f"{s('wrong_route_flagged')}/{s('wrong_route_silent')}", s("route_missing"),
                 f"{s('merged_correctly')} / {s('merge_expected')}", s("false_merges"),
                 f"{m['time_error']['median_s']} / {m['time_error']['max_s']}"])
    L += table(head, body)
    L += ["fl = flagged. Wrong patient counts a wrong assigned patient (an Unassigned entry is acceptable for carry-over truths and for `only`). "
          "An entry that has a value missing is not a wrong entry; it is counted as 'right but a value missing' and is blocked at confirm.", ""]
    d = json.load(open(R / "r18-blind" / "details.json"))
    L += ["## Every miss, wrong value and false entry, by scene", ""]
    for sid, items in d.items():
        L.append(f"**{sid}**")
        for x in items:
            if x.get("result") == "missed":
                L.append(f"- missed: truth {x['truth']} (lines {x['lines']}); nearest prediction: {x['near'] or 'none'}")
            elif x.get("result") == "found" and (x["wrong"] or x["missing"] or x.get("intent_wrong")):
                L.append(f"- found, not exact: truth {x['truth']} (lines {x['lines']}); read `{x['read']}`; patient {x['patient_truth']} -> {x['patient_read']} "
                         f"({x['basis']}); wrong {x['wrong'] or '-'}, missing {x['missing'] or '-'}; flags {', '.join(x['codes'])}")
            elif "false_entry" in x:
                L.append(f"- false entry `{x['false_entry']}` ({x['category']}, lines {x['lines']}); flags {', '.join(x['codes'])}")
            elif "false_merge" in x:
                L.append(f"- false merge: {x['false_merge']}")
        L.append("")
    return L


def part_b() -> list[str]:
    runs = [("DEV-A (current build)", R / "r18-silent" / "devA" / "metrics.json", True),
            ("DEV-B (current build)", R / "r18-silent" / "devB" / "metrics.json", True),
            ("BLIND v1 (first run)", R / "r18-blind" / "metrics.json", False)]
    L = ["# Part B: silent dangerous errors, flag precision and recall, reviewer burden", "",
         "Silent dangerous error = an entry with a wrong patient, drug, dose, unit or route and NO flag (the entry's attention list is empty). "
         "A value the system left empty is **missing**, not wrong, and is counted separately. The second count excludes `intent_unclear` and time flags, "
         "which say nothing about those five fields. Metrics only; no code was changed for this.", ""]
    S = {}
    for label, p, dev in runs:
        m = json.load(open(p))
        S[label] = (m["total"]["silent_dangerous"] if dev else m["silent_dangerous"], m["total"]["counts"] if dev else m["counts"], m["commit"])
    head = ["Measure", *S]
    L += table(head, [
        ["Entries predicted", *[x[0]["entries_predicted"] for x in S.values()]],
        ["Dangerous errors (wrong patient / drug / dose / unit / route, flagged or not)", *[x[0]["dangerous_errors"] for x in S.values()]],
        ["...by field: patient / drug / dose / unit / route", *["/".join(str(x[0]["dangerous_errors_by_field"][k]) for k in ("patient", "drug", "dose", "unit", "route")) for x in S.values()]],
        ["**Silent dangerous errors (no flag at all)**", *[f"**{x[0]['silent_dangerous_errors']}**" for x in S.values()]],
        ["Silent, counting only flags that bear on a value or the patient", *[x[0]["silent_dangerous_errors_no_flag_about_values"] for x in S.values()]],
        ["Flag recall (dangerous errors that carry a flag)", *[pct(x[0]["dangerous_errors"] - x[0]["silent_dangerous_errors"], x[0]["dangerous_errors"]) for x in S.values()]],
        ["Flag precision (flagged entries that hold a dangerous error)", *[f"{100 * x[0]['flag_precision']:.1f}%" for x in S.values()]],
        ["Reviewer burden: flagged entries per 10 entries", *[x[0]["flagged_entries_per_10"] for x in S.values()]],
        ["Wrong route (a code that is wrong): flagged / unflagged", *[f"{x[0]['wrong_route_flagged']} / {x[0]['wrong_route_unflagged']}" for x in S.values()]],
        ["Missing values (dose, unit or route not read)", *[x[0]["missing_values"] for x in S.values()]],
    ])
    L += ["Flag precision here = dangerous errors that were flagged / entries that were flagged, over matched entries, extra copies under a wrong patient "
          "and entries with a wrong drug (blind: found entries and wrong-drug extras). Reviewer burden counts every predicted entry, including false ones.", "",
          "## The silent cases", ""]
    for label, (sd, _, _) in S.items():
        L.append(f"**{label}:** {sd['silent_dangerous_errors']}")
        for x in sd["silent_cases"]:
            L.append(f"- {x['scene']}, {x['entry']}: wrong {x['wrong']}. Said: {x['said']}. Read: {x['read']}. Basis {x['basis']}. Flags: none.")
        L.append("")
    L += ["## Every dangerous error, with its flags", ""]
    for label, (sd, _, _) in S.items():
        L.append(f"**{label}:** {sd['dangerous_errors']}")
        for x in sd["all_dangerous"]:
            L.append(f"- {x['scene']}, {x['entry']} ({x['origin']}): wrong {x['wrong']}; said {x['said']}; read {x['read']}; flags {', '.join(x['codes']) or 'NONE'}")
        L.append("")
    return L


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "first_run_tables.md").write_text("\n".join(first_run()), encoding="utf-8")
    (OUT / "part_b_tables.md").write_text("\n".join(part_b()), encoding="utf-8")
    (OUT / "per_scene.csv").write_text((R / "r18-blind" / "per_scene.csv").read_text())
    print(OUT)


if __name__ == "__main__":
    main()
