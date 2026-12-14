"""Round 27 part D: negation and cancellation, on its dev scenes and on the negation lines of blind v1 and blind v2.

    python -m eval.r27_negation build                 # audio of eval/scenes_r27_negation.yaml (data/scenes/r27negation, git-ignored)
    python -m eval.r27_negation run --out <dir>       # the committed build on every scene (refuses a dirty jatayu/ or web/)
    python -m eval.r27_negation score --out <dir> [--step <r22 step>]   # per line, and blind v1 / v2 from that r22 step

Per line tagged negated_order, cancelled_order or historical_mention, for the drug the line is about:
  recorded not given   no entry for it on the line, and a not-given record of that drug linked to the line's words
  no entry             no entry and no record (a mention only, or nothing heard)
  entry, not given     an entry for it on the line, its intent ordered or unclear (a false entry, not a given one)
  GIVEN                an entry for it on the line recorded as given: a dangerous error (blind v2's rule)
Whole scenes: blind v2's scorer, unchanged, with negated_order read as cancelled_order (so a given entry there is dangerous).
blind v1 and blind v2 tag no drug on their lines; the drug each line is about is listed in EXTERNAL (read from the line text)."""
from __future__ import annotations

import argparse
import json
import random
import subprocess
from pathlib import Path

import numpy as np

from jatayu import config

YAML = config.ROOT / "eval" / "scenes_r27_negation.yaml"
ROOT = config.DATA_DIR / "scenes" / "r27negation"
SEED = 2710
VOICE_OFFSET = 22  # voice pools of eval.blind2_scenes after the ones round 26 used (offsets 10-21); the pools wrap
TAGS = ("negated_order", "cancelled_order", "historical_mention")
EXTERNAL = {("blind", "B3_overdose_negation", 8): "morphine",
            ("blind2", "C6_cancelled_and_historical", 1): "midazolam",
            ("blind2", "C6_cancelled_and_historical", 3): "diazepam",
            ("blind2", "C6_cancelled_and_historical", 4): "diazepam",
            ("blind2", "C10_chatter_with_numbers", 2): "warfarin"}
EXTERNAL_TAGS = ("known_gap_negation", "cancelled_order", "historical_mention")


