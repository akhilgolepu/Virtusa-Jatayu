"""Round 20: the same per-entry judgement on all four sets (dev-A, dev-B, blind v1, blind v2).

    python -m eval.r20 table --step <name>          # headline table of the saved views of a step (data/r20/<name>)
    python -m eval.r20 step  --name C1 [...]        # run the current build on the four sets, score, save
    python -m eval.r20 triggers --step <name>       # part B: warnings by trigger
    python -m eval.r20 compare <step> <step> ...    # before / after

Every predicted entry gets one status:
    right       matched a truth entry, nothing wrong, nothing missing
    incomplete  matched, but a stated value was left empty (confirm is blocked until it is filled)
    wrong       matched, with a wrong patient, drug, dose, unit or route
    false       no truth entry: an extra copy, the wrong drug, something said but not done, chatter
`dangerous` is the round-18 meaning (wrong patient, drug, dose, unit or route), plus, in blind v2 only, an entry recorded as
given that was not given. The matching is the existing scorers': eval.scenes.match / score for dev-A and dev-B,
eval.blind2_scenes.score_scene for both blind sets (tests check it against the v1 scorer on the saved v1 views).

Flag precision and recall are reported in two ways:
    header      the definition in the header of scenes_blind_v2.yaml: precision = warned entries that are wrong or false / all
                warned entries; recall = wrong or false entries that carry a warning / all wrong or false entries
    dangerous   the round-18/19 definition: the same, over dangerous errors only (false entries that are not dangerous are
                left out of both counts)
Known-gap false entries (spoken negation, vitals) are left out of the headline and given separately."""
from __future__ import annotations

import argparse
import json
from collections import Counter

from eval import blind2_scenes as b2
from eval import blind_scenes as bs
from eval import scenes as es
from eval.runlog import log_run
from jatayu import config

DATA = config.DATA_DIR
ROOTS = {"devA": DATA / "scenes" / "dev", "devB": DATA / "scenes" / "devB", "blind": DATA / "scenes" / "blind1", "blind2": DATA / "scenes" / "blind2"}
NAMES = {"devA": "dev-A", "devB": "dev-B", "blind": "blind v1", "blind2": "blind v2"}
CACHE = {"devA": "asr_cache_B3fit.jsonl", "devB": "asr_cache_B3fit.jsonl", "blind": "asr_cache_B3fit.jsonl", "blind2": "asr_cache.jsonl"}
WORK, OUT = DATA / "r20", config.ROOT / "results" / "r20"


def all_entries(view: dict) -> list[dict]:
    return [*[x for p in view["patients"] for x in p["entries"]], *view["unassigned"]]


# ---- one status per entry -------------------------------------------------------------------------------------------
def dev_entries(scene: dict, view: dict) -> tuple[list[dict], dict]:
    preds = es.predictions(view)
    found, unmatched = es.match(scene, preds)
    s = es.score(scene, view)
    golds = {g["id"]: g for g in scene["gold"]}
    utts: dict[str, list[dict]] = {}
    for u in scene["utterances"]:
        if u["gold"]:
            utts.setdefault(u["gold"], []).append(u)
    rows = [{"scene": scene["id"], "kind": p["kind"], "read": b2.show(p), "patient": p["patient"], "basis": p["basis"], "intent": p["intent"],
             "codes": p["codes"], "flagged": p["flagged"], "transcript": p["transcript"], "wrong": [], "missing": [], "category": None,
             "known_gap": False, "recorded": False, "truth": None} for p in preds]
    for gid, i in found.items():
        g, p = golds[gid], preds[i]
        wrong = ["patient"] if p["patient"] is not None and p["patient"] != g["patient"] else []
        missing = []
        if g["kind"] == "medication":
            for f in es.FIELDS:
                if p[f] != g[f]:
                    (missing if p[f] is None else wrong).append(f)
        rows[i] |= {"status": "wrong" if wrong else "incomplete" if missing else "right", "wrong": wrong, "missing": missing, "recorded": True,
                    "truth": f"{g['name']} {g.get('dose') or ''}{g.get('unit') or ''} {g.get('route') or ''} patient {g['patient']}"}
    for i in unmatched:
        p, r = preds[i], rows[i]
        r["status"] = "false"
        over = {u["kind"] for u in scene["utterances"] if es._overlap(p["span"], u) > 0.2}
        same = [g for g in scene["gold"] if g["name"] == p["name"] and max(es._overlap(p["span"], u) for u in utts[g["id"]]) > 0.2]
        if same:
            r["category"] = "unmerged_repeat"
            if p["patient"] and p["patient"] != same[0]["patient"]:
                r |= {"wrong": ["patient"], "recorded": True, "truth": f"patient {same[0]['patient']}"}
            continue
        r["category"] = "distractor" if "distractor" in over and "clinical" not in over else "misread_clinical" if "clinical" in over else "chatter"
        said = [g for g in scene["gold"] if p["kind"] == g["kind"] == "medication" and g["name"] != p["name"] and g["id"] not in found
                and max(es._overlap(p["span"], u) for u in utts[g["id"]]) > 0.2]
        if said:
            r |= {"wrong": ["drug"], "recorded": True, "truth": said[0]["name"]}
    # the judgement above repeats eval.scenes._records; it must agree with it, scene by scene
    assert sorted((tuple(r["wrong"]), tuple(r["codes"])) for r in s["records"]) == sorted((tuple(r["wrong"]), tuple(r["codes"])) for r in rows if r["recorded"])
    procs = [g for g in scene["gold"] if g["kind"] == "procedure"]
    return rows, {"truth": len(scene["gold"]), "found": len(found), "procedures": len(procs), "procedures_found": sum(g["id"] in found for g in procs)}


