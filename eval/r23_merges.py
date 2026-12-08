"""Round 23, part B: false merges on every dev set, before and after the same-person merge of round 22 (commit 0ce27d3).

    python -m eval.r23_merges C D1a D2            # steps of eval.r22: just before that commit, just after it, the freeze build

The count is the one each set's own scorer makes, unchanged: eval.scenes for dev-A and dev-B (a truth entry with no entry of its own whose
words were merged into another one), eval.blind2_scenes for the others (an entry that also holds the words of another truth entry of the same
drug). Beside it: every merge that was made, and how many of them could have been false, that is, a truth entry that is followed by another one
of the same drug or procedure within the merge window."""
from __future__ import annotations

import json
import sys

from eval import blind2_scenes as b2
from eval import r20, r22
from eval import scenes as es
from jatayu.session.attribution import MERGE_S


def merges(view: dict) -> set[tuple]:
    """(kept words, merged words) with their place in the recording."""
    return {(e["segment"]["start_sample"], x["start_sample"], (e["entry"].get("drug") or e["entry"].get("procedure"))["value"], e["patient"],
             e["segment"]["transcript"], x["transcript"]) for e in r20.all_entries(view) for x in e["evidence"]}


def chances(name: str, scene: dict) -> int:
    """Pairs of truth entries of the same drug or procedure that the window could join."""
    if name in ("devA", "devB"):
        said = {}
        for u in scene["utterances"]:
            if u.get("gold"):
                said.setdefault(u["gold"], []).append((u["start_s"], u["end_s"]))
        t = [(g["name"], said.get(g["id"], [])) for g in scene["gold"]]
    else:
        line = {ln["n"]: (ln["start_s"], ln["end_s"]) for ln in scene["lines"]}
        t = [(b2.canon(x["name"]), [line[n] for n in x["lines"]]) for x in scene["truth"]]
    return sum(a[0] == b[0] and any(0 <= abs(p[0] - q[0]) <= MERGE_S for p in a[1] for q in b[1]) for i, a in enumerate(t) for b in t[i + 1:])


def count(name: str, pairs: list) -> dict:
    false, cases = 0, []
    for scene, view in pairs:
        if name in ("devA", "devB"):
            n = es.score(scene, view)["counts"]["false_merge"]
            cases += [f"{scene['id']}: {n}"] * bool(n)
        else:
            s = b2.score_scene(scene, view)
            n = s["counts"]["false_merges"]
            cases += [f"{scene['id']}: {d['false_merge']}" for d in s["details"] if "false_merge" in d]
        false += n
    return {"false": false, "cases": cases, "made": sum(len(merges(v)) for _, v in pairs), "chances": sum(chances(name, s) for s, _ in pairs)}


def main(steps: list[str]) -> int:
    views = {t: {s: json.loads((r22.WORK / t / f"{s}.json").read_text()) for s in r22.NAMES} for t in steps}
    res = {t: {s: count(s, views[t][s]) for s in r22.NAMES} for t in steps}
    print("| Set | " + " | ".join(f"False merges, {t}" for t in steps) + " | " + " | ".join(f"Merges made, {t}" for t in steps) + " | Pairs that could be merged falsely |")
    print("|---|" + "---|" * (2 * len(steps) + 1))
    for s, label in r22.NAMES.items():
        print(f"| {label} | " + " | ".join(f"**{res[t][s]['false']}**" for t in steps) + " | " + " | ".join(str(res[t][s]["made"]) for t in steps) + f" | {res[steps[0]][s]['chances']} |")
    print("| All | " + " | ".join(f"**{sum(x['false'] for x in res[t].values())}**" for t in steps) + " | " + " | ".join(str(sum(x["made"] for x in res[t].values())) for t in steps)
          + f" | {sum(x['chances'] for x in res[steps[0]].values())} |")
    for t in steps:
        print(f"\nFalse merges at {t}: " + ("; ".join(c for x in res[t].values() for c in x["cases"]) or "none"))
    for a, b in zip(steps, steps[1:]):
        print(f"\nMerges that differ, {a} -> {b}:\n")
        rows = []
        for s in r22.NAMES:
            for (scene, v), (_, w) in zip(views[a][s], views[b][s]):
                for sign, only in (("gone", merges(v) - merges(w)), ("new", merges(w) - merges(v))):
                    rows += [f"| {sign} | {r22.NAMES[s]}, {scene['id']} | {m[2]} | {m[3] or 'Unassigned'} | {m[4]} | {m[5]} |" for m in sorted(only)]
        print("\n".join(["| | Scene | Entry | Patient | Kept words (ASR) | Merged words (ASR) |", "|---|---|---|---|---|---|", *rows]) if rows else "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