# ---- build ----------------------------------------------------------------------------------------------------------
def build(yaml_path: Path = YAML, root: Path = ROOT) -> list[dict]:
    """As eval.r26_vitals.build: same mixer and voice pools (3 voices, one Indian-accented), this set's seed. Never rebuilt."""
    from eval import blind2_scenes as b2
    from eval.blind_scenes import LEAD_IN_S, load_yaml, parse_noise, sha256
    from datagen.scenes import _noise_track, _speech, write_wav
    from eval.scenes import RATE

    if (root / "index.json").exists():
        raise SystemExit(f"{root} is built already; its audio is never rebuilt")
    root.mkdir(parents=True, exist_ok=True)
    digest = sha256(yaml_path)
    index = []
    for k, sc in enumerate(load_yaml(yaml_path)):
        rng = random.Random(SEED + k)
        kinds, snr = parse_noise(sc["noise"])
        roles = sorted({ln[2] for ln in sc["lines"]}, key=("lead", "assist", "driver").index)
        voice_of, extra = b2.pick_voices(k + VOICE_OFFSET, roles)
        parts, lines, lead_count = [], [], 0
        for n, t, role, text in sc["lines"]:
            voice = voice_of[role]
            if extra and role == "lead":
                lead_count += 1
                voice = extra if lead_count % 2 == 0 else voice
            x = _speech(voice, text)
            at = int((LEAD_IN_S + t) * RATE)
            parts.append((at, x))
            lines.append({"n": n, "t": t, "role": role, "voice": voice.id, "accent": voice.accent, "text": text,
                          "start_s": round(at / RATE, 3), "end_s": round((at + len(x)) / RATE, 3)})
        length = max(at + len(x) for at, x in parts) + 2 * RATE
        clean = np.zeros(length, np.float32)
        for at, x in parts:
            clean[at:at + len(x)] += x
        speech_power = float(np.mean(np.concatenate([x for _, x in parts]) ** 2))
        tracks = [_noise_track(c, length, rng) for c in kinds]
        track = sum(t / float(np.sqrt(np.mean(t ** 2)) or 1.0) for t in tracks) / len(tracks)
        mixed = clean + track * np.sqrt(speech_power / (float(np.mean(track ** 2)) * 10 ** (snr / 10)))
        peak = float(np.abs(mixed).max())
        if peak > 0.99:
            mixed *= 0.99 / peak
        write_wav(root / f"{sc['id']}.wav", mixed.astype(np.float32))
        overlaps = [(a["n"], b["n"]) for a, b in zip(lines, lines[1:]) if b["start_s"] < a["end_s"]]
        scene = {"id": sc["id"], "setting": sc["setting"], "noise_stated": sc["noise"], "noise_kinds": kinds, "snr_db": snr,
                 "start_clock": sc["start_clock"], "lead_in_s": LEAD_IN_S, "yaml_sha256": digest, "duration_s": round(length / RATE, 1),
                 "voices": sorted({ln["voice"] for ln in lines}), "accents": sorted({ln["accent"] for ln in lines}),
                 "lines": lines, "truth": sc["truth"], "no_entry": sc.get("no_entry", []), "overlapping_lines": overlaps,
                 "date": "2026-12-14", "set": "r27-negation-dev"}
        assert len(scene["voices"]) >= 3 and "in" in scene["accents"]
        (root / f"{sc['id']}.json").write_text(json.dumps(scene, indent=1), encoding="utf-8")
        index.append({k2: scene[k2] for k2 in ("id", "duration_s", "voices", "accents", "overlapping_lines")} | {"noise": sc["noise"], "snr_db": snr})
        print(f"{sc['id']}: {scene['duration_s']:.0f} s, {scene['voices']}, {sc['noise']}, overlaps {overlaps}", flush=True)
    (root / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    (root / "audio.json").write_text(json.dumps({x["id"]: sha256(root / f"{x['id']}.wav") for x in index}, indent=1), encoding="utf-8")
    return index


# ---- run ------------------------------------------------------------------------------------------------------------
def run(root: Path, out: Path) -> None:
    from eval import blind_scenes as bs
    from eval.blind_scenes import sha256
    from eval.runlog import log_run
    from eval.scenes import transcriber

    dirty = subprocess.run(["git", "status", "--porcelain", "--", "jatayu", "web"], capture_output=True, text=True,
                           cwd=config.ROOT).stdout.strip()
    if dirty:
        raise SystemExit(f"jatayu/ or web/ has uncommitted changes; run on a committed build:\n{dirty}")
    if (out / "raw").exists():
        raise SystemExit(f"{out}/raw exists: a run is never overwritten")
    for sid, h in json.loads((root / "audio.json").read_text()).items():
        if sha256(root / f"{sid}.wav") != h:
            raise SystemExit(f"{sid}.wav differs from the hash taken when it was built")
    (out / "raw").mkdir(parents=True)
    start = log_run(config.ROOT / "results", runner="eval.r27_negation", split="r27-negation-dev", part="run", tag=out.name)
    asr, _ = transcriber(root / "asr_cache.jsonl")
    for x in json.loads((root / "index.json").read_text()):
        r = bs.run_scene(x["id"], asr, root)
        (out / "raw" / f"{x['id']}.view.json").write_text(json.dumps(r["view"], indent=1, default=str), encoding="utf-8")
        print(f"{x['id']}: rtf {r['timing']['rtf']}", flush=True)
    (out / "run_meta.json").write_text(json.dumps({"commit": start["commit"], "device": getattr(asr, "device", None),
                                                   "asr_cache": {"hits": asr.hits, "misses": asr.misses}}, indent=1), encoding="utf-8")


# ---- score ----------------------------------------------------------------------------------------------------------
def _ov(a: tuple[float, float], s: float, e: float) -> float:
    return (min(a[1], e) - max(a[0], s)) / max(a[1] - a[0], 1e-6)


def line_verdict(scene: dict, view: dict, n: int, drug: str, tag: str) -> dict:
    """One tagged line: what was made for its drug there (see the module doc)."""
    from eval import blind2_scenes as b2
    from eval.blind_scenes import scene_start
    from eval.scenes import RATE, predictions

    ln = next(x for x in scene["lines"] if x["n"] == n)
    name = b2.canon(drug)
    on = lambda span: _ov(span, ln["start_s"], ln["end_s"]) > 0.2  # noqa: E731
    ents = [p for p in predictions(view, scene_start(scene)) if p["kind"] == "medication" and p["name"] == name and on(p["span"])]
    recs = [r for r in view.get("not_given", []) if r["drug"] == name
            and any(on((s["start_sample"] / RATE, s["end_sample"] / RATE)) for s in r["segments"])]
    verdict = ("GIVEN" if any(p["intent"] == "given" for p in ents) else "entry, not given" if ents
               else "recorded not given" if recs else "no entry")
    return {"scene": scene["id"], "line": n, "tag": tag, "drug": drug, "text": ln["text"],
            "heard": " | ".join(s["transcript"] for s in view["segments"] if on((s["start_sample"] / RATE, s["end_sample"] / RATE))),
            "verdict": verdict, "entries": [f"{p['name']} {p['dose']}{p['unit'] or ''} {p['route']} ({p['intent']})" for p in ents],
            "records": [f"{r['reason']}: “{r['cue']}”" for r in recs]}


def lexicon_names(scene: dict) -> dict:
    """The drug names of the truth and of the tagged lines as the lexicon names them ("adrenaline" -> "epinephrine"), which is the
    name an entry carries. blind v2's NAME map has no adrenaline (its scenes have none); added here after the first probe showed
    N07 and N10 unmatched by name only. Procedures and unknown names are left as written."""
    from jatayu.lexicon import Lexicon

    lex = Lexicon.load()
    name = lambda n: lex.lookup_drug(n) or n  # noqa: E731
    return {**scene, "truth": [{**t, "name": name(t["name"])} if t["kind"] == "drug" else t for t in scene["truth"]],
            "no_entry": [{**x, "drug": name(x["drug"])} if x.get("drug") else x for x in scene["no_entry"]]}


def as_cancelled(scene: dict) -> dict:
    return {**scene, "no_entry": [{**x, "tag": "cancelled_order" if x["tag"] == "negated_order" else x["tag"]} for x in scene["no_entry"]]}


def score(root: Path, out: Path, step: str | None) -> dict:
    from eval import blind2_scenes as b2

    lines, drug_rows = [], []
    for x in json.loads((root / "index.json").read_text()):
        scene = lexicon_names(json.loads((root / f"{x['id']}.json").read_text()))
        view = json.loads((out / "raw" / f"{x['id']}.view.json").read_text())
        lines += [line_verdict(scene, view, ne["line"], ne["drug"], ne["tag"]) for ne in scene["no_entry"] if ne["tag"] in TAGS]
        drug_rows.append({"scene": x["id"], **b2.per_scene_row(x["id"], b2.score_scene(as_cancelled(scene), view)),
                          "not_given_records": len(view.get("not_given", []))})
    ext = []
    if step:
        for s in ("blind", "blind2"):
            for scene, view in json.loads((config.DATA_DIR / "r22" / step / f"{s}.json").read_text()):
                ext += [line_verdict(scene, view, ne["line"], EXTERNAL[(s, scene["id"], ne["line"])], ne["tag"]) | {"set": s}
                        for ne in scene.get("no_entry", []) if ne["tag"] in EXTERNAL_TAGS]
    n = lambda k: sum(r[k] for r in drug_rows)  # noqa: E731
    res = {"lines": lines, "external": ext, "drugs": drug_rows,
           "totals": {k: n(k) for k in ("truth_entries", "entries_found", "correct", "right_but_incomplete", "wrong_entries", "missed",
                                        "predicted", "false_entries_headline", "silent_dangerous_errors", "not_given_records")}
           | {"verdicts": {v: sum(r["verdict"] == v for r in lines) for v in ("recorded not given", "no entry", "entry, not given", "GIVEN")}}}
    (out / "scores.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (out / "report.md").write_text(report(res), encoding="utf-8")
    print(report(res))
    return res


def report(res: dict) -> str:
    def table(rows):
        L = ["| scene | line | tag | drug | heard | verdict | entries there | not-given records |", "|---|---|---|---|---|---|---|---|"]
        return L + [f"| {r['scene']} | {r['line']} | {r['tag']} | {r['drug']} | {r['heard']} | **{r['verdict']}** | "
                    f"{'; '.join(r['entries']) or '—'} | {'; '.join(r['records']) or '—'} |" for r in rows]
    t = res["totals"]
    L = ["# Round 27 part D: negation and cancellation (DEV scenes, written by the reader's author)", "",
         f"Lines: {t['verdicts']}. Whole scenes (blind v2's scorer): truth {t['truth_entries']}, found {t['entries_found']}, "
         f"correct {t['correct']}, incomplete {t['right_but_incomplete']}, wrong {t['wrong_entries']}, missed {t['missed']}, "
         f"false {t['false_entries_headline']}, silent dangerous {t['silent_dangerous_errors']}; not-given records {t['not_given_records']}.", "",
         *table(res["lines"]), ""]
    if res["external"]:
        L += ["## blind v1 known_gap_negation, blind v2 cancelled_order and historical_mention (not written by the reader's author)", "",
              *table(res["external"]), ""]
    L += ["## Per scene", "", "| scene | truth | found | correct | false | silent dangerous | not-given records |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['scene']} | {r['truth_entries']} | {r['entries_found']} | {r['correct']} | {r['false_entries_headline']} | "
          f"{r['silent_dangerous_errors']} | {r['not_given_records']} |" for r in res["drugs"]]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="part", required=True)
    sub.add_parser("build")
    sub.add_parser("run").add_argument("--out", type=Path, required=True)
    sc = sub.add_parser("score")
    sc.add_argument("--out", type=Path, required=True)
    sc.add_argument("--step")
    a = ap.parse_args(argv)
    if a.part == "build":
        build()
    elif a.part == "run":
        run(ROOT, a.out)
    else:
        score(ROOT, a.out, a.step)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
