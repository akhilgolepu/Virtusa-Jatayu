"""Round 20, part C2: how many things a reviewer has to do per session, before and after the one-patient confirm.

    python -m eval.r20_actions --step C2

Counted from the saved session views, not from a person with a stopwatch. One action is one decision that the review screen
demands before the entry is settled:
    a false entry      reject (1), nothing else
    any other entry    the patient, if it was carried over or is unassigned (1) + the intent, if unclear (1) + every required value
                       that is empty (1 each: enter it or mark it unknown) + every high check to tick (1 each) + confirm (1)
Before: one patient action per entry. After: if the view offers the one confirm, 1 for all the entries it covers. What is wrong in
an entry and has to be edited is not counted: it is the same before and after.

The important number is the last one: entries that the one confirm would put on the wrong patient."""
from __future__ import annotations

import argparse
import csv

from eval import r20
from eval.scenes import predictions
from eval.blind_scenes import scene_start


def rows_of(name: str, pairs: list) -> list[dict]:
    out = []
    for scene, view in pairs:
        judged, _ = r20.judge(name, scene, view)
        t0 = (scene_start(scene),) if name.startswith("blind") else ()
        order = sorted(r20.all_entries(view), key=lambda e: (e["segment"]["start_sample"], e["segment"]["end_sample"]))  # as in predictions()
        assert [e["patient"] for e in order] == [p["patient"] for p in predictions(view, *t0)] == [j["patient"] for j in judged]
        offer = set((view.get("one_patient") or {}).get("entry_ids", []))
        patient = other = covered = swept_wrong = 0
        for e, j in zip(order, judged):
            in_offer = e["entry"]["id"] in offer
            swept_wrong += in_offer and "patient" in j["wrong"]
            if j["status"] == "false":
                other += 1
                continue
            patient += e["basis"] in ("carry_over", "unassigned")
            covered += in_offer
            other += (e["intent"] == "unclear") + len(e["missing_required"]) + len({f["code"] for f in e["flags"] if f["severity"] == "high"
                                                                                  and f["code"] != "field_missing"}) + 1
        out.append({"set": r20.NAMES[name], "scene": scene["id"], "entries": len(order), "one_confirm_offered": bool(offer), "entries_it_covers": len(offer),
                    "patient_actions_before": patient, "patient_actions_after": patient - covered + bool(covered), "other_actions": other,
                    "unassigned": sum(e["basis"] == "unassigned" for e in order), "covered_with_wrong_patient": swept_wrong})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--step", required=True)
    a = ap.parse_args(argv)
    rows = [r for s, p in r20.load_views(a.step).items() for r in rows_of(s, p)]
    with open(r20.OUT / a.step / "reviewer_actions.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("| Set | Sessions | With the one confirm | Patient actions per session, before | after | All actions per session, before | after | "
          "In the sessions with the one confirm: patient actions, before | after | all actions, before | after | Entries put on the wrong patient by the one confirm |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for name in [*r20.NAMES.values(), "All"]:
        x = [r for r in rows if name in ("All", r["set"])]
        y = [r for r in x if r["one_confirm_offered"]]
        avg = lambda z, f: f"{sum(map(f, z)) / len(z):.1f}" if z else "-"  # noqa: E731
        b, f = (lambda r: r["patient_actions_before"]), (lambda r: r["patient_actions_after"])
        cells = [avg(z, g) for z in (x, y) for g in (b, f, lambda r: b(r) + r["other_actions"], lambda r: f(r) + r["other_actions"])]
        print(f"| {name} | {len(x)} | {len(y)} | " + " | ".join(cells) + f" | {sum(r['covered_with_wrong_patient'] for r in x)} of {sum(r['entries_it_covers'] for r in x)} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
