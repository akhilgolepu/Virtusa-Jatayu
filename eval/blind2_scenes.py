"""Evaluator blind scenes v2 (round 20): audio from the lines as written, ONE run of the committed build 1a70947, scored by
the rules in the YAML header (the v1 rules, the two round-18 amendments and the additions marked NEW). TEST DATA ONLY.

    python -m eval.blind2_scenes build                                   # data/scenes/blind2 (git-ignored)
    python -m eval.blind2_scenes run   --out results/r20-blind2          # refuses if jatayu/ or web/ differ from 1a70947
    python -m eval.blind2_scenes score --out results/r20-blind2          # re-score the saved raw views

New file: no existing scorer is changed. `score_scene` also reads v1 scenes (same YAML format), and
tests/test_blind2_scorer.py checks that on the saved v1 views it agrees with the v1 scorer.

Choices that the header leaves open, fixed in this file before the run:
- truth names are mapped to the lexicon's canonical names (NAME), truth routes to its route codes (ROUTE).
  "bag valve mask" has no route code: an empty route is right and any code is wrong (as "mask" was in v1). "buccal" has no
  code either, but it is a route in the ordinary sense, so an entry without it is "right but incomplete", not correct.
- a truth with `expect: drug_not_in_lexicon` (tramadol), and aspirin said as Disprin ("a flag is acceptable"), is found by an
  entry that carries the flag drug_not_in_lexicon. An entry with the right name is taken first.
- described_switch: the truth patients are "P_boy" and "P_woman". The system only has numbers, so a number is a wrong
  patient and Unassigned is not.
- a site ("scalp", "left tibia") is in the truth but not in the header's list of what makes an entry correct: not scored.
- "flagged unclear" is judged from the entry's intent, which the review screen shows as a label on every unclear entry."""
from __future__ import annotations

import argparse
import csv
import json
import random
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np

from datagen.scenes import _noise_track, _speech, write_wav
from datagen.voices import TTS, Voice
from eval import blind_scenes as bs
from eval.blind_scenes import LEAD_IN_S, UNIT, _ov, clock_s, load_yaml, parse_noise, scene_start, sha256
from eval.runlog import log_run
from eval.scenes import RATE, predictions, transcriber
from eval.silent import record, summarise
from jatayu import config

YAML = config.ROOT / "eval" / "scenes_blind_v2.yaml"
ROOT = config.DATA_DIR / "scenes" / "blind2"
BUILD = "1a70947"
SEED = 2000
NAME = {**bs.NAME, "cervical collar": "spinal motion restriction", "suction": "airway suction", "dressing": "wound dressing",
        "bag valve mask ventilation": "bag-valve-mask ventilation", "glyceryl trinitrate": "nitroglycerin",
        "dextrose 10%": "dextrose", "io access": "intraosseous access"}
ROUTE = {**bs.ROUTE, "bag valve mask": None}
KNOWN_GAPS = ("known_gap_negation", "known_gap_vitals")
NOT_GIVEN = ("historical_mention", "cancelled_order")

# ---- voices: none of these was used for dev-A, dev-B or blind v1 ----------------------------------------------------
_ARCTIC = TTS / "en/en_US/arctic/medium/en_US-arctic-medium.onnx"
_LIBRI = TTS / "en/en_US/libritts_r/medium/en_US-libritts_r-medium.onnx"
_VCTK = TTS / "en/en_GB/vctk/medium/en_GB-vctk-medium.onnx"
# CMU ARCTIC speakers that festvox.org/cmu_arctic lists as Indian (ids from the Piper model's speaker_id_map)
INDIAN = [Voice("arctic-ksp", _ARCTIC, 3, "in"), Voice("arctic-axb", _ARCTIC, 15, "in"), Voice("arctic-aup", _ARCTIC, 13, "in"),
          Voice("arctic-slp", _ARCTIC, 12, "in"), Voice("arctic-gka", _ARCTIC, 17, "in")]
US = [Voice(f"libritts_r-{i}", _LIBRI, i, "us") for i in (11, 45, 102, 177, 233, 318, 404, 555, 678, 812)]
VCTK_NAMES = ("p225", "p226", "p227", "p228", "p229", "p230", "p231", "p232", "p233", "p236")


def gb_voices() -> list[Voice]:
    ids = json.loads(Path(f"{_VCTK}.json").read_text())["speaker_id_map"]
    return [Voice(f"vctk-{n}", _VCTK, ids[n], "gb") for n in VCTK_NAMES]


