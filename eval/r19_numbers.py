"""Round 19, part C: is the recogniser's own probability a useful warning for a dose or unit?

    python -m eval.r19_numbers --cache-tag <tag>     # results/r19/numbers.{md,json}

The three sets are run once with the current build and the cached recogniser output. For every entry the lowest word
probability of its drug, dose value and dose unit is recorded; then each threshold T replaces only the low_asr_confidence
warnings (drug words stay at 0.2, the round-4 value; dose and unit words use T) and the unchanged scorers count again.
T is chosen on dev-A and then reported on dev-B and blind v1.

The second half says, for every wrong dose and wrong drug, whether the right value was in the transcript (the extractor
lost it) or not (the recogniser did)."""
from __future__ import annotations

import argparse
import copy
import json
import re

from eval import r19
from eval import scenes as es
from eval.silent import record
from jatayu import asr_confidence as ac
from jatayu.lexicon import Lexicon
from jatayu.normalise.text import normalise

DRUG_T = 0.2
GRID = (0.0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95)
PROBS: dict[str, dict[str, float]] = {}


def _record_probs(entries, words, *a, **kw):
    for e in entries:
        got = {}
        for name in ac.CHECKED:
            f = getattr(e, name, None)
            w = ac.lowest(words, f.span) if f is not None and f.source != "user" else None
            if w is not None:
                got[name] = w["p"]
        PROBS[e.id] = got
    return _orig(entries, words, *a, **kw)


_orig = ac.flag_low_confidence


def number_p(eid: str) -> float:
    p = PROBS.get(eid, {})
    return min([p[k] for k in ("dose_value", "dose_unit") if k in p], default=1.0)


def at_threshold(view: dict, t: float, drug_t: float = DRUG_T) -> dict:
    v = copy.deepcopy(view)
    for e in r19.all_entries(v):
        e["attention"] = [c for c in e["attention"] if c != "low_asr_confidence"]
        if number_p(e["entry"]["id"]) < t or PROBS.get(e["entry"]["id"], {}).get("drug", 1.0) < drug_t:
            e["attention"].append("low_asr_confidence")
    return v


def dose_silent(m: dict) -> int:
    s = m["silent_dangerous"]["silent_by_field"]
    return s["dose"] + s["unit"]


def number_stats(views, t: float) -> dict:
    """The warning on its own: how many wrong doses/units have a number word below T, and how many entries fire."""
    fired = entries = 0
    for _, v in views:
        for e in r19.all_entries(v):
            if e["entry"]["kind"] == "medication" and (e["entry"]["dose_value"]["value"] is not None):
                entries += 1
                fired += number_p(e["entry"]["id"]) < t
    return {"medications_with_a_dose": entries, "below_t": fired}


def read_key(p: dict) -> str:
    return record("", "", p | {"codes": p.get("codes", [])}, [], [], "")["read"]


def wrong_values(s: str, pairs: list, lex: Lexicon) -> list[dict]:
    """Every wrong dose and wrong drug, with the transcript it was read from and where it went wrong."""
    out = []
    for scene, view in pairs:
        m = _measure(s, scene, view)
        preds = es.predictions(view)
        ids = {(e["segment"]["index"], (e["entry"].get("drug") or {}).get("value")): e["entry"]["id"] for e in r19.all_entries(view)}
        for d in m["silent_dangerous"]["all_dangerous"]:
            if not {"dose", "drug"} & set(d["wrong"]):
                continue
            p = next((p for p in preds if read_key(p) == d["read"]), None)
            text = p["transcript"] if p else ""
            if "dose" in d["wrong"]:
                said = float(re.search(r"(?<![\w.])(\d+(?:\.\d+)?)(?![\w.])", d["said"]).group(1))
                nums = [t.value for t in normalise(text).tokens if t.kind == "number"]
                origin = "extraction" if said in nums else "ASR"
                what = "dose"
            else:
                said = re.search(r"said (.+?), read", d["entry"]).group(1)
                names = {said.lower()} | {a.lower() for a in (lex.drug(said).aliases if lex.has_drug(said) else [])}
                origin = "extraction" if any(re.search(rf"\b{re.escape(n)}\b", text.lower()) for n in names) else "ASR"
                what = "drug"
            eid = ids.get((p["seg"], p["name"])) if p else None
            out.append({"set": s, "scene": d["scene"], "wrong": what, "said": str(said), "read": d["read"], "heard": text, "origin": origin,
                        "silent": not d["flagged"], "p": PROBS.get(eid, {}), "codes": d["codes"]})
    return out


def _measure(s: str, scene: dict, view: dict) -> dict:
    from eval import blind_scenes as bs
    from eval.silent import summarise

    scene = json.loads(json.dumps(scene))
    r = bs.score_scene(scene, view) if s == "blind" else es.score(scene, view)
    return {"silent_dangerous": summarise(r["records"], r["counts"]["pred"], r["counts"]["pred_flagged"])}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache-tag")
    ap.add_argument("--out", default="numbers", help="file name under results/r19")
    a = ap.parse_args(argv)
    ac.flag_low_confidence = _record_probs
    views = r19.collect(r19.recognisers(a.cache_tag))
    res: dict = {"sweep": {}, "cases": []}
    L = ["| T (dose and unit words) | Set | Silent dose or unit errors | Silent dangerous errors | Flagged per 10 | Entries flagged | Flag precision | Doses with a number word below T |",
         "|---|---|---|---|---|---|---|---|"]
    for t in GRID:
        res["sweep"][t] = {}
        for i, (s, pairs) in enumerate(views.items()):
            vs = [(sc, at_threshold(v, t)) for sc, v in pairs]
            m = r19.measure_set(s, vs)
            n = number_stats(pairs, t)
            sd = m["silent_dangerous"]
            res["sweep"][t][s] = {"silent_dose_unit": dose_silent(m), "silent": sd["silent_dangerous_errors"], "flagged_per_10": sd["flagged_entries_per_10"],
                                  "flagged": sd["entries_flagged"], "flag_precision": sd["flag_precision"], **n}
            L.append(f"| {t if i == 0 else ''} | {r19.NAMES[s]} | {dose_silent(m)} | {sd['silent_dangerous_errors']} | {sd['flagged_entries_per_10']} | "
                     f"{sd['entries_flagged']} | {r19._pct(sd['flag_precision'])} | {n['below_t']} of {n['medications_with_a_dose']} |")
    lex = Lexicon.load()
    for s, pairs in views.items():
        res["cases"] += wrong_values(s, pairs, lex)
    L += ["", "Every wrong dose and wrong drug:", "", "| Set | Scene | Wrong | Said | Heard | Read | p(drug) | p(dose) | p(unit) | Right value in the transcript? | Silent |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    f = lambda c, k: f"{c['p'][k]:.2f}" if k in c["p"] else "-"  # noqa: E731
    for c in res["cases"]:
        L.append(f"| {r19.NAMES[c['set']]} | {c['scene']} | {c['wrong']} | {c['said']} | {c['heard']} | {c['read']} | {f(c, 'drug')} | {f(c, 'dose_value')} | "
                 f"{f(c, 'dose_unit')} | {'yes: extraction' if c['origin'] == 'extraction' else 'no: ASR'} | {'yes' if c['silent'] else 'no'} |")
    (r19.OUT / f"{a.out}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (r19.OUT / f"{a.out}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
