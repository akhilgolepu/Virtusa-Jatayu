"""Round 21, part C: what happens to each drug that was matched by sound, between two steps of eval.r21.

    python -m eval.r21_drugs <before> <after>

Only entries whose recorded drug name changed are listed. The judgement is eval.r20's: a match is CORRECT when the entry belongs to a
truth entry of that drug ("right" or "incomplete", or an unmerged repeat of it), WRONG otherwise."""
from __future__ import annotations

import json
import sys

from eval import r20, r21


def drugs(s: str, scene: dict, view: dict) -> dict:
    """(segment start, position of the drug in it) -> what was recorded, and its judgement."""
    rows, out = r20.judge(s, scene, view)[0], {}
    for e in r20.all_entries(view):
        d = e["entry"].get("drug")
        if not d or not d["span"]:
            continue
        text = e["segment"]["transcript"]
        row = next((r for r in rows if r["transcript"] == text and r["read"].split(" ")[0].lower() == str(d["value"]).split(" ")[0].lower()), None)
        ok = bool(row) and (row["status"] in ("right", "incomplete") or (row["status"] == "wrong" and "drug" not in row["wrong"])
                            or row["category"] == "unmerged_repeat")
        out[(e["segment"]["start_sample"], d["span"][0])] = {"heard": d["raw"], "drug": d["value"], "correct": ok, "warnings": e["attention"], "text": text}
    return out


def main(before: str, after: str) -> int:
    print("| Set | Scene | Heard | Before | Was it right | After | Words |\n|---|---|---|---|---|---|---|")
    lost, removed, split = {}, {}, {}
    for col, (s, prefix) in r21.COLUMNS.items():
        files = [r21.WORK / n / f"{s}.json" for n in (before, after)]
        if not all(f.exists() for f in files):
            continue
        for (scene, a), (_, b) in zip(*(json.loads(f.read_text()) for f in files)):
            if not scene["id"].startswith(prefix):
                continue
            x, y = drugs(s, scene, a), drugs(s, scene, b)
            for k, v in x.items():
                new = y.get(k)
                if new and new["drug"] == v["drug"]:
                    continue
                (lost if v["correct"] else removed).setdefault(col, []).append(v)
                print(f"| {col} | {scene['id']} | {v['heard']} | {v['drug']} | {'yes' if v['correct'] else '**no**'} | "
                      f"{new['drug'] + ', ' + ', '.join(new['warnings']) if new else 'no entry of its own (merged, or a mention)'} | {v['text']} |")
            for k, v in y.items():  # a repeat that used to merge into the entry of the drug it was matched to, and now stands alone
                if k not in x and "drug_not_in_lexicon" in v["warnings"]:
                    split.setdefault(col, []).append(v)
                    print(f"| {col} | {scene['id']} | {v['heard']} | (merged into an earlier entry) | see the words | {v['drug']}, {', '.join(v['warnings'])} | {v['text']} |")
    print("\nCorrect matches lost:", {k: len(v) for k, v in lost.items()}, sum(map(len, lost.values())))
    print("Wrong matches removed:", {k: len(v) for k, v in removed.items()}, sum(map(len, removed.values())))
    print("Merged repeats that now stand alone:", {k: len(v) for k, v in split.items()}, sum(map(len, split.values())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
