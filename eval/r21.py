"""Round 21: the four sets (all dev) with the round-20 judgement, plus the dev scenes written in this round.

    python -m eval.r21 build                        # audio of the new scenes (data/scenes/..., git-ignored), hashes in results/r21/audio.csv
    python -m eval.r21 step --name <name>           # run the current build on the four sets and the new scenes, judge, save
    python -m eval.r21 compare <step> <step> ...    # before / after, as markdown

The judgement is eval.r20's, unchanged. This file only adds sets and the rows about wrong patients and lost patients:
    silent wrong patient   an entry on another patient than the truth, with no warning
    patient lost           the truth is a patient named in the session, the entry is Unassigned (the reviewer has to assign it; not an error)
"new person (N)" are the scenes where somebody new is treated, "controls (K)" those where nobody is."""
from __future__ import annotations

import argparse
import csv
import json

from eval import blind2_scenes as b2
from eval import blind_scenes as bs
from eval import r20
from eval import scenes as es
from eval.runlog import log_run
from jatayu import config

WORK, OUT = config.DATA_DIR / "r21", config.ROOT / "results" / "r21"
NEW = {"newperson": (config.ROOT / "eval" / "scenes_newperson.yaml", config.DATA_DIR / "scenes" / "newperson"),
       "outofrange": (config.ROOT / "eval" / "scenes_outofrange.yaml", config.DATA_DIR / "scenes" / "outofrange")}
# column: (set, first letter of the scene ids)
COLUMNS = {**{r20.NAMES[s]: (s, "") for s in r20.ROOTS}, "new person (N)": ("newperson", "N"), "controls (K)": ("newperson", "K"),
           "out of range (D)": ("outofrange", "D")}


def new_sets() -> dict:
    return {k: v for k, v in NEW.items() if v[0].exists()}


def build() -> None:
    rows = []
    for name, (yaml_path, root) in new_sets().items():
        if not (root / "index.json").exists():
            b2.build(yaml_path, root)
        for sid in es.scene_ids(root):
            p = root / f"{sid}.json"
            scene = json.loads(p.read_text())
            if scene["yaml_sha256"] != b2.sha256(yaml_path):
                raise SystemExit(f"{sid}: {yaml_path.name} has changed since its audio was made; delete {root} and build again")
            p.write_text(json.dumps(scene | {"set": f"dev-{name}"}, indent=1), encoding="utf-8")  # b2.build writes "blind-v2"
            rows.append({"set": name, "scene": sid, "seconds": scene["duration_s"], "noise": scene["noise_stated"],
                         "voices": " ".join(scene["voices"]), "wav_sha256": b2.sha256(root / f"{sid}.wav")})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "audio.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def patients(name: str, pairs: list) -> dict:
    out = dict.fromkeys(("wrong_patient", "silent_wrong_patient", "lost", "carried", "unassigned"), 0)
    for scene, view in pairs:
        named = {p["patient"] for p in view["patients"]}
        for e in r20.judge(name, scene, view)[0]:
            wrong = "patient" in e["wrong"]
            out["wrong_patient"] += wrong
            out["silent_wrong_patient"] += wrong and not e["flagged"]
            out["lost"] += e["recorded"] and e["patient"] is None and (e["truth"] or "").rsplit(" ", 1)[-1] in named
            out["carried"] += e["basis"] == "carry_over"
            out["unassigned"] += e["patient"] is None
    return out


def measure(step: str) -> dict:
    out = {}
    for col, (s, prefix) in COLUMNS.items():
        f = WORK / step / f"{s}.json"
        if f.exists():
            pairs = [(a, b) for a, b in json.loads(f.read_text()) if a["id"].startswith(prefix)]
            out[col] = r20.measure(s, pairs) | patients(s, pairs)
    return out


EXTRA = [("**Silent wrong-patient errors** / all wrong-patient errors", lambda m: f"**{m['silent_wrong_patient']}** / {m['wrong_patient']}"),
         ("Entries carried over / Unassigned", lambda m: f"{m['carried']} / {m['unassigned']}"),
         ("Patient lost (truth is a named patient, entry is Unassigned)", lambda m: str(m["lost"]))]


def table(columns: dict[str, dict]) -> str:
    L = ["| Measure | " + " | ".join(columns) + " |", "|---|" + "---|" * len(columns)]
    return "\n".join(L + [f"| {label} | " + " | ".join(fn(m) for m in columns.values()) + " |" for label, fn in EXTRA + r20.ROWS])


def step(name: str) -> None:
    start = log_run(config.ROOT / "results", runner="eval.r21", split="dev-a, dev-b, blind v1, blind v2 and the round 21 scenes (all dev)",
                    part="step", tag=f"r21-{name}")
    base, _ = es.transcriber(None)
    (WORK / name).mkdir(parents=True, exist_ok=True)
    cache = {}
    todo = {**{s: (root, r20.CACHE[s]) for s, root in r20.ROOTS.items()}, **{k: (root, "asr_cache.jsonl") for k, (_, root) in new_sets().items()}}
    for s, (root, cache_file) in todo.items():
        asr = es.CachedASR(base, root / cache_file)
        run = es.run_scene if s in ("devA", "devB") else bs.run_scene
        pairs = [(json.loads((root / f"{sid}.json").read_text()), json.loads(json.dumps(run(sid, asr, root)["view"], default=str)))
                 for sid in es.scene_ids(root)]
        (WORK / name / f"{s}.json").write_text(json.dumps(pairs), encoding="utf-8")
        cache[s] = {"hits": asr.hits, "misses": asr.misses}
    m = measure(name)
    (OUT / name).mkdir(parents=True, exist_ok=True)
    slim = {c: {k: v for k, v in x.items() if k != "entries"} for c, x in m.items()}
    (OUT / name / "metrics.json").write_text(json.dumps({"step": name, "commit": start["commit"], "cache": cache, "columns": slim}, indent=1),
                                             encoding="utf-8")
    print(table(m))


def compare(names: list[str]) -> str:
    ms = [json.loads((OUT / n / "metrics.json").read_text()) for n in names]
    return "\n\n".join(f"**{c}**\n\n" + table({m["step"]: m["columns"][c] for m in ms if c in m["columns"]})
                       for c in COLUMNS if any(c in m["columns"] for m in ms))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="part", required=True)
    sub.add_parser("build")
    sub.add_parser("step").add_argument("--name", required=True)
    sub.add_parser("compare").add_argument("names", nargs="+")
    a = ap.parse_args(argv)
    if a.part == "build":
        build()
    elif a.part == "step":
        step(a.name)
    else:
        print(compare(a.names))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
