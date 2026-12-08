"""Round 24: merge recall, false merges and silent dangerous errors on every dev set, step by step.

    python -m eval.r24_merges r23-final r24-name r24-cue      # steps of eval.r22

Every count is made by the sets' own scorers, unchanged. Merge recall: of the real orders that were said more than once and were found, how many
are one entry."""
from __future__ import annotations

import json
import sys

from eval import blind2_scenes as b2
from eval import r20, r22, r23_merges
from eval import scenes as es


def recall(name: str, pairs: list) -> tuple[int, int]:
    a, b = ("repeat_merged_correctly", "repeated_matched") if name in ("devA", "devB") else ("merged_correctly", "merge_expected")
    cs = [(es.score if name in ("devA", "devB") else b2.score_scene)(s, v)["counts"] for s, v in pairs]
    return sum(c[a] for c in cs), sum(c[b] for c in cs)


def flagged(pairs: list) -> int:
    return sum(any(f["code"] == "possible_duplicate" for f in e["flags"]) for _, v in pairs for e in r20.all_entries(v))


def main(steps: list[str]) -> int:
    views = {t: {s: json.loads((r22.WORK / t / f"{s}.json").read_text()) for s in r22.NAMES} for t in steps}
    print("| Set | Step | Merge recall | False merges | Merges made | Entries flagged possible_duplicate | Silent dangerous errors | Entries found | Fully correct |")
    print("|---|---|---|---|---|---|---|---|---|")
    for s, label in r22.NAMES.items():
        for t in steps:
            (a, b), c = recall(s, views[t][s]), r23_merges.count(s, views[t][s])
            m = json.loads((r22.OUT / t / "metrics.json").read_text())["columns"][label]
            print(f"| {label} | {t} | {a} of {b} | **{c['false']}** | {c['made']} | {flagged(views[t][s])} | **{m['silent_dangerous_errors']}** | {m['found']} of {m['truth']} | {m['fully_correct']['n']} |")
    for a, b in zip(steps, steps[1:]):
        print(f"\nMerges that differ, {a} -> {b}:\n")
        for s in r22.NAMES:
            for (scene, v), (_, w) in zip(views[a][s], views[b][s]):
                for sign, only in (("gone", r23_merges.merges(v) - r23_merges.merges(w)), ("new", r23_merges.merges(w) - r23_merges.merges(v))):
                    for m in sorted(only, key=str):
                        print(f"- {sign}: {r22.NAMES[s]}, {scene['id']}, {m[2]}, {m[3] or 'Unassigned'}: \"{m[4]}\" + \"{m[5]}\"")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