def judge(name: str, scene: dict, view: dict) -> tuple[list[dict], dict]:
    if name in ("devA", "devB"):
        return dev_entries(scene, view)
    s = b2.score_scene(scene, view)
    return s["entries"], {k: s["counts"][k] for k in ("truth", "found", "procedures", "procedures_found")}


# ---- numbers --------------------------------------------------------------------------------------------------------
def rate(n: int, d: int) -> dict:
    return {"n": n, "d": d, "rate": round(n / d, 4) if d else None}


def flag_quality(rows: list[dict], is_bad) -> dict:
    warned, bad = [r for r in rows if r["flagged"]], [r for r in rows if is_bad(r)]
    both = sum(r["flagged"] for r in bad)
    return {"precision": rate(both, len(warned)), "recall": rate(both, len(bad))}


def measure(name: str, pairs: list[tuple[dict, dict]]) -> dict:
    ents, t = [], Counter()
    for scene, view in pairs:
        rows, counts = judge(name, scene, view)
        ents += rows
        t.update(counts)
    head = [e for e in ents if not e["known_gap"]]
    bad = lambda e: e["status"] in ("wrong", "false")  # noqa: E731
    danger = [e for e in ents if e["wrong"]]
    return {
        "truth": t["truth"], "found": t["found"], "predicted": len(ents), "known_gap_entries": len(ents) - len(head),
        "status": dict(Counter(e["status"] for e in head)), "false_by_category": dict(Counter(e["category"] for e in head if e["status"] == "false")),
        "false_without_warning": sum(e["status"] == "false" and not e["flagged"] for e in head),
        "dangerous_errors": len(danger), "dangerous_by_field": dict(Counter(w for e in danger for w in e["wrong"])),
        "silent_dangerous_errors": sum(not e["flagged"] for e in danger), "silent_cases": [e for e in danger if not e["flagged"]],
        "warned": sum(e["flagged"] for e in ents), "flagged_per_10": round(10 * sum(e["flagged"] for e in ents) / len(ents), 2),
        "flag_header": flag_quality(head, bad),
        "flag_header_known_gaps_in": flag_quality(ents, bad),
        "flag_header_incomplete_is_wrong": flag_quality(head, lambda e: e["status"] != "right"),
        "flag_dangerous": flag_quality([e for e in ents if e["recorded"]], lambda e: bool(e["wrong"])),
        "entry_precision": rate(t["found"], len(head)), "entry_recall": rate(t["found"], t["truth"]),
        "fully_correct": rate(sum(e["status"] == "right" for e in head), t["truth"]),
        "procedure_recall": rate(t["procedures_found"], t["procedures"]), "entries": ents}


def pct(r: dict) -> str:
    return "n/a" if r["rate"] is None else f"{100 * r['rate']:.1f}% ({r['n']}/{r['d']})"


ROWS = [("**Silent dangerous errors** / all dangerous errors", lambda m: f"**{m['silent_dangerous_errors']}** / {m['dangerous_errors']}"),
        ("Flagged (warned) entries per 10", lambda m: f"{m['flagged_per_10']:.2f} ({m['warned']}/{m['predicted']})"),
        ("Flag precision (header: wrong or false)", lambda m: pct(m["flag_header"]["precision"])),
        ("Flag recall (header: wrong or false)", lambda m: pct(m["flag_header"]["recall"])),
        ("Flag precision (dangerous errors only, rounds 18 and 19)", lambda m: pct(m["flag_dangerous"]["precision"])),
        ("Flag recall (dangerous errors only, rounds 18 and 19)", lambda m: pct(m["flag_dangerous"]["recall"])),
        ("Entry precision (found / predicted)", lambda m: pct(m["entry_precision"])),
        ("Entry recall (found / truth)", lambda m: pct(m["entry_recall"])),
        ("Procedure recall", lambda m: pct(m["procedure_recall"])),
        ("Fully correct entries / truth", lambda m: pct(m["fully_correct"])),
        ("False entries (with no warning)", lambda m: f"{m['status'].get('false', 0)} ({m['false_without_warning']})"),
        ("Known-gap false entries (left out of the rows above, except the first two)", lambda m: str(m["known_gap_entries"]))]


