"""results/packets/round17/results_tables.md from the four metric files (python -m eval.r17_report).

DEV-A synthetic (seed 16, tuned on) before and after; DEV-B synthetic (seed 17, new wording, held out) first run and after.
Aggregates and scene ids only. No number here is a headline."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from jatayu import config

R = config.ROOT / "results" / "r17-scenes"
OUT = config.ROOT / "results" / "packets" / "round17" / "results_tables.md"
RUNS = [("DEV-A before", "devA_before"), ("DEV-A after", "devA_after"), ("DEV-B first run", "devB_first"),
        ("DEV-B after", "devB_after")]


def pct(x) -> str:
    return "—" if x is None else f"{100 * x:.1f}%"


def table(head: list[str], rows: list[list]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head),
            *["| " + " | ".join(str(c) for c in r) + " |" for r in rows], ""]


def load(name: str) -> dict | None:
    p = R / name / "metrics.json"
    return json.loads(p.read_text()) if p.exists() else None


def main() -> None:
    m = {label: load(d) for label, d in RUNS}
    have = [(label, m[label]) for label, _ in RUNS if m[label]]
    L = ["# Round 17 result tables", "",
         "Every number is **DEV-A synthetic** (24 scenes, seed 16, the set the fixes were tuned on) or **DEV-B synthetic** "
         "(24 scenes, seed 17, new wording, scored before any change and once after). Synthetic Piper voices, ESC-50 fold 4 "
         "noise at 20/10/5 dB. None is a headline.", ""]
    L += ["| Run | Scenes | Gold entries | Commit |", "|---|---|---|---|"]
    for label, x in have:
        L.append(f"| {label} | {x['scenes']} | {x['total']['counts']['gold']} | `{x['commit']}` |")
    L.append("")

    def row(name, fn):
        return [name, *[fn(x["total"]) for _, x in have]]

    head = ["Measure", *[label for label, _ in have]]
    L += ["## Entries, patients, flags", ""]
    L += table(head, [
        row("Entry recall", lambda t: pct(t["recall"])),
        row("Entry precision (an unmerged repeat counts as false)", lambda t: pct(t["precision"])),
        row("Predicted entries", lambda t: t["counts"]["pred"]),
        row("False entries per minute of chatter", lambda t: f"{t['false_entries_per_chatter_minute']:.2f}"),
        row("Wrong-patient records (matched entries + extra copies)", lambda t: t["wrong_patient"]),
        row("…of which flagged", lambda t: t["wrong_patient"] - t["silent_wrong_patient"]),
        row("**…of which silent (no flag)**", lambda t: f"**{t['silent_wrong_patient']}**"),
        row("Carry-over right / wrong", lambda t: f"{t['counts'].get('attr_carry_over_correct', 0)} / {t['counts'].get('attr_carry_over_wrong', 0)}"),
        row("Left unassigned", lambda t: t["counts"].get("attr_unassigned", 0)),
        row("Flag precision, patient_assumed (share really wrong)", lambda t: pct(t["flag_precision_patient_assumed"])),
        row("…assumed-flagged entries (wrong / all)", lambda t: f"{t['counts'].get('assumed_flagged_wrong', 0)} / {t['counts'].get('assumed_flagged', 0)}"),
        row("Flag precision, any flag (matched entries with a flag that have a wrong patient, dose, unit, route or intent)",
            lambda t: pct(t["flag_precision_any"])),
        row("Matched entries with a flag / without", lambda t: f"{t['counts'].get('matched_flagged', 0)} / {t['counts'].get('matched_unflagged', 0)}"),
        row("Error rate among matched entries WITHOUT a flag", lambda t: pct(t["unflagged_error_rate"])),
        row("Intent accuracy", lambda t: pct(t["intent_accuracy"])),
        row("Drug mentions sent to the mentions list (on a real order / on a distractor / other)",
            lambda t: f"{t['counts'].get('mentions_total', 0)} ({t['counts'].get('mentions_on_clinical', 0)} / "
                      f"{t['counts'].get('mentions_on_distractor', 0)} / {t['counts'].get('mentions_on_chatter', 0)})")])

    L += ["## Per field: precision and recall", "",
          "Precision = right values / values the system gave (an extra entry's values count as wrong). Recall = right values / "
          "values in the ground truth (a missed entry's values count as missed). Intent: “unclear” counts as not given.", ""]
    for f, lab in (("name", "drug or procedure (entry)"), ("patient", "patient"), ("intent", "intent"), ("dose", "dose"),
                   ("unit", "unit"), ("route", "route")):
        pass
    L += table(["Field", *[f"{label} P / R" for label, _ in have]],
               [[lab, *[f"{pct(x['total']['fields'][f]['precision'])} / {pct(x['total']['fields'][f]['recall'])}" for _, x in have]]
                for f, lab in (("name", "entry (drug or procedure)"), ("patient", "patient"), ("intent", "intent"),
                               ("dose", "dose"), ("unit", "unit"), ("route", "route"))])
    L += table(["Accuracy among matched medications", *[label for label, _ in have]],
               [["Dose", *[pct(x["total"]["dose_accuracy"]) for _, x in have]],
                ["Unit", *[pct(x["total"]["unit_accuracy"]) for _, x in have]],
                ["**Route**", *[f"**{pct(x['total']['route_accuracy'])}**" for _, x in have]]])

    L += ["## Repeated orders (closed loop)", ""]
    L += table(head, [
        row("Repeats read (the gold entry was found)", lambda t: t["counts"].get("repeated_matched", 0)),
        row("Merged into one entry (recall)", lambda t: f"{t['counts'].get('repeat_merged_correctly', 0)} = {pct(t['merge_accuracy'])}"),
        row("Merge precision (merged utterances that really belong to that entry)",
            lambda t: f"{t['counts'].get('evidence_correct', 0)} / {t['counts'].get('evidence_total', 0)} = {pct(t['merge_precision'])}"),
        row("Orders absorbed into the wrong entry (false merges)", lambda t: t["false_merges"]),
        row("Repeats left as a second entry", lambda t: t["counts"].get("false_unmerged_repeat", 0))])
    cats = sorted({k.removeprefix("unmerged_why_") for _, x in have for k in x["total"]["counts"] if k.startswith("unmerged_why_")})
    nice = {"route": "route differs (one not read)", "dose": "dose differs", "unit": "unit differs", "patient": "patient differs",
            "same_key_outside_window_or_patient_between": "same order but a patient was named in between, or over 20 s"}

    def label(c):
        return " + ".join(nice.get(p, p) for p in [c] if c in nice) or c.replace("_", " + ") + " differ"
    L += ["Why a repeat stayed a second entry (the second entry's fields against the first's):", ""]
    L += table(["Category", *[lab for lab, _ in have]],
               [[label(c), *[x["total"]["counts"].get(f"unmerged_why_{c}", 0) for _, x in have]] for c in cats])

    L += ["## 20 s merge against 60 s carry-over (precedence cases)", ""]
    prec_keys = sorted({k for _, x in have for k in x["total"]["precedence"]})
    L += table(["Case", *[lab for lab, _ in have]],
               [[k.replace("_", " "), *[x["total"]["precedence"].get(k, 0) for _, x in have]] for k in prec_keys])

    for tag, d in (("DEV-A after", "devA_after"), ("DEV-B after", "devB_after"), ("DEV-B first run", "devB_first")):
        p = R / d / "per_scene.csv"
        if p.exists():
            rows = list(csv.DictReader(open(p, newline="")))
            L += [f"## Per scene, {tag}", ""]
            L += table(["Scene", "s", "Patients", "Speakers", "Noise", "SNR", "Gold", "Matched", "Predicted", "Wrong patient",
                        "Silent", "Mentions", "Route right / meds", "Repeats merged / read"],
                       [[r["scene"], r["duration_s"], r["patients"], r["speakers"], r["noise"], r["snr_db"], r["gold"], r["matched"],
                         r["pred"], r["wrong_patient"], r.get("silent_wrong_patient", ""), r.get("mentions", ""),
                         f"{r.get('route_correct', '')} / {r.get('meds_matched', '')}",
                         f"{r.get('repeat_merged', '')} / {r.get('repeated_matched', '')}"] for r in rows])
            L += ["Wrong patient here counts matched entries only; the totals above also include extra copies of a real dose.", ""]
    OUT.write_text("\n".join(L), encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
