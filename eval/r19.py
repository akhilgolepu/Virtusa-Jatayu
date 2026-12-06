"""Round 19: one change at a time, measured on dev-A, dev-B and blind v1 (all three are dev sets).

    python -m eval.r19 step --name 0-baseline                  # run the current build on the three sets, score, save
    python -m eval.r19 step --name B2-prompt --cache-tag B2    # a separate recogniser cache (the ASR prompt changed)
    python -m eval.r19 compare 0-baseline A-policy ...         # results/r19/compare.md

The scorers are the existing ones, imported and unchanged: eval.scenes.score / aggregate, eval.blind_scenes.score_scene,
eval.silent.summarise. This file only adds counts they do not have: false entries that carry no warning, and procedure
recall. The recogniser's output is cached per audio segment (as in rounds 17 and 18), so a change to the rules is
measured without the recogniser's run-to-run noise. Session views hold transcripts and stay in git-ignored data/r19/."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval import blind_scenes as bs
from eval import scenes as es
from eval.runlog import log_run
from eval.silent import summarise
from jatayu import config

ROOTS = {"devA": config.DATA_DIR / "scenes" / "dev", "devB": config.DATA_DIR / "scenes" / "devB",
         "blind": config.DATA_DIR / "scenes" / "blind1"}
NAMES = {"devA": "dev-A", "devB": "dev-B", "blind": "blind v1"}
WORK = config.DATA_DIR / "r19"
OUT = config.ROOT / "results" / "r19"


def all_entries(view: dict) -> list[dict]:
    return [*[x for p in view["patients"] for x in p["entries"]], *view["unassigned"]]


def collect(asr, only: tuple[str, ...] = tuple(ROOTS)) -> dict[str, list[tuple[dict, dict]]]:
    """(scene, view) of every scene of every set, from the current build."""
    out = {}
    for s in only:
        runner = bs.run_scene if s == "blind" else es.run_scene
        out[s] = []
        for sid in es.scene_ids(ROOTS[s]):
            r = runner(sid, asr[s], ROOTS[s])
            out[s].append((r["scene"], json.loads(json.dumps(r["view"], default=str))))
    return out


def recognisers(cache_tag: str | None) -> dict:
    """One loaded model, one cache per set. No tag: the caches the rounds 17 and 18 runs wrote."""
    base, _ = es.transcriber(None)
    name = f"asr_cache_{cache_tag}.jsonl" if cache_tag else "asr_cache.jsonl"
    return {s: es.CachedASR(base, root / name) for s, root in ROOTS.items()}


def measure_set(s: str, pairs: list[tuple[dict, dict]]) -> dict:
    """The round-18 headline numbers for one set, plus unwarned false entries and procedure recall."""
    recs, pred, flagged, false, false_unwarned = [], 0, 0, 0, 0
    proc_gold, proc_found, proc_missed = 0, 0, []
    gold = found = 0
    agg = []
    for scene, view in pairs:
        scene = json.loads(json.dumps(scene))  # the blind scorer adds keys to the truth
        if s == "blind":
            r = bs.score_scene(scene, view)
            c = r["counts"]
            gold, found = gold + c["truth"], found + c["found"]
            false += c["false"]
            false_unwarned += sum("false_entry" in d and not d["flagged"] for d in r["details"])
            for tr, d in zip(scene["truth"], r["details"]):
                if tr["kind"] == "procedure":
                    proc_gold += 1
                    proc_found += d["result"] == "found"
                    if d["result"] != "found":
                        proc_missed.append(f"{scene['id']} {tr['name']}")
        else:
            r = es.score(scene, view)
            c = r["counts"]
            agg.append(r)
            gold, found = gold + c["gold"], found + c["matched"]
            preds = es.predictions(view)
            hit, unmatched = es.match(scene, preds)
            false += len(unmatched)
            false_unwarned += sum(not preds[i]["flagged"] for i in unmatched)
            for g in scene["gold"]:
                if g["kind"] == "procedure":
                    proc_gold += 1
                    proc_found += g["id"] in hit
                    if g["id"] not in hit:
                        proc_missed.append(f"{scene['id']} {g['name']}")
        recs += r["records"]
        pred, flagged = pred + c["pred"], flagged + c["pred_flagged"]
    sd = summarise(recs, pred, flagged)
    m = {"entries_gold": gold, "entries_found": found, "entries_predicted": pred, "false_entries": false,
         "false_entries_without_warning": false_unwarned, "recall": round(found / gold, 4), "precision": round(found / pred, 4),
         "procedures": {"gold": proc_gold, "found": proc_found, "recall": round(proc_found / proc_gold, 4), "missed": proc_missed},
         "silent_dangerous": sd}
    if agg:
        a = es.aggregate(agg)
        m |= {k: a[k] for k in ("wrong_patient", "route_accuracy", "dose_accuracy", "unit_accuracy", "merge_accuracy",
                                "false_merges", "intent_accuracy", "false_entries_per_chatter_minute")}
    return m


def step(name: str, cache_tag: str | None = None) -> dict:
    start = log_run(config.ROOT / "results", runner="eval.r19", split="dev-a, dev-b and blind v1 (dev)", part="step", tag=f"r19-{name}")
    asr = recognisers(cache_tag)
    data = collect(asr)
    work, out = WORK / name, OUT / name
    (work / "blind" / "raw").mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    for s, pairs in data.items():
        (work / f"{s}.json").write_text(json.dumps(pairs), encoding="utf-8")
    for scene, view in data["blind"]:
        (work / "blind" / "raw" / f"{scene['id']}.view.json").write_text(json.dumps(view), encoding="utf-8")
    bs.score_all(ROOTS["blind"], work / "blind", f"BLIND v1 (dev), {name}")
    (out / "blind_per_scene.csv").write_text((work / "blind" / "per_scene.csv").read_text())
    m = {"step": name, "commit": start["commit"], "cache": {s: {"hits": a.hits, "misses": a.misses} for s, a in asr.items()},
         "sets": {s: measure_set(s, pairs) for s, pairs in data.items()}}
    (out / "metrics.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    for s, x in m["sets"].items():
        print(s, line(x))
    return m


def load_views(name: str) -> dict[str, list]:
    return {s: json.loads((WORK / name / f"{s}.json").read_text()) for s in ROOTS}


def line(x: dict) -> str:
    sd = x["silent_dangerous"]
    return (f"silent {sd['silent_dangerous_errors']}/{sd['dangerous_errors']} flagged/10 {sd['flagged_entries_per_10']} "
            f"fp {sd['flag_precision']} fr {sd['flag_recall']} | found {x['entries_found']}/{x['entries_gold']} pred {x['entries_predicted']} "
            f"false {x['false_entries']} (unwarned {x['false_entries_without_warning']}) | proc {x['procedures']['found']}/{x['procedures']['gold']}")


ROWS = [("Found / truth entries", lambda x: f"{x['entries_found']} / {x['entries_gold']}"),
        ("Predicted entries", lambda x: x["entries_predicted"]),
        ("False entries (of which with no warning)", lambda x: f"{x['false_entries']} ({x['false_entries_without_warning']})"),
        ("Dangerous errors (by field: patient/drug/dose/unit/route)", lambda x: f"{x['silent_dangerous']['dangerous_errors']} ("
         + "/".join(str(v) for v in x["silent_dangerous"]["dangerous_errors_by_field"].values()) + ")"),
        ("**Silent dangerous errors**", lambda x: f"**{x['silent_dangerous']['silent_dangerous_errors']}**"),
        ("Flagged entries per 10", lambda x: x["silent_dangerous"]["flagged_entries_per_10"]),
        ("Flag precision", lambda x: _pct(x["silent_dangerous"]["flag_precision"])),
        ("Flag recall", lambda x: _pct(x["silent_dangerous"]["flag_recall"])),
        ("Procedure recall", lambda x: f"{x['procedures']['found']} / {x['procedures']['gold']}"),
        ("Missing values", lambda x: x["silent_dangerous"]["missing_values"])]


def _pct(v) -> str:
    return "n/a" if v is None else f"{100 * v:.1f}%"


def compare(names: list[str]) -> str:
    ms = [json.loads((OUT / n / "metrics.json").read_text()) for n in names]
    L = []
    for s in ROOTS:
        L += [f"**{NAMES[s]}**", "", "| Measure | " + " | ".join(f"{m['step']} (`{m['commit']}`)" for m in ms) + " |", "|---|" + "---|" * len(ms)]
        L += [f"| {label} | " + " | ".join(str(fn(m["sets"][s])) for m in ms) + " |" for label, fn in ROWS] + [""]
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="part", required=True)
    p = sub.add_parser("step")
    p.add_argument("--name", required=True)
    p.add_argument("--cache-tag")
    p = sub.add_parser("compare")
    p.add_argument("names", nargs="+")
    a = ap.parse_args(argv)
    if a.part == "step":
        step(a.name, a.cache_tag)
    else:
        print(compare(a.names))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
