"""Round 19, part A: which entries should carry a WARNING, and which only an info label?

    python -m eval.r19_policy --views 0-baseline      # results/r19/policy_<views>.{md,json}

Every policy is applied to the same saved session views (data/r19/<name>/, written by eval.r19 step), by replacing each
entry's warning list and scoring with the unchanged scorers, so only the policy differs between two rows. All three
sets are dev sets: the choice is made on them, so the chosen row is an optimistic estimate.

A policy says two things:
  info   codes that are shown as an info label instead of a warning;
  carry  when a carried-over patient is a warning:
           all     always (the round-17 rule);
           multi   when more than one patient may be present in the session: two patients were named, or a patient tag
                   was heard whose number could not be read. With one named patient and no unread tag it is an info label;
           cue     in such a session, only on a sign of a switch: the tag is older than `gap` seconds, a switch phrase or
                   an unreadable tag was heard since the tag (or with the entry), or the drug is high-alert;
           none    never."""
from __future__ import annotations

import argparse
import copy
import json
import re
from dataclasses import dataclass
from datetime import datetime

from eval import r19
from jatayu.session import attribution as at
from jatayu.session.policy import more_than_one_patient, unread_tag

INTENT = frozenset({"intent_unclear"})
MISSING = frozenset({"field_missing"})

_SWITCH = re.compile(r"\b(?:the\s+)?(?:other|next|another)\s+(?:patient|one|guy|lady)\b|\bfor\s+the\s+\w+\s+(?:patient|one|guy|lady|man|woman|girl|boy)\b", re.I)
# drugs in the ISMP acute-care high-alert classes: opioids, IV adrenergic agonists, sedatives, anaesthetics, antiarrhythmics
HIGH_ALERT = {"morphine", "fentanyl", "ketamine", "midazolam", "diazepam", "lorazepam", "epinephrine", "norepinephrine", "dopamine",
              "amiodarone", "lidocaine", "adenosine", "magnesium sulfate", "insulin", "heparin", "propofol", "rocuronium", "succinylcholine"}


@dataclass(frozen=True)
class Policy:
    name: str
    what: str
    info: frozenset
    carry: str = "all"
    gap: float = 0.0
    unit: bool = False  # a dose number with no unit is a warning


POLICIES = [
    Policy("P0", "current: every carry-over, unclear intent, time and missing value is a flag", frozenset()),
    Policy("P1", "P0, unclear intent is an info label", INTENT),
    Policy("P2", "P1, a missing value is an info label (empty on the card, and confirm is blocked until it is filled)", INTENT | MISSING),
    Policy("P3", "P2, carry-over warned only if more than one patient may be present", INTENT | MISSING, "multi"),
    Policy("P3u", "P3, plus a warning when a dose number was read with no unit", INTENT | MISSING, "multi", unit=True),
    Policy("P3m", "P3, but a missing value stays a warning", INTENT, "multi"),
    Policy("P4-30", "P3, and then only on a switch cue, an unread tag, a high-alert drug, or a tag older than 30 s", INTENT | MISSING, "cue", 30),
    Policy("P4-15", "same, older than 15 s", INTENT | MISSING, "cue", 15),
    Policy("P4-8", "same, older than 8 s", INTENT | MISSING, "cue", 8),
    Policy("P4-4", "same, older than 4 s", INTENT | MISSING, "cue", 4),
    Policy("P5", "narrowest: carry-over is never a warning", INTENT | MISSING, "none"),
]


def carry_warns(e: dict, view: dict, p: Policy, multi: bool) -> bool:
    if p.carry in ("all", "none"):
        return p.carry == "all"
    if not multi or p.carry == "multi":
        return multi
    if (e["carry_over"] or {}).get("gap_s", 0) > p.gap or (e["entry"].get("drug") or {}).get("value") in HIGH_ALERT:
        return True
    i = e["segment"]["index"]
    texts = {s["index"]: s["transcript"] or "" for s in view["segments"]}
    since = []
    for k in range(i, -1, -1):
        since.append(texts.get(k, ""))
        if k < i and at.find_mentions(texts.get(k, ""), 0, datetime(2026, 1, 1)):
            break
    return any(unread_tag(t) or _SWITCH.search(t) for t in since)