def table(columns: dict[str, dict]) -> str:
    L = ["| Measure | " + " | ".join(columns) + " |", "|---|" + "---|" * len(columns)]
    return "\n".join(L + [f"| {label} | " + " | ".join(fn(m) for m in columns.values()) + " |" for label, fn in ROWS])


# ---- steps ----------------------------------------------------------------------------------------------------------
def load_views(step: str, sets=tuple(ROOTS)) -> dict[str, list]:
    return {s: json.loads((WORK / step / f"{s}.json").read_text()) for s in sets}


def step(name: str) -> dict:
    start = log_run(config.ROOT / "results", runner="eval.r20", split="dev-a, dev-b, blind v1 and blind v2 (all dev)", part="step", tag=f"r20-{name}")
    base, _ = es.transcriber(None)
    (WORK / name).mkdir(parents=True, exist_ok=True)
    cache = {}
    for s, root in ROOTS.items():
        asr = es.CachedASR(base, root / CACHE[s])
        run = es.run_scene if s in ("devA", "devB") else bs.run_scene
        pairs = []
        for sid in es.scene_ids(root):
            r = run(sid, asr, root)
            pairs.append((json.loads((root / f"{sid}.json").read_text()), json.loads(json.dumps(r["view"], default=str))))
        (WORK / name / f"{s}.json").write_text(json.dumps(pairs), encoding="utf-8")
        cache[s] = {"hits": asr.hits, "misses": asr.misses}
    return save(name, {"commit": start["commit"], "cache": cache})


def save(name: str, meta: dict) -> dict:
    views = load_views(name)
    m = {"step": name, **meta, "sets": {s: measure(s, pairs) for s, pairs in views.items()}}
    (OUT / name).mkdir(parents=True, exist_ok=True)
    slim = {**m, "sets": {s: {k: v for k, v in x.items() if k != "entries"} for s, x in m["sets"].items()}}
    (OUT / name / "metrics.json").write_text(json.dumps(slim, indent=1), encoding="utf-8")
    b2.score_all(ROOTS["blind2"], views["blind2"], OUT / name / "blind2", f"blind v2 (dev), {name}")
    print(table({NAMES[s]: x for s, x in m["sets"].items()}))
    return m


# ---- part B: warnings by trigger ------------------------------------------------------------------------------------
def trigger_rows(ents: list[dict]) -> dict[str, dict]:
    """Per trigger: entries it warns on, how many of those are right / incomplete / wrong / false / dangerous, and how many it is
    the ONLY warning on. `only_dangerous` is what would become a silent dangerous error without it."""
    out: dict[str, dict] = {}
    for e in ents:
        for code in e["codes"]:
            r = out.setdefault(code, Counter())
            r["entries"] += 1
            r[e["status"]] += 1
            r["wrong_or_false"] += e["status"] in ("wrong", "false")
            r["dangerous"] += bool(e["wrong"])
            if len(e["codes"]) == 1:
                r["only"] += 1
                r["only_wrong_or_false"] += e["status"] in ("wrong", "false")
                r["only_dangerous"] += bool(e["wrong"])
    return {k: dict(v) for k, v in sorted(out.items(), key=lambda kv: -kv[1]["entries"])}


def trigger_table(sets: dict[str, list[dict]]) -> str:
    per = {s: trigger_rows(x) for s, x in sets.items()}
    total = trigger_rows([e for x in sets.values() for e in x])
    cell = lambda r: f"{r.get('entries', 0)} / {r.get('wrong_or_false', 0)} / {r.get('only', 0)} / **{r.get('only_dangerous', 0)}**" if r else "-"  # noqa: E731
    L = ["| Trigger | " + " | ".join(NAMES[s] for s in sets) + " | All sets |", "|---|" + "---|" * (len(sets) + 1)]
    return "\n".join(L + [f"| `{k}` | " + " | ".join(cell(per[s].get(k)) for s in sets) + f" | {cell(r)} |" for k, r in total.items()])


def compare(names: list[str]) -> str:
    ms = [json.loads((OUT / n / "metrics.json").read_text()) for n in names]
    return "\n\n".join(f"**{NAMES[s]}**\n\n" + table({f"{m['step']} (`{m['commit']}`)": m["sets"][s] for m in ms}) for s in ROOTS)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="part", required=True)
    sub.add_parser("step").add_argument("--name", required=True)
    for part in ("table", "triggers"):
        sub.add_parser(part).add_argument("--step", required=True)
    sub.add_parser("compare").add_argument("names", nargs="+")
    a = ap.parse_args(argv)
    if a.part == "step":
        step(a.name)
    elif a.part == "compare":
        print(compare(a.names))
    else:
        ms = {s: measure(s, p) for s, p in load_views(a.step).items()}
        print(table({NAMES[s]: m for s, m in ms.items()}) if a.part == "table" else trigger_table({s: m["entries"] for s, m in ms.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
