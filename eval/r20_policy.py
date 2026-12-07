"""Round 20, part C1: which warning triggers can be dropped?

    python -m eval.r20_policy --step 0-round19        # prints the tables

Every set of candidate triggers is removed from the warnings of the same saved views and judged by eval.r20, so only the
warnings differ between two rows. Removing two triggers can leave an entry with no warning even if neither was ever the only
one, so the sets are tried together and not one by one. All four sets are dev sets: the choice is made on them, and the chosen
row is an optimistic estimate.

The round's rule: a candidate flags many entries (MANY or more) and is the only warning on no dangerous error in all four sets.
Of the combinations whose silent dangerous errors are no higher than now on every set, take the fewest warned entries.

KEPT lists triggers that are not offered to the rule, each with the reason. It is my decision and not the round's rule; the
tables also show what the rule alone would choose."""
from __future__ import annotations

import argparse
from itertools import combinations

from eval import r20

MANY = 20
_LIMITS = ("it checks what was done against the drug's limits or the earlier doses. No truth entry in these scenes has a wrong dose, a repeated dose "
           "or a forbidden route, so here it can only look like noise (eval.seeded_errors is the test made for it)")
KEPT = {**dict.fromkeys(("dose_out_of_range", "dose_below_range", "duplicate_dose", "repeat_too_soon", "route_not_allowed", "unit_not_allowed"), _LIMITS),
        "possible_duplicate": "when it warns it is nearly always right, and what it catches is one dose recorded as two. The scorer calls that a false entry, not a dangerous one",
        "sound_alike_drug": "it says that the system guessed the drug. Without it a wrong guess is caught only if its dose happens to be out of range"}


def candidates(ents: list[dict]) -> list[str]:
    return [k for k, r in r20.trigger_rows(ents).items() if r["entries"] >= MANY and not r.get("only_dangerous")]


def without(ents: list[dict], drop: set[str]) -> dict:
    left = [set(e["codes"]) - drop for e in ents]
    warned = sum(map(bool, left))
    bad = [(e, c) for e, c in zip(ents, left) if e["status"] in ("wrong", "false") and not e["known_gap"]]
    return {"silent": sum(not c for e, c in zip(ents, left) if e["wrong"]), "warned": warned, "per10": round(10 * warned / len(ents), 2),
            "unwarned_false": sum(not c for e, c in bad if e["status"] == "false"),
            "precision": round(sum(bool(c) for _, c in bad) / warned, 3) if warned else None, "recall": round(sum(bool(c) for _, c in bad) / len(bad), 3)}


def sweep(sets: dict[str, list[dict]], cand: list[str]) -> list[tuple[tuple, dict]]:
    """Every combination, best first: allowed ones (no new silent error on any set) before the others, then fewest warned."""
    now = {s: without(x, set()) for s, x in sets.items()}
    out = []
    for k in range(len(cand) + 1):
        for drop in combinations(cand, k):
            r = {s: without(x, set(drop)) for s, x in sets.items()}
            r["ok"] = all(r[s]["silent"] <= now[s]["silent"] for s in sets)
            r["warned"] = sum(r[s]["warned"] for s in sets)
            r["unwarned_false"] = sum(r[s]["unwarned_false"] for s in sets)
            out.append((drop, r))
    return sorted(out, key=lambda x: (not x[1]["ok"], x[1]["warned"], len(x[0])))


def table(rows: list[tuple[tuple, dict]], sets: dict[str, list[dict]]) -> str:
    n = sum(map(len, sets.values()))
    L = ["| Triggers no longer warnings | Silent dangerous errors (" + " / ".join(r20.NAMES[s] for s in sets) + ") | Warned per 10, by set | Warned per 10, all | "
         "Flag precision (header), by set | False entries with no warning | Allowed |", "|---|---|---|---|---|---|---|"]
    for drop, r in rows:
        L.append(f"| {', '.join(f'`{d}`' for d in drop) or 'none (now)'} | {' / '.join(str(r[s]['silent']) for s in sets)} | "
                 f"{' / '.join(str(r[s]['per10']) for s in sets)} | {10 * r['warned'] / n:.2f} | {' / '.join(f'{100 * r[s]['precision']:.0f}%' for s in sets)} | "
                 f"{r['unwarned_false']} | {'yes' if r['ok'] else 'no'} |")
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--step", required=True)
    a = ap.parse_args(argv)
    sets = {s: r20.measure(s, p)["entries"] for s, p in r20.load_views(a.step).items()}
    all_cand = candidates([e for x in sets.values() for e in x])
    cand = [c for c in all_cand if c not in KEPT]
    best, literal = next(r for r in sweep(sets, cand) if r[1]["ok"]), next(r for r in sweep(sets, all_cand) if r[1]["ok"])
    single = [((), sweep(sets, [])[0][1])] + [r for c in all_cand for r in sweep(sets, [c]) if r[0]]
    print("Triggers that meet both conditions: " + ", ".join(f"`{c}`" for c in all_cand) + "\n\n**One at a time**\n\n" + table(single, sets))
    print("\n**Together.** First the choice (the triggers in KEPT left alone), then the choice plus each kept trigger, then what the rule alone would choose\n\n"
          + table([best] + [r for c in all_cand if c in KEPT for r in sweep(sets, [*best[0], c]) if set(r[0]) == {*best[0], c}] + [literal], sets))
    print("\nKept on purpose:\n\n" + "\n".join(f"- `{c}`: {KEPT[c]}." for c in all_cand if c in KEPT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
