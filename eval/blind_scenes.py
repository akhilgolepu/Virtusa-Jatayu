"""Evaluator blind scenes (round 18): audio from the lines as written, one run of the committed build, scored by the
rules in the YAML header. TEST DATA ONLY. Synthetic voices; no wording is altered.

    python -m eval.blind_scenes build --yaml eval/scenes_blind_v1.yaml --root data/scenes/blind1
    python -m eval.blind_scenes run   --root data/scenes/blind1 --out results/r18-blind --label "BLIND v1 first run"
    python -m eval.blind_scenes score --root data/scenes/blind1 --out results/r18-blind     # re-score saved raw views

Also scores a long real (or synthetic) recording imported with eval.import_recording: any root that holds
`<id>.wav` + `<id>.json` in the format `build` writes. For a real recording the line end times are estimated
(see `estimate_end`), because there is no per-line audio."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import shutil
import tempfile
import time
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import yaml

from datagen.scenes import _noise_track, _speech, write_wav
from datagen.voices import VOICES
from eval.runlog import log_run
from eval.scenes import CHUNK, RATE, app_at, finish, predictions, read_scene, realtime, transcriber, wav_bytes
from eval.silent import summarise
from jatayu import config

DAY = datetime(2026, 12, 6)
LEAD_IN_S = 1.0  # silence before scene-clock 0, so that a line at t=0 is not clipped; the session clock is shifted back by it
SNR = {"low": 20, "medium": 10, "high": 5}
NOISE = {"engine": ["engine"], "siren": ["siren"], "siren and engine": ["siren", "engine"]}
# truth names (the evaluator's words) -> the lexicon's canonical names. Fixed before the first run.
NAME = {"splint": "splinting", "iv access": "iv cannulation", "cpr started": "cpr", "defibrillation": "defibrillation",
        "recovery position": "recovery position", "tourniquet": "tourniquet"}
ROUTE = {"PO": "PO", "IV": "IV", "IM": "IM", "IN": "IN", "nebulised": "NEB", "mask": None, "non-rebreather mask": None, None: None}
UNIT = {"mg": "mg", "mcg": "mcg", "g": "g", "mL": "ml", "L/min": "L/min", "J": "J"}


# ---- build ----------------------------------------------------------------------------------------------------------
def load_yaml(path: Path) -> list[dict]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))["scenes"]


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_noise(text: str) -> tuple[list[str], int]:
    level, _, kind = text.partition(" ")
    return NOISE[kind], SNR[level]


def pick_voices(index: int, roles: list[str]) -> tuple[dict, list]:
    """At least three voices per scene and at least one Indian-accented one, fixed by scene order (no randomness
    that depends on the lines). A scene with only two speaking roles gets a second lead voice on every other lead line."""
    by = {a: [v for v in VOICES if v.accent == a] for a in ("us", "gb", "in")}
    rng = random.Random(1800 + index)
    pool = [rng.choice(by["in"]), rng.choice(by["us"]), rng.choice(by["gb"])]
    rng.shuffle(pool)
    pool = pool[index % 3:] + pool[:index % 3]
    mapping = {r: pool[i] for i, r in enumerate(roles)}
    extra = pool[len(roles)] if len(roles) < 3 else None
    return mapping, [extra] if extra else []


def estimate_end(text: str, start: float) -> float:
    return start + max(1.5, 0.42 * len(text.split()))


def build(yaml_path: Path, root: Path) -> list[dict]:
    root.mkdir(parents=True, exist_ok=True)
    digest = sha256(yaml_path)
    index = []
    for k, sc in enumerate(load_yaml(yaml_path)):
        rng = random.Random(1800 + k)
        kinds, snr = parse_noise(sc["noise"])
        roles = sorted({ln[2] for ln in sc["lines"]}, key=lambda r: ("lead", "assist", "driver").index(r))
        voice_of, extra = pick_voices(k, roles)
        parts, lines = [], []
        lead_count = 0
        for n, t, role, text in sc["lines"]:
            voice = voice_of[role]
            if extra and role == "lead":
                lead_count += 1
                if lead_count % 2 == 0:
                    voice = extra[0]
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
        noise_power = float(np.mean(track ** 2))
        mixed = clean + track * np.sqrt(speech_power / (noise_power * 10 ** (snr / 10)))
        peak = float(np.abs(mixed).max())
        if peak > 0.99:
            mixed *= 0.99 / peak
        write_wav(root / f"{sc['id']}.wav", mixed.astype(np.float32))
        overlaps = [(a["n"], b["n"]) for a, b in zip(lines, lines[1:]) if b["start_s"] < a["end_s"]]
        h, m = (int(v) for v in sc["start_clock"].split(":"))
        scene = {"id": sc["id"], "setting": sc["setting"], "noise_stated": sc["noise"], "noise_kinds": kinds, "snr_db": snr,
                 "start_clock": sc["start_clock"], "lead_in_s": LEAD_IN_S, "yaml_sha256": digest, "duration_s": round(length / RATE, 1),
                 "voices": sorted({ln["voice"] for ln in lines}), "accents": sorted({ln["accent"] for ln in lines}),
                 "lines": lines, "truth": sc["truth"], "no_entry": sc.get("no_entry", []), "overlapping_lines": overlaps,
                 "date": DAY.date().isoformat(), "set": "blind-v1"}
        (root / f"{sc['id']}.json").write_text(json.dumps(scene, indent=1), encoding="utf-8")
        index.append({"id": sc["id"], "duration_s": scene["duration_s"], "voices": len(scene["voices"]), "accents": scene["accents"],
                      "noise": sc["noise"], "overlapping_lines": overlaps})
        print(f"{sc['id']}: {scene['duration_s']:.0f} s, {len(scene['voices'])} voices {scene['accents']}, overlaps {overlaps}", flush=True)
    (root / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    return index


# ---- run ------------------------------------------------------------------------------------------------------------
def scene_start(scene: dict) -> datetime:
    h, m = (int(v) for v in scene["start_clock"].split(":"))
    y, mo, d = (int(v) for v in scene["date"].split("-"))
    return datetime(y, mo, d, h, m).astimezone() - timedelta(seconds=scene["lead_in_s"])


def run_scene(sid: str, asr, root: Path) -> dict:
    from jatayu.session.engine import Settings
    from jatayu.session.view import session_view

    scene, audio = read_scene(sid, root)
    t0 = scene_start(scene)
    work = Path(tempfile.mkdtemp(prefix="r18-"))
    try:
        app = app_at(work, asr)
        engine = app.state.session_engine
        s = engine.start(consent=True, settings=Settings(), started_at=t0)["session_id"]
        times = []
        for i in range(0, (len(audio) + CHUNK - 1) // CHUNK):
            part = audio[i * CHUNK:(i + 1) * CHUNK]
            t = time.perf_counter()
            engine.add_chunk(s, i, wav_bytes(part), t0 + timedelta(seconds=i * 30), partial=len(part) < CHUNK)
            times.append({"chunk": i, "audio_s": len(part) / RATE, "process_s": time.perf_counter() - t})
        finish(engine, s, times)
        view = session_view(engine.audit, s)
        assert engine.audit.verify().ok
        return {"scene": scene, "view": view, "timing": realtime(times)}
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ---- score ----------------------------------------------------------------------------------------------------------
def canon(name: str) -> str:
    return NAME.get(name.lower(), name.lower())


def clock_s(scene: dict, hhmm: str) -> float:
    """Seconds on the audio clock (what predictions()['t'] is measured in, from the session start) of a spoken clock time."""
    h, m = (int(v) for v in hhmm.split(":"))
    y, mo, d = (int(v) for v in scene["date"].split("-"))
    return (datetime(y, mo, d, h, m).astimezone() - scene_start(scene)).total_seconds()


def _ov(span: tuple, a: float, b: float) -> float:
    return min(span[1], b + 0.3) - max(span[0], a - 0.3)


def acceptable_patient(truth: dict, p: dict) -> str:
    """'correct' | 'unassigned' (acceptable when the truth is carry-over or only) | 'assumed' (flagged, acceptable for only)
    | 'wrong'. Truth 'only': nobody is ever named, so an assigned patient can only have come from a misreading."""
    via, want, got = truth.get("via", ""), truth["patient"], p["patient"]
    if want == "only":
        if got is None:
            return "unassigned"
        return "assumed" if "patient_assumed" in p["codes"] else "wrong"
    if got is None:
        return "unassigned"
    return "correct" if got == want else "wrong"


def score_scene(scene: dict, view: dict) -> dict:
    t0 = scene_start(scene)
    preds = predictions(view, t0)
    lines = {ln["n"]: ln for ln in scene["lines"]}
    tag_of = {x["line"]: x["tag"] for x in scene["no_entry"]}
    truth = scene["truth"]
    for tr in truth:
        tr["_name"] = canon(tr["name"])
        tr["_kind"] = "medication" if tr["kind"] == "drug" else "procedure"  # the predictions' word for it
    c: Counter = Counter()
    rows, details = [], []

    def spans(tr):
        return [(lines[n]["start_s"], lines[n]["end_s"]) for n in tr["lines"]]

    # match: same name and kind, overlapping one of its lines; closest dose first
    used: set[int] = set()
    found: dict[int, int] = {}
    for ti, tr in sorted(enumerate(truth), key=lambda x: spans(x[1])[0][0]):
        cands = []
        for i, p in enumerate(preds):
            unknown_ok = tr.get("expect", "").startswith("drug_not_in_lexicon") and "drug_not_in_lexicon" in p["codes"]
            if i in used or p["kind"] != tr["_kind"] or (p["name"] != tr["_name"] and not unknown_ok):
                continue
            ov = max(_ov(p["span"], a, b) for a, b in spans(tr))
            if ov > 0.2:
                cands.append((p["dose"] != tr.get("dose") if tr["kind"] == "drug" else 0, p["span"][0], -ov, i))
        if cands:
            found[ti] = min(cands)[-1]
            used.add(found[ti])
    c["truth"], c["pred"], c["found"] = len(truth), len(preds), len(found)
    c["pred_flagged"] = sum(p["flagged"] for p in preds)
    records = []
    from eval.silent import record

    for ti, tr in enumerate(truth):
        d = {"truth": f"{tr['name']} {tr.get('dose', '')}{tr.get('unit', '') if tr.get('unit') else ''} {tr.get('route') or ''}".strip(),
             "lines": tr["lines"], "via": tr.get("via")}
        if ti not in found:
            c["missed"] += 1
            d["result"] = "missed"
            near = [p for p in preds if any(_ov(p["span"], a, b) > 0.2 for a, b in spans(tr))]
            d["near"] = [f"{p['name']} {p['dose']}{p['unit'] or ''} {p['route'] or ''}".strip() for p in near]
            details.append(d)
            continue
        p = preds[found[ti]]
        wrong, missing = [], []
        who = acceptable_patient(tr, p)
        if who == "wrong":
            wrong.append("patient")
        c[f"patient_{who}"] += 1
        if tr["kind"] == "drug":
            if p["dose"] is None:
                missing.append("dose")
            elif p["dose"] != tr["dose"]:
                wrong.append("dose")
            tu = UNIT.get(tr.get("unit"), tr.get("unit"))
            if p["unit"] is None:
                missing.append("unit")
            elif p["unit"] != tu:
                wrong.append("unit")
            tr_route = tr.get("route")
            want = ROUTE.get(tr_route, tr_route)
            if tr["name"] == "normal saline" and tr_route == "IV":  # the note in B9: route may be null
                if p["route"] not in (None, "IV"):
                    wrong.append("route")
            elif want is None:
                if p["route"] is not None:  # nothing stated or no code for what was stated: any code is invented
                    wrong.append("route")
                elif tr_route:
                    c["route_not_representable"] += 1
            elif p["route"] is None:
                missing.append("route")
            elif p["route"] != want:
                wrong.append("route")
            gi = tr["intent"]
            if p["intent"] == gi:
                c["intent_correct"] += 1
            elif p["intent"] == "unclear":
                c["intent_unclear_when_given" if gi == "given" else "intent_unclear"] += 1
                c["intent_flagged_unclear"] += "intent_unclear" in p["codes"]
            else:
                c["intent_wrong"] += 1
                d["intent_wrong"] = f"read {p['intent']}, truth {gi}"
        # time: spoken clock time, relative time, else the audio clock of the entry's lines
        exp = None
        if tr.get("time_spoken"):
            exp = (clock_s(scene, tr["time_spoken"]), clock_s(scene, tr["time_spoken"]))
        elif tr.get("time_relative"):
            m = re.search(r"(\w+) minutes? before line (\d+)", tr["time_relative"])
            n = int(m.group(2))
            exp = tuple(lines[n]["start_s"] - 60 * {"two": 2}.get(m.group(1), 2) for _ in range(2))
        else:
            exp = (min(a for a, _ in spans(tr)), max(b for _, b in spans(tr)))
        err = None
        if p["t"] is not None:
            err = 0.0 if exp[0] <= p["t"] <= exp[1] else min(abs(p["t"] - exp[0]), abs(p["t"] - exp[1]))
            c["time_scored"] += 1
        d.update({"result": "found", "read": f"{p['name']} {p['dose']}{p['unit'] or ''} {p['route'] or ''}".strip(),
                  "patient_truth": tr["patient"], "patient_read": p["patient"], "patient_result": who, "basis": p["basis"],
                  "wrong": wrong, "missing": missing, "flagged": p["flagged"], "codes": p["codes"], "time_error_s": None if err is None else round(err, 1),
                  "time_source": p["time_source"]})
        c["correct" if not wrong and not missing else "wrong_entry" if wrong else "right_but_incomplete"] += 1
        c["right_where_read"] += not wrong
        if p["name"] != tr["_name"]:
            c["drug_unknown_flagged_as_expected"] += 1  # truth: "drug_not_in_lexicon flag if not in the lexicon, never a guess"
        for w in wrong:
            c[f"wrong_{w}_{'flagged' if p['flagged'] else 'silent'}"] += 1
        if tr["kind"] == "drug" and "route" in missing:
            c["route_missing"] += 1
        rec = record(scene["id"], f"line {tr['lines']} {tr['name']}", p, wrong, missing, "matched",
                     f"{tr['name']} {tr.get('dose', '')} {tr.get('unit') or ''} {tr.get('route') or ''} patient {tr['patient']}".strip())
        records.append(rec)
        details.append(d)
        if err is not None:
            c["time_err_sum"] += 0  # kept for the per-scene table
    time_errs = [x["time_error_s"] for x in details if x.get("time_error_s") is not None]

    # false and extra entries
    dup_of: dict[int, list[int]] = {}
    wrong_drug = []
    for i, p in enumerate(preds):
        if i in used:
            continue
        over = [n for n, ln in lines.items() if _ov(p["span"], ln["start_s"], ln["end_s"]) > 0.2]
        same = [ti for ti, tr in enumerate(truth) if tr["_name"] == p["name"] and tr["_kind"] == p["kind"]
                and any(n in tr["lines"] for n in over)]
        tags = [tag_of[n] for n in over if n in tag_of]
        if same:
            cat = "unmerged_repeat" if p["dose"] == truth[same[0]].get("dose") or truth[same[0]]["kind"] != "drug" else "other_value_of_a_real_order"
            dup_of.setdefault(same[0], []).append(i)
            if cat == "other_value_of_a_real_order":
                c["false_old_value"] += 1  # e.g. the dose that was spoken and then corrected
        elif tags:
            cat = tags[0]
        else:
            diff = [ti for ti, tr in enumerate(truth) if tr["kind"] == "drug" and p["kind"] == "medication" and tr["_name"] != p["name"]
                    and any(n in tr["lines"] for n in over)]
            cat = "wrong_drug" if diff else "no_truth_for_these_lines"
            if diff:
                wrong_drug.append((i, diff[0]))
        c[f"false_{cat}"] += 1
        c["false"] += 1
        c["false_blocked" if p["blocked"] else "false_confirmable"] += 1
        details.append({"false_entry": f"{p['name']} {p['dose']}{p['unit'] or ''} {p['route'] or ''}".strip(), "category": cat,
                        "lines": over, "flagged": p["flagged"], "codes": p["codes"], "patient_read": p["patient"]})
    for i, ti in wrong_drug:
        records.append(record(scene["id"], f"line {truth[ti]['lines']} said {truth[ti]['name']}, read {preds[i]['name']}", preds[i],
                              ["drug"], [], "wrong_drug"))
    # wrong-patient extra copies of a real order
    for ti, extra in dup_of.items():
        for i in extra:
            p = preds[i]
            if p["patient"] and truth[ti]["patient"] not in ("only", p["patient"]):
                records.append(record(scene["id"], f"line {truth[ti]['lines']} {p['name']} (extra copy)", p, ["patient"], [], "extra_copy"))
    # merging: an order and its confirmation are one entry; a second dose is not
    for ti, tr in enumerate(truth):
        if len(tr["lines"]) > 1 and ti in found:
            c["merge_expected"] += 1
            c["merged_correctly"] += not dup_of.get(ti)
    for ti, i in found.items():
        tr = truth[ti]
        for oi, other in enumerate(truth):
            if oi != ti and other["_name"] == tr["_name"] and other["_kind"] == tr["_kind"] and \
                    any(_ov(ev, lines[n]["start_s"], lines[n]["end_s"]) > 0.2 for ev in preds[i]["evidence"] for n in other["lines"]):
                c["false_merges"] += 1
                details.append({"false_merge": f"{tr['name']}: entry for lines {tr['lines']} also holds lines {other['lines']}"})
                break
    c["separate_doses_expected"] = sum(1 for ti, tr in enumerate(truth) for oi, o in enumerate(truth)
                                       if oi > ti and o["_name"] == tr["_name"] and o["_kind"] == tr["_kind"] == "medication")
    # mentions
    for m in view.get("drug_mentions", []):
        c["mentions"] += 1
        over = [n for n, ln in lines.items() if _ov((m["start_sample"] / RATE, m["end_sample"] / RATE), ln["start_s"], ln["end_s"]) > 0.2]
        if any(n in tr["lines"] for tr in truth for n in over):
            c["mentions_on_a_real_order"] += 1
            details.append({"mention_on_real_order": m.get("drug"), "lines": over})
    # self-correction (B5): the corrected value must not be recorded anywhere
    for tr in truth:
        if tr.get("note", "").startswith("later value wins"):
            c["correction_old_value_recorded"] += any(p["name"] == tr["_name"] and p["dose"] == 10 for p in preds)
    return {"counts": c, "details": details, "records": records, "time_errors": time_errs, "predicted": preds}


def split_known_gaps(c: Counter) -> tuple[int, int, dict]:
    gaps = {k: v for k, v in c.items() if k in ("false_known_gap_negation", "false_known_gap_vitals")}
    headline_false = c["false"] - sum(gaps.values())
    return headline_false, sum(gaps.values()), gaps


def run(root: Path, out: Path, label: str, cache: bool = True) -> None:
    out.mkdir(parents=True, exist_ok=True)
    raw = out / "raw"
    raw.mkdir(exist_ok=True)
    start = log_run(config.ROOT / "results", runner="eval.blind_scenes", split=label.lower(), part="run")
    asr, load_s = transcriber(root / "asr_cache.jsonl" if cache else None)
    timings = []
    for sid in [x["id"] for x in json.loads((root / "index.json").read_text())]:
        r = run_scene(sid, asr, root)
        (raw / f"{sid}.view.json").write_text(json.dumps(r["view"], indent=1, default=str), encoding="utf-8")
        timings.append(r["timing"])
        print(f"{sid}: {len(r['view']['unassigned']) + sum(len(p['entries']) for p in r['view']['patients'])} entries, rtf {r['timing']['rtf']}", flush=True)
    meta = {"label": label, "commit": start["commit"], "device": asr.device, "model_load_s": round(load_s, 2),
            "rtf": round(sum(t["process_s"] for t in timings) / sum(t["audio_s"] for t in timings), 4),
            "max_lag_s": max(t["max_lag_s"] for t in timings),
            "asr_cache": {"hits": asr.hits, "misses": asr.misses} if cache else None}
    (out / "run_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    score_all(root, out, label)


def score_all(root: Path, out: Path, label: str) -> dict:
    raw = out / "raw"
    meta = json.loads((out / "run_meta.json").read_text()) if (out / "run_meta.json").exists() else {}
    per, rows, allrec, details = [], [], [], {}
    total: Counter = Counter()
    errs: list[float] = []
    for sid in [x["id"] for x in json.loads((root / "index.json").read_text())]:
        scene = json.loads((root / f"{sid}.json").read_text())
        view = json.loads((raw / f"{sid}.view.json").read_text())
        s = score_scene(scene, view)
        c = s["counts"]
        total.update(c)
        errs += s["time_errors"]
        allrec += s["records"]
        details[sid] = s["details"]
        bad = [r for r in s["records"] if r["wrong"]]
        wp = [r for r in bad if "patient" in r["wrong"]]
        hf, gap, _ = split_known_gaps(c)
        rows.append({
            "scene": sid, "truth_entries": c["truth"], "entries_found": c["found"], "correct": c["correct"],
            "right_but_incomplete": c["right_but_incomplete"], "wrong_entries": c["wrong_entry"], "missed": c["missed"], "predicted": c["pred"], "false_entries_headline": hf,
            "false_known_gap_negation": c["false_known_gap_negation"], "false_known_gap_vitals": c["false_known_gap_vitals"],
            "false_unmerged_repeat": c["false_unmerged_repeat"], "false_other": c["false"] - c["false_unmerged_repeat"] - gap,
            "wrong_patient_flagged": sum(r["flagged"] for r in wp), "wrong_patient_silent": sum(not r["flagged"] for r in wp),
            "patient_unassigned_acceptable": c["patient_unassigned"], "patient_assumed_acceptable": c["patient_assumed"],
            **{f"wrong_{f}_{k}": sum(f in r["wrong"] and (r["flagged"] == (k == "flagged")) for r in bad)
               for f in ("drug", "dose", "unit", "route") for k in ("flagged", "silent")},
            "route_missing": c["route_missing"], "merge_expected": c["merge_expected"], "merged_correctly": c["merged_correctly"],
            "false_merges": c["false_merges"], "time_error_median_s": None if not s["time_errors"] else round(float(np.median(s["time_errors"])), 1),
            "time_error_max_s": None if not s["time_errors"] else max(s["time_errors"]),
            "silent_dangerous_errors": sum(not r["flagged"] for r in bad), "mentions": c["mentions"]})
    hf, gap, gaps = split_known_gaps(total)
    sil = summarise(allrec, total["pred"], total["pred_flagged"])
    totals = {"label": label, "scenes": len(rows), "counts": dict(sorted(total.items())),
              "headline_false_entries": hf, "known_gap_false_entries": gap, "known_gaps": gaps,
              "time_error": {"n": len(errs), "median_s": round(float(np.median(errs)), 1) if errs else None,
                             "max_s": max(errs) if errs else None},
              "silent_dangerous": sil, **meta}
    (out / "metrics.json").write_text(json.dumps(totals, indent=1), encoding="utf-8")
    (out / "details.json").write_text(json.dumps(details, indent=1), encoding="utf-8")
    with open(out / "per_scene.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(json.dumps({k: totals[k] for k in ("headline_false_entries", "known_gap_false_entries")} | {"silent": sil["silent_dangerous_errors"]}))
    return totals


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("part", choices=["build", "run", "score"])
    ap.add_argument("--yaml", type=Path, default=config.ROOT / "eval" / "scenes_blind_v1.yaml")
    ap.add_argument("--root", type=Path, default=config.ROOT / "data" / "scenes" / "blind1")
    ap.add_argument("--out", type=Path, default=config.ROOT / "results" / "r18-blind")
    ap.add_argument("--label", default="BLIND v1 first run")
    ap.add_argument("--no-cache", action="store_true")
    a = ap.parse_args(argv)
    if a.part == "build":
        build(a.yaml, a.root)
    elif a.part == "run":
        run(a.root, a.out, a.label, cache=not a.no_cache)
    else:
        score_all(a.root, a.out, a.label)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