ATTENTION = {"low_asr_confidence", "possible_duplicate", "patient_unassigned", "patient_unclear", "patient_assumed",
             "intent_unclear", "time_mismatch", "time_unclear", "route_uncertain"}


def current(e: dict) -> list[str]:
    """P0, the round-18 rule, rebuilt from the entry's flags (so later views, whose warnings are already filtered, can be swept)."""
    out = [f["code"] for f in e["flags"] if f["severity"] in ("high", "medium") or f["code"] in ATTENTION]
    if e["patient"] is None and "patient_unassigned" not in out:
        out.append("patient_unassigned")
    if e["intent"] == "unclear" and "intent_unclear" not in out:
        out.append("intent_unclear")
    return out


def apply(view: dict, p: Policy) -> dict:
    v = copy.deepcopy(view)
    multi = more_than_one_patient([g["transcript"] for g in v["segments"]])
    for e in r19.all_entries(v):
        e["attention"] = [c for c in current(e) if c not in p.info and (c != "patient_assumed" or carry_warns(e, v, p, multi))]
        if p.unit and "dose_unit" in e["missing_required"] and "dose_value" not in e["missing_required"]:
            e["attention"].append("dose_without_unit")
    return v


def sweep(name: str, policies: list[Policy] = POLICIES) -> dict:
    views = r19.load_views(name)
    return {p.name: {s: r19.measure_set(s, [(sc, apply(v, p)) for sc, v in pairs]) for s, pairs in views.items()} for p in policies}


def choose(res: dict) -> tuple[str | None, list[str]]:
    """The round's rule: fewest flagged per 10 (over the three sets together) among the policies whose silent dangerous
    errors are no higher than P0's on every set."""
    silent = lambda r, s: r[s]["silent_dangerous"]["silent_dangerous_errors"]  # noqa: E731
    ok = [n for n, r in res.items() if all(silent(r, s) <= silent(res["P0"], s) for s in r19.ROOTS)]
    return min(ok, key=lambda n: pooled(res[n])) if ok else None, ok


def pooled(r: dict) -> float:
    f = sum(r[s]["silent_dangerous"]["entries_flagged"] for s in r19.ROOTS)
    return round(10 * f / sum(r[s]["entries_predicted"] for s in r19.ROOTS), 2)


def table(res: dict, policies: list[Policy] = POLICIES) -> str:
    best, ok = choose(res)
    L = ["| Policy | Set | Silent dangerous errors | Dangerous errors | Flagged per 10 | Flag precision | Flag recall | False entries with no warning | Meets the rule |",
         "|---|---|---|---|---|---|---|---|---|"]
    for p in policies:
        for i, s in enumerate(r19.ROOTS):
            x = res[p.name][s]
            sd = x["silent_dangerous"]
            L.append(f"| {'**' + p.name + '**' if i == 0 else ''} | {r19.NAMES[s]} | {sd['silent_dangerous_errors']} | {sd['dangerous_errors']} | "
                     f"{sd['flagged_entries_per_10']} | {r19._pct(sd['flag_precision'])} | {r19._pct(sd['flag_recall'])} | "
                     f"{x['false_entries_without_warning']} of {x['false_entries']} | {('yes' if p.name in ok else 'no') if i == 0 else ''} |")
    L += ["", "| Policy | Flagged per 10, three sets pooled | Definition |", "|---|---|---|"]
    L += [f"| {p.name} | {pooled(res[p.name])} | {p.what} |" for p in policies]
    L += ["", f"Chosen by the rule (fewest flagged per 10 whose silent dangerous errors are no higher than P0 on all three sets): **{best}**"]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--views", default="0-baseline")
    a = ap.parse_args(argv)
    res = sweep(a.views)
    r19.OUT.mkdir(parents=True, exist_ok=True)
    (r19.OUT / f"policy_{a.views}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    t = table(res)
    (r19.OUT / f"policy_{a.views}.md").write_text(t, encoding="utf-8")
    print(t)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