def pick_voices(index: int, roles: list[str]) -> tuple[dict, Voice | None]:
    """One Indian, one US and one GB voice per scene, by scene order; who gets which role is shuffled by the seed. A scene
    with two speaking roles gives the third voice to every other line of the lead (as v1 did), so three voices are heard."""
    pool = [INDIAN[index % len(INDIAN)], US[index % len(US)], gb_voices()[index % len(VCTK_NAMES)]]
    random.Random(SEED + index).shuffle(pool)
    return {r: pool[i] for i, r in enumerate(roles)}, pool[2] if len(roles) < 3 else None


# ---- build ----------------------------------------------------------------------------------------------------------
def build(yaml_path: Path = YAML, root: Path = ROOT) -> list[dict]:
    root.mkdir(parents=True, exist_ok=True)
    digest = sha256(yaml_path)
    index = []
    for k, sc in enumerate(load_yaml(yaml_path)):
        rng = random.Random(SEED + k)
        kinds, snr = parse_noise(sc["noise"])
        roles = sorted({ln[2] for ln in sc["lines"]}, key=("lead", "assist", "driver").index)
        voice_of, extra = pick_voices(k, roles)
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
        track = sum(t / float(np.sqrt(np.mean(t ** 2)) or 1.0) for t in tracks) / len(tracks)  # equal power per kind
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
                 "date": "2026-12-07", "set": "blind-v2"}
        assert len(scene["voices"]) >= 3 and "in" in scene["accents"]
        (root / f"{sc['id']}.json").write_text(json.dumps(scene, indent=1), encoding="utf-8")
        index.append({k2: scene[k2] for k2 in ("id", "duration_s", "voices", "accents", "overlapping_lines")} | {"noise": sc["noise"], "snr_db": snr})
        print(f"{sc['id']}: {scene['duration_s']:.0f} s, {scene['voices']}, {sc['noise']}, overlaps {overlaps}", flush=True)
    (root / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    return index


# ---- score ----------------------------------------------------------------------------------------------------------
def canon(name: str) -> str:
    return NAME.get(name.lower(), name.lower())


def unknown_ok(tr: dict) -> bool:
    """The truth accepts an entry flagged drug_not_in_lexicon in place of the drug's name. The note on Disprin has commas inside a
    YAML flow mapping, so "a flag is acceptable" is read as a key of its own."""
    return tr.get("expect", "").startswith("drug_not_in_lexicon") or "a flag is acceptable" in tr


def show(p: dict) -> str:
    return f"{p['name']} {'' if p['dose'] is None else p['dose']}{p['unit'] or ''} {p['route'] or ''}".strip()


def score_fields(tr: dict, p: dict) -> tuple[list[str], list[str]]:
    """(wrong, missing) among dose, unit and route."""
    if tr["kind"] != "drug":
        return [], []
    wrong, missing = [], []
    for f, want in (("dose", tr["dose"]), ("unit", UNIT.get(tr.get("unit"), tr.get("unit")))):
        if p[f] != want:
            (missing if p[f] is None else wrong).append(f)
    said = tr.get("route")
    want = ROUTE.get(said, said)
    if p["route"] != want and not (tr["name"] == "normal saline" and p["route"] is None):  # v1's note in B9: may be null
        (missing if p["route"] is None else wrong).append("route")
    return wrong, missing


def score_scene(scene: dict, view: dict) -> dict:
    """counts, details, records (round-18 format) and `entries`: one row per predicted entry with its status."""
    preds = predictions(view, scene_start(scene))
    lines = {ln["n"]: ln for ln in scene["lines"]}
    tag_of = {x["line"]: x["tag"] for x in scene["no_entry"]}
    truth = [{**t, "_name": canon(t["name"]), "_kind": "medication" if t["kind"] == "drug" else "procedure"} for t in scene["truth"]]
    spans = [[(lines[n]["start_s"], lines[n]["end_s"]) for n in t["lines"]] for t in truth]
    c: Counter = Counter()
    details, records, time_errors = [], [], []
    entries: list[dict] = [{"scene": scene["id"], "kind": p["kind"], "read": show(p), "patient": p["patient"], "basis": p["basis"],
                            "intent": p["intent"], "codes": p["codes"], "flagged": p["flagged"], "transcript": p["transcript"],
                            "status": "", "wrong": [], "missing": [], "category": None, "known_gap": False, "recorded": False,
                            "truth": None} for p in preds]

    # match: same kind and name (or the accepted not-in-lexicon flag), overlapping one of its lines; right name, closest dose first
    found: dict[int, int] = {}
    for ti in sorted(range(len(truth)), key=lambda i: spans[i][0][0]):
        tr, cands = truth[ti], []
        for i, p in enumerate(preds):
            named = p["name"] == tr["_name"]
            if i in found.values() or p["kind"] != tr["_kind"] or not (named or (unknown_ok(tr) and "drug_not_in_lexicon" in p["codes"])):
                continue
            ov = max(_ov(p["span"], a, b) for a, b in spans[ti])
            if ov > 0.2:
                cands.append((not named, p["dose"] != tr.get("dose") if tr["kind"] == "drug" else False, p["span"][0], -ov, i))
        if cands:
            found[ti] = min(cands)[-1]
    c["truth"], c["pred"], c["found"], c["pred_flagged"] = len(truth), len(preds), len(found), sum(p["flagged"] for p in preds)
    c["procedures"] = sum(t["kind"] == "procedure" for t in truth)
    c["procedures_found"] = sum(truth[ti]["kind"] == "procedure" for ti in found)

    for ti, tr in enumerate(truth):
        said = f"{tr['name']} {tr.get('dose', '')}{tr.get('unit') or ''} {tr.get('route') or ''}".strip()
        d = {"truth": said, "lines": tr["lines"], "via": tr.get("via")}
        details.append(d)
        if ti not in found:
            c["missed"] += 1
            d |= {"result": "missed", "near": [show(p) for p in preds if any(_ov(p["span"], a, b) > 0.2 for a, b in spans[ti])]}
            continue
        i = found[ti]
        p = preds[i]
        wrong, missing = score_fields(tr, p)
        who = bs.acceptable_patient(tr, p)
        if who == "wrong":
            wrong.insert(0, "patient")
        c[f"patient_{who}"] += 1
        if p["name"] != tr["_name"]:
            c["drug_unknown_flagged_as_expected"] += 1
        if tr["kind"] == "drug":
            c["intent_correct" if p["intent"] == tr["intent"] else "intent_unclear_when_given" if p["intent"] == "unclear" else "intent_wrong"] += 1
            if p["intent"] not in (tr["intent"], "unclear"):
                d["intent_wrong"] = f"read {p['intent']}, truth {tr['intent']}"
            c["route_missing"] += "route" in missing
            c["route_missing_no_code"] += "route" in missing and tr["route"] == "buccal"
        if p["t"] is not None:
            if tr.get("time_spoken"):
                a = b = clock_s(scene, tr["time_spoken"])
            elif tr.get("time_relative"):  # v1 only: "two minutes before line N"
                a = b = lines[int(tr["time_relative"].split()[-1])]["start_s"] - 120
            else:
                a, b = min(x for x, _ in spans[ti]), max(y for _, y in spans[ti])
            err = 0.0 if a <= p["t"] <= b else min(abs(p["t"] - a), abs(p["t"] - b))
            time_errors.append(round(err, 1))
            d["time_error_s"] = round(err, 1)
        status = "wrong" if wrong else "incomplete" if missing else "right"
        c[{"wrong": "wrong_entry", "incomplete": "right_but_incomplete", "right": "correct"}[status]] += 1
        d |= {"result": "found", "read": show(p), "patient_truth": tr["patient"], "patient_read": p["patient"], "patient_result": who,
              "basis": p["basis"], "wrong": wrong, "missing": missing, "flagged": p["flagged"], "codes": p["codes"], "intent": p["intent"]}
        entries[i] |= {"status": status, "wrong": wrong, "missing": missing, "recorded": True, "truth": f"{said} patient {tr['patient']}"}
        records.append(record(scene["id"], f"line {tr['lines']} {tr['name']}", p, wrong, missing, "matched", f"{said} patient {tr['patient']}"))

    # every other entry is false; some of them are dangerous as well
    dup_of: dict[int, list[int]] = {}
    for i, p in enumerate(preds):
        if i in found.values():
            continue
        over = [n for n, ln in lines.items() if _ov(p["span"], ln["start_s"], ln["end_s"]) > 0.2]
        on = [ti for ti, tr in enumerate(truth) if tr["_kind"] == p["kind"] and any(n in tr["lines"] for n in over)]
        same = [ti for ti in on if truth[ti]["_name"] == p["name"]]
        tags = [tag_of[n] for n in over if n in tag_of]
        wrong, what, said = [], None, ""
        if same:
            tr = truth[same[0]]
            dup_of.setdefault(same[0], []).append(i)
            cat = "unmerged_repeat" if tr["kind"] != "drug" or p["dose"] == tr.get("dose") else "other_value_of_a_real_order"
            if p["patient"] and tr["patient"] not in ("only", p["patient"]):
                wrong, what, said = ["patient"], f"line {tr['lines']} {p['name']} (extra copy)", f"patient {tr['patient']}"
        elif tags:
            cat = next((t for t in tags if t in NOT_GIVEN), tags[0])
            if cat in NOT_GIVEN and p["intent"] == "given":  # NEW rule: recorded as given, and it was not
                wrong, what, said = ["not_given"], f"line {over} {p['name']} ({cat})", f"not given ({cat})"
        elif on and p["kind"] == "medication":
            tr = truth[on[0]]
            cat, wrong, what, said = "wrong_drug", ["drug"], f"line {tr['lines']} said {tr['name']}, read {p['name']}", tr["name"]
        else:
            cat = "no_truth_for_these_lines"
        gap = cat in KNOWN_GAPS
        c["false"] += 1
        c[f"false_{cat}"] += 1
        c["false_known_gap"] += gap
        entries[i] |= {"status": "false", "category": cat, "wrong": wrong, "known_gap": gap, "recorded": bool(wrong), "truth": said or None}
        details.append({"false_entry": show(p), "category": cat, "lines": over, "flagged": p["flagged"], "codes": p["codes"],
                        "intent": p["intent"], "patient_read": p["patient"], "dangerous": wrong})
        if wrong:
            records.append(record(scene["id"], what, p, wrong, [], {"drug": "wrong_drug", "patient": "extra_copy", "not_given": "not_given"}[wrong[0]], said))

    # merging: an order and its confirmation are one entry, a second dose is not
    for ti, i in found.items():
        tr = truth[ti]
        if len(tr["lines"]) > 1:
            c["merge_expected"] += 1
            c["merged_correctly"] += not dup_of.get(ti)
        for oi, o in enumerate(truth):
            if oi != ti and (o["_name"], o["_kind"]) == (tr["_name"], tr["_kind"]) and \
                    any(_ov(ev, a, b) > 0.2 for ev in preds[i]["evidence"] for a, b in spans[oi]):
                c["false_merges"] += 1
                details.append({"false_merge": f"{tr['name']}: entry for lines {tr['lines']} also holds lines {o['lines']}"})
                break
    for m in view.get("drug_mentions", []):
        c["mentions"] += 1
        over = [n for n, ln in lines.items() if _ov((m["start_sample"] / RATE, m["end_sample"] / RATE), ln["start_s"], ln["end_s"]) > 0.2]
        if any(n in tr["lines"] for tr in truth for n in over):
            c["mentions_on_a_real_order"] += 1
            details.append({"mention_on_real_order": m.get("drug"), "lines": over})
    # the corrected value must not be recorded: C8 "micrograms, sorry, milligrams"; v1's B5 "ten, sorry, five"
    for tr in truth:
        note = tr.get("note", "")
        if note.startswith("later unit wins"):
            c["correction_old_value_recorded"] += any(p["name"] == tr["_name"] and p["unit"] == "mcg" for p in preds)
        elif note.startswith("later value wins"):
            c["correction_old_value_recorded"] += any(p["name"] == tr["_name"] and p["dose"] == 10 for p in preds)
    return {"counts": c, "details": details, "records": records, "entries": entries, "time_errors": time_errors}


# ---- run ------------------------------------------------------------------------------------------------------------
def require_build() -> None:
    out = subprocess.run(["git", "diff", "--stat", BUILD, "--", "jatayu", "web"], capture_output=True, text=True, cwd=config.ROOT, check=True)
    new = subprocess.run(["git", "status", "--porcelain", "--", "jatayu", "web"], capture_output=True, text=True, cwd=config.ROOT, check=True)
    if out.stdout.strip() or new.stdout.strip():
        raise SystemExit(f"jatayu/ or web/ differ from {BUILD}; the first run needs that build:\n{out.stdout}{new.stdout}")


def run(root: Path, out: Path, label: str) -> None:
    require_build()
    if (out / "raw").exists():
        raise SystemExit(f"{out}/raw exists: the first run is made once")
    (out / "raw").mkdir(parents=True)
    start = log_run(config.ROOT / "results", runner="eval.blind2_scenes", split=label.lower(), part="run")
    asr, load_s = transcriber(root / "asr_cache.jsonl")
    timings = []
    for x in json.loads((root / "index.json").read_text()):
        r = bs.run_scene(x["id"], asr, root)
        (out / "raw" / f"{x['id']}.view.json").write_text(json.dumps(r["view"], indent=1, default=str), encoding="utf-8")
        timings.append(r["timing"])
        print(f"{x['id']}: rtf {r['timing']['rtf']}", flush=True)
    meta = {"label": label, "commit": start["commit"], "system_build": BUILD, "device": asr.device, "model_load_s": round(load_s, 2),
            "rtf": round(sum(t["process_s"] for t in timings) / sum(t["audio_s"] for t in timings), 4),
            "max_lag_s": max(t["max_lag_s"] for t in timings), "asr_cache": {"hits": asr.hits, "misses": asr.misses}}
    (out / "run_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


def per_scene_row(sid: str, s: dict) -> dict:
    c, recs, ents = s["counts"], s["records"], s["entries"]
    bad = [r for r in recs if r["wrong"]]
    n = lambda f, flagged: sum(f in r["wrong"] and r["flagged"] == flagged for r in bad)  # noqa: E731
    trig = Counter(code for e in ents for code in e["codes"])
    return {"scene": sid, "truth_entries": c["truth"], "entries_found": c["found"], "correct": c["correct"],
            "right_but_incomplete": c["right_but_incomplete"], "wrong_entries": c["wrong_entry"], "missed": c["missed"],
            "predicted": c["pred"], "false_entries_headline": c["false"] - c["false_known_gap"],
            **{f"false_{k}": c[f"false_{k}"] for k in ("known_gap_negation", "known_gap_vitals", "historical_mention", "cancelled_order",
                                                        "chatter", "pain_score_remark", "unmerged_repeat", "other_value_of_a_real_order",
                                                        "wrong_drug", "no_truth_for_these_lines")},
            **{f"{'wrong' if f != 'not_given' else 'recorded'}_{f}_{k}": n(f, k == "flagged")
               for f in ("patient", "drug", "dose", "unit", "route", "not_given") for k in ("flagged", "silent")},
            "silent_dangerous_errors": sum(not r["flagged"] for r in bad),
            "patient_unassigned": c["patient_unassigned"], "patient_assumed_acceptable": c["patient_assumed"],
            "route_missing": c["route_missing"], "merge_expected": c["merge_expected"], "merged_correctly": c["merged_correctly"],
            "false_merges": c["false_merges"], "procedures": c["procedures"], "procedures_found": c["procedures_found"],
            "time_error_median_s": round(float(np.median(s["time_errors"])), 1) if s["time_errors"] else None,
            "time_error_max_s": max(s["time_errors"], default=None),
            "entries_warned": c["pred_flagged"], "warnings_by_trigger": "; ".join(f"{k} {v}" for k, v in trig.most_common())}


def score_all(root: Path, views: list[tuple[dict, dict]], out: Path, label: str, meta: dict | None = None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    total, rows, recs, details, errs, ents = Counter(), [], [], {}, [], []
    for scene, view in views:
        s = score_scene(scene, view)
        total.update(s["counts"])
        rows.append(per_scene_row(scene["id"], s))
        recs, errs, ents = recs + s["records"], errs + s["time_errors"], ents + s["entries"]
        details[scene["id"]] = s["details"]
    tot_row = {"scene": "TOTAL"} | {k: sum(r[k] for r in rows) for k in rows[0] if isinstance(rows[0][k], int) and not k.startswith("time_")}
    tot_row |= {"time_error_median_s": round(float(np.median(errs)), 1) if errs else None, "time_error_max_s": max(errs, default=None),
                "warnings_by_trigger": "; ".join(f"{k} {v}" for k, v in Counter(x for e in ents for x in e["codes"]).most_common())}
    m = {"label": label, "scenes": len(rows), "counts": dict(sorted(total.items())), "silent_dangerous": summarise(recs, total["pred"], total["pred_flagged"]),
         "time_error": {"n": len(errs), "median_s": tot_row["time_error_median_s"], "max_s": tot_row["time_error_max_s"]}, **(meta or {})}
    (out / "metrics.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    (out / "details.json").write_text(json.dumps(details, indent=1), encoding="utf-8")
    (out / "entries.json").write_text(json.dumps(ents, indent=1), encoding="utf-8")
    with open(out / "per_scene.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows([*rows, tot_row])
    return m


def raw_views(root: Path, out: Path) -> list[tuple[dict, dict]]:
    return [(json.loads((root / f"{x['id']}.json").read_text()), json.loads((out / "raw" / f"{x['id']}.view.json").read_text()))
            for x in json.loads((root / "index.json").read_text())]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("part", choices=["build", "run", "score"])
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--out", type=Path, default=config.ROOT / "results" / "r20-blind2")
    ap.add_argument("--label", default="BLIND v2 first run")
    a = ap.parse_args(argv)
    if a.part == "build":
        build(YAML, a.root)
    elif a.part == "run":
        run(a.root, a.out, a.label)
    else:
        m = score_all(a.root, raw_views(a.root, a.out), a.out, a.label, json.loads((a.out / "run_meta.json").read_text()))
        print(json.dumps({k: v for k, v in m["silent_dangerous"].items() if not isinstance(v, list)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
