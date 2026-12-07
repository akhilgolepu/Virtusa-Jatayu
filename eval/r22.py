"""Round 22: every dev set of round 21 plus the scenes of part D1, judged as before.

    python -m eval.r22 build                        # audio of the new scenes only (data/scenes/returning, git-ignored)
    python -m eval.r22 step --name <name>           # run the current build on every set, judge, save
    python -m eval.r22 compare <step> <step> ...    # before / after, as markdown

The judgement is eval.r20's and the extra rows are eval.r21's, both unchanged. The audio of the older sets is never rebuilt: `step` stops if
a file differs from the hashes in results/r21/audio.csv."""
from __future__ import annotations

import argparse
import csv
import json

from eval import blind2_scenes as b2
from eval import blind_scenes as bs
from eval import r20, r21
from eval import scenes as es
from eval.runlog import log_run
from jatayu import config

WORK, OUT = config.DATA_DIR / "r22", config.ROOT / "results" / "r22"
YAML, ROOT = config.ROOT / "eval" / "scenes_return.yaml", config.DATA_DIR / "scenes" / "returning"
SETS = {**{s: (root, r20.CACHE[s]) for s, root in r20.ROOTS.items()}, **{s: (root, "asr_cache.jsonl") for s, (_, root) in r21.NEW.items()},
        "returning": (ROOT, "asr_cache.jsonl")}
NAMES = {**r20.NAMES, "newperson": "new person", "outofrange": "out of range", "returning": "return (R)"}


def build() -> None:
    if (ROOT / "index.json").exists():
        raise SystemExit(f"{ROOT} exists: its audio is never made twice (the speech synthesis is not deterministic)")
    b2.build(YAML, ROOT)
    rows = []
    for sid in es.scene_ids(ROOT):
        p = ROOT / f"{sid}.json"
        scene = json.loads(p.read_text())
        p.write_text(json.dumps(scene | {"set": "dev-returning"}, indent=1), encoding="utf-8")
        rows.append({"set": "returning", "scene": sid, "seconds": scene["duration_s"], "noise": scene["noise_stated"],
                     "voices": " ".join(scene["voices"]), "wav_sha256": b2.sha256(ROOT / f"{sid}.wav")})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "audio.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def check_audio() -> None:
    for listing in (config.ROOT / "results" / "r21" / "audio.csv", OUT / "audio.csv"):
        for r in csv.DictReader(listing.open()) if listing.exists() else ():
            if b2.sha256(SETS[r["set"]][0] / f"{r['scene']}.wav") != r["wav_sha256"]:
                raise SystemExit(f"{r['scene']}: the audio is not the one in {listing}")


def measure(step: str) -> dict:
    out = {}
    for s, name in NAMES.items():
        pairs = json.loads((WORK / step / f"{s}.json").read_text())
        out[name] = r20.measure(s, pairs) | r21.patients(s, pairs)
    return out


def step(name: str) -> None:
    check_audio()
    start = log_run(config.ROOT / "results", runner="eval.r22", split="every dev scene set", part="step", tag=f"r22-{name}")
    base, _ = es.transcriber(None)
    (WORK / name).mkdir(parents=True, exist_ok=True)
    cache = {}
    for s, (root, cache_file) in SETS.items():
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
    print(r21.table(m))


def compare(names: list[str]) -> str:
    ms = [json.loads((OUT / n / "metrics.json").read_text()) for n in names]
    return "\n\n".join(f"**{c}**\n\n" + r21.table({m["step"]: m["columns"][c] for m in ms}) for c in NAMES.values())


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
