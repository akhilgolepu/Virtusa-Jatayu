"""Hands-free mode on the dev scenes (round 16). DEV (synthetic scenes): never a headline.

    python -m datagen.scenes                      # build the scenes (seed 16)
    python -m eval.scenes run                     # score every scene
    python -m eval.scenes long                    # a 60-minute session: RTF, backlog, memory, view time
    python -m eval.scenes recovery                # kill -9 mid-session, restart, compare with an uninterrupted run
    python -m eval.scenes report                  # results/r16-scenes/report.md

Chunks are fed as fast as they are processed; the backlog a real-time capture would have had is computed from each
chunk's measured processing time. Only aggregates and scene ids are written: no transcripts."""
from __future__ import annotations

import argparse
import csv
import json
import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import wave
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from datagen.scenes import OUT as SCENES
from eval.runlog import log_run
from jatayu import config

RATE = 16000
CHUNK = 30 * RATE
T0 = datetime(2026, 12, 4, 9, 0, 0).astimezone()
OUT = config.ROOT / "results" / "r16-scenes"
FIELDS = ("dose", "unit", "route")


# ---- running --------------------------------------------------------------------------------------------------------
def read_scene(sid: str, root: Path = SCENES) -> tuple[dict, np.ndarray]:
    scene = json.loads((root / f"{sid}.json").read_text())
    with wave.open(str(root / f"{sid}.wav")) as w:
        audio = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    return scene, audio


def wav_bytes(pcm: np.ndarray) -> bytes:
    from jatayu.session.engine import _wav16

    return _wav16(pcm)


def scene_ids(root: Path = SCENES) -> list[str]:
    return [x["id"] for x in json.loads((root / "index.json").read_text())]


class CachedASR:
    """The recogniser with a disk cache keyed by the segment's samples and beam. A cache hit returns exactly what the
    model returned the first time, so a run after a rules change measures the rules and not the recogniser's run-to-run
    noise. The audio, segmentation, model and settings are untouched. The cache lives next to the scenes (git-ignored)."""

    def __init__(self, inner, path: Path):
        import hashlib

        self._inner, self.path, self._hash = inner, Path(path), hashlib.sha1
        self.device = inner.device
        self.hits = self.misses = 0
        self.cache: dict[str, dict] = {}
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                k, v = json.loads(line)
                self.cache[k] = v

    def transcribe(self, samples, **kw):
        from jatayu.asr import AsrResult

        key = f"{self._hash(np.ascontiguousarray(samples, dtype=np.float32).tobytes()).hexdigest()}|{kw.get('beam_size')}"
        if key in self.cache:
            self.hits += 1
            return AsrResult(**self.cache[key])
        self.misses += 1
        r = self._inner.transcribe(samples, **kw)
        self.cache[key] = r.as_dict()
        with open(self.path, "a") as fh:
            fh.write(json.dumps([key, self.cache[key]]) + "\n")
        return r


def transcriber(cache: Path | None = None):
    from jatayu.asr import Transcriber
    from jatayu.lexicon import Lexicon

    t = Transcriber(lexicon=Lexicon.load())
    t0 = time.perf_counter()
    t.transcribe(np.zeros(RATE, np.float32))  # load the model before anything is timed
    load_s = time.perf_counter() - t0
    return (CachedASR(t, cache) if cache else t), load_s


def app_at(work: Path, asr, background: bool = False):
    from jatayu.api import create_app

    return create_app(db_path=work / "s.sqlite", audio_dir=work / "audio", recordings_dir=work / "rec",
                      transcriber=asr, session_background=background)


def feed(engine, sid: str, audio: np.ndarray, first: int = 0, each=None) -> list[dict]:
    """Chunks from `first` on; returns per-chunk audio and processing seconds."""
    times = []
    for i in range(first, (len(audio) + CHUNK - 1) // CHUNK):
        part = audio[i * CHUNK:(i + 1) * CHUNK]
        data = wav_bytes(part)
        t = time.perf_counter()
        engine.add_chunk(sid, i, data, T0 + timedelta(seconds=i * 30), partial=len(part) < CHUNK)
        times.append({"chunk": i, "audio_s": len(part) / RATE, "process_s": time.perf_counter() - t})
        if each:
            each(i)
    return times


def finish(engine, sid: str, times: list[dict]) -> None:
    t = time.perf_counter()
    engine.end(sid)
    if times:
        times[-1]["process_s"] += time.perf_counter() - t


def realtime(times: list[dict]) -> dict:
    """What a live capture would have seen: chunk i arrives when its audio ends; one worker processes in order."""
    arrive = done = 0.0
    lags = []
    for c in times:
        arrive += c["audio_s"]
        done = max(done, arrive) + c["process_s"]
        lags.append(done - arrive)
    audio, proc = sum(c["audio_s"] for c in times), sum(c["process_s"] for c in times)
    return {"audio_s": round(audio, 1), "process_s": round(proc, 1), "rtf": round(proc / audio, 4),
            "max_lag_s": round(max(lags), 2), "final_lag_s": round(lags[-1], 2),
            "chunk_process_p95_s": round(float(np.percentile([c["process_s"] for c in times], 95)), 2)}


def run_scene(sid: str, asr, root: Path = SCENES) -> dict:
    from jatayu.session.engine import Settings
    from jatayu.session.view import session_view

    scene, audio = read_scene(sid, root)
    work = Path(tempfile.mkdtemp(prefix="r16-"))
    try:
        app = app_at(work, asr)
        engine = app.state.session_engine
        s = engine.start(consent=True, settings=Settings(), started_at=T0)["session_id"]
        times = feed(engine, s, audio)
        finish(engine, s, times)
        view = session_view(engine.audit, s)
        assert engine.audit.verify().ok
        return {"scene": scene, "view": view, "timing": realtime(times)}
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ---- scoring --------------------------------------------------------------------------------------------------------
def predictions(view: dict, t0: datetime = T0) -> list[dict]:
    out = []
    for e in [*[x for p in view["patients"] for x in p["entries"]], *view["unassigned"]]:
        x = e["entry"]
        med = x["kind"] == "medication"
        span = lambda c: (c["start_sample"] / RATE, c["end_sample"] / RATE)  # noqa: E731
        out.append({
            "kind": x["kind"], "name": x["drug" if med else "procedure"]["value"],
            "dose": x["dose_value"]["value"] if med else None, "unit": x["dose_unit"]["value"] if med else None,
            "route": x["route"]["value"] if med else None, "patient": e["patient"], "basis": e["basis"],
            "intent": e["intent"], "time_source": e["time_source"],
            "t": (datetime.fromisoformat(e["time"]) - t0).total_seconds() if e["time"] else None,
            "span": span(e["segment"]), "evidence": [span(c) for c in e["evidence"]], "seg": e["segment"]["index"],
            "transcript": e["segment"]["transcript"], "reviewer_added": bool(e.get("added_by_reviewer")),
            "flagged": bool(e["attention"]),
            "blocked": bool(e["missing_required"]) or e["patient"] is None or e["intent"] == "unclear"
            or any(f["severity"] == "high" for f in e["flags"]),
            "codes": sorted(set(e["attention"])),
        })
    return sorted(out, key=lambda p: p["span"])


def _overlap(span: tuple, u: dict) -> float:
    return min(span[1], u["end_s"] + 0.3) - max(span[0], u["start_s"] - 0.3)


def match(scene: dict, preds: list[dict]) -> tuple[dict, list[int]]:
    """gold id -> index of its prediction; and the unmatched prediction indexes."""
    utts: dict[str, list[dict]] = {}
    for u in scene["utterances"]:
        if u["gold"]:
            utts.setdefault(u["gold"], []).append(u)
    used: set[int] = set()
    found: dict[str, int] = {}
    for g in sorted(scene["gold"], key=lambda g: utts[g["id"]][0]["start_s"]):
        cands = []
        for i, p in enumerate(preds):
            if i in used or p["kind"] != g["kind"] or p["name"] != g["name"]:
                continue
            ov = max(_overlap(p["span"], u) for u in utts[g["id"]])
            if ov > 0.2:
                cands.append((p["dose"] != g.get("dose"), p["span"][0], -ov, i))
        if cands:
            found[g["id"]] = min(cands)[-1]
            used.add(found[g["id"]])
    return found, [i for i in range(len(preds)) if i not in used]


def gold_time(g: dict, utts: list[dict]) -> float:
    if g["spoken_minutes_ago"]:
        return utts[0]["start_s"] - 60 * g["spoken_minutes_ago"]
    given = [u for u in utts if u["given"]]
    return (given or utts)[0]["start_s"]


def _records(scene_id: str, gold: list[dict], preds: list[dict], found: dict, unmatched: list[int], dup_of: dict,
             utts: dict, utterances: list[dict]) -> list[dict]:
    """Round 18. Every entry that may hold a wrong patient, drug, dose, unit or route, with whether it carried a flag.
    Matched entries, extra copies of a real event under a wrong patient, and entries whose drug differs from the one said."""
    from eval.silent import record

    out = []
    golds = {g["id"]: g for g in gold}
    for gid, i in found.items():
        g, p = golds[gid], preds[i]
        wrong = []
        if p["patient"] is not None and p["patient"] != g["patient"]:
            wrong.append("patient")
        missing = []
        if g["kind"] == "medication":
            for f in FIELDS:
                if p[f] is None and g[f] is not None:
                    missing.append(f)
                elif p[f] != g[f]:
                    wrong.append(f)
        out.append(record(scene_id, f"{gid} {g['name']}", p, wrong, missing, "matched",
                          f"{g['name']} {g.get('dose')} {g.get('unit') or ''} {g.get('route') or ''} patient {g['patient']}".strip()))
    for gid, extra in dup_of.items():
        for i in extra:
            p = preds[i]
            if p["patient"] and p["patient"] != golds[gid]["patient"]:
                out.append(record(scene_id, f"{gid} {p['name']}", p, ["patient"], [], "extra_copy", f"patient {golds[gid]['patient']}"))
    claimed = {g["id"] for g in gold if g["id"] in found}
    for i in unmatched:
        p = preds[i]
        if p["kind"] != "medication" or any(i in v for v in dup_of.values()):
            continue
        said = [g for g in gold if g["kind"] == "medication" and g["name"] != p["name"] and g["id"] not in claimed
                and max(_overlap(p["span"], u) for u in utts[g["id"]]) > 0.2]
        if said:
            out.append(record(scene_id, f"{said[0]['id']} said {said[0]['name']}, read {p['name']}", p, ["drug"], [], "wrong_drug", f"{said[0]['name']} {said[0].get('dose')} {said[0].get('unit') or ''}"))
    return out


def score(scene: dict, view: dict) -> dict:
    preds = predictions(view)
    found, unmatched = match(scene, preds)
    utts: dict[str, list[dict]] = {}
    for u in scene["utterances"]:
        if u["gold"]:
            utts.setdefault(u["gold"], []).append(u)
    c: Counter = Counter()
    time_err: list[tuple[str, float]] = []
    silent: list[dict] = []
    c["gold"], c["pred"], c["matched"] = len(scene["gold"]), len(preds), len(found)

    # false and extra entries, by what was being said in their segment
    dup_of: dict[str, list[int]] = {}
    for i in unmatched:
        p = preds[i]
        same = [g for g in scene["gold"] if g["name"] == p["name"] and max(_overlap(p["span"], u) for u in utts[g["id"]]) > 0.2]
        kinds = {u["kind"] for u in scene["utterances"] if _overlap(p["span"], u) > 0.2}
        if same:
            cat = "unmerged_repeat"
            dup_of.setdefault(same[0]["id"], []).append(i)
        elif "distractor" in kinds and "clinical" not in kinds:
            cat = "distractor"
        elif "clinical" in kinds:
            cat = "misread_clinical"
        else:
            cat = "chatter"
        c[f"false_{cat}"] += 1
        c[f"false_{cat}_{'blocked' if p['blocked'] else 'confirmable'}"] += 1
        c[f"false_{'assigned' if p['patient'] else 'unassigned'}"] += 1
    c["chatter_s"] = sum(u["end_s"] - u["start_s"] for u in scene["utterances"] if u["kind"] in ("chatter", "distractor"))

    for g in scene["gold"]:
        c[f"gold_cue_{g['patient_cue']}"] += 1
        said = utts[g["id"]]
        repeated = len(said) > 1
        c["repeated_gold"] += repeated
        if g["id"] not in found:
            c[f"missed_cue_{g['patient_cue']}"] += 1
            absorbed = any(p["name"] == g["name"] and any(_overlap(ev, u) > 0.2 for ev in p["evidence"] for u in said)
                           for p in preds)
            c["false_merge"] += absorbed
            continue
        p = preds[found[g["id"]]]
        c[f"matched_cue_{g['patient_cue']}"] += 1
        if g["kind"] == "medication":
            c["meds_matched"] += 1
            for f in FIELDS:
                c[f"{f}_correct"] += p[f] == g[f]
        # attribution
        who = "unassigned" if p["patient"] is None else "correct" if p["patient"] == g["patient"] else "wrong"
        c[f"attr_{p['basis']}_{who}"] += 1
        c[f"attr_cue_{g['patient_cue']}_{who}"] += 1
        c[f"attr_{who}"] += 1
        if who == "wrong":
            c[f"wrong_patient_{'flagged' if p['flagged'] else 'unflagged'}"] += 1
            if not p["flagged"]:
                silent.append({"gold": g["id"], "name": g["name"], "cue": g["patient_cue"], "basis": p["basis"],
                               "gold_patient": g["patient"], "predicted_patient": p["patient"], "seg": p["seg"],
                               "transcripts": p["transcript"], "kind": "matched"})
        # intent
        verdict = "correct" if p["intent"] == g["intent"] else "unclear" if p["intent"] == "unclear" else "wrong"
        # flag precision: a flagged entry is "really wrong" if any of patient, dose, unit, route or intent is a wrong value
        errors = [who == "wrong", verdict == "wrong"] + [g["kind"] == "medication" and p[f] != g[f] for f in FIELDS]
        bad = any(errors)
        c["matched_flagged" if p["flagged"] else "matched_unflagged"] += 1
        c["matched_flagged_with_error" if p["flagged"] else "matched_unflagged_with_error"] += bad
        if "patient_assumed" in p["codes"]:
            c["assumed_flagged"] += 1
            c["assumed_flagged_wrong"] += who == "wrong"
            c["assumed_flagged_unassigned"] += who == "unassigned"
        c[f"intent_{verdict}"] += 1
        c[f"intent_gold_{g['intent']}_pred_{p['intent']}"] += 1
        # time
        if p["t"] is not None:
            time_err.append(("spoken" if g["spoken_minutes_ago"] else "recording_clock", abs(p["t"] - gold_time(g, said))))
        # closed-loop repeats
        if repeated:
            c["repeated_matched"] += 1
            c["repeat_merged_correctly"] += not dup_of.get(g["id"])
    # an extra record of a real event under a wrong patient is a wrong-patient record too
    golds = {g["id"]: g for g in scene["gold"]}
    for gid, extra in dup_of.items():
        for i in extra:
            p = preds[i]
            if gid in found:  # why the repeat stayed a second entry
                first = preds[found[gid]]
                diffs = [f for f in ("patient", *FIELDS) if p[f] != first[f]]
                c["unmerged_why_" + ("_".join(diffs) or "same_key_outside_window_or_patient_between")] += 1
            if p["patient"] and p["patient"] != golds[gid]["patient"]:
                c[f"wrong_patient_extra_{'flagged' if p['flagged'] else 'unflagged'}"] += 1
                if not p["flagged"]:
                    silent.append({"gold": gid, "name": p["name"], "cue": golds[gid]["patient_cue"], "basis": p["basis"],
                                   "gold_patient": golds[gid]["patient"], "predicted_patient": p["patient"],
                                   "seg": p["seg"], "transcripts": p["transcript"], "kind": "extra_copy"})

    # merge precision: of the utterances merged into an entry, how many really were that entry's own
    owner = {i: gid for gid, i in found.items()}
    for i, p in enumerate(preds):
        for ev in p["evidence"]:
            c["evidence_total"] += 1
            gid = owner.get(i) or next((g["id"] for g in scene["gold"] if g["name"] == p["name"]
                                        and any(_overlap(p["span"], u) > 0.2 for u in utts[g["id"]])), None)
            c["evidence_correct"] += bool(gid) and any(_overlap(ev, u) > 0.2 for u in utts[gid])

    # per-field precision and recall over every gold and every predicted entry (an extra entry's fields are all wrong)
    for g in scene["gold"]:
        c["f_name_gold"] += 1
        c["f_patient_gold"] += 1
        c["f_intent_gold"] += g["intent"] != "unclear"
        for f in FIELDS:
            c[f"f_{f}_gold"] += g["kind"] == "medication"
    for p in preds:
        c["f_name_pred"] += 1
        c["f_patient_pred"] += p["patient"] is not None
        c["f_intent_pred"] += p["intent"] != "unclear"
        for f in FIELDS:
            c[f"f_{f}_pred"] += p["kind"] == "medication" and p[f] is not None
    for gid, i in found.items():
        g, p = golds[gid], preds[i]
        c["f_name_ok"] += 1
        c["f_patient_ok"] += p["patient"] == g["patient"]
        c["f_intent_ok"] += p["intent"] == g["intent"]
        for f in FIELDS:
            c[f"f_{f}_ok"] += g["kind"] == "medication" and p[f] == g[f]

    # entries that were demoted to the mentions list
    for m in view.get("drug_mentions", []):
        kinds = {u["kind"] for u in scene["utterances"] if min(m["end_sample"] / RATE, u["end_s"] + 0.3)
                 - max(m["start_sample"] / RATE, u["start_s"] - 0.3) > 0.2}
        c["mentions_total"] += 1
        c["mentions_on_" + ("clinical" if "clinical" in kinds else "distractor" if "distractor" in kinds else "chatter")] += 1

    # round 18: one record per entry that can carry one of the five dangerous errors (patient, drug, dose, unit, route)
    records = _records(scene["id"], scene["gold"], preds, found, unmatched, dup_of, utts, scene["utterances"])
    c["pred_flagged"] = sum(p["flagged"] for p in preds)

    # the 20 s / 60 s precedence cases
    prec = Counter()
    us = scene["utterances"]
    for g in scene["gold"]:
        if g["patient_cue"] != "precedence_first":
            continue
        first = next(i for i, u in enumerate(us) if u["gold"] == g["id"])
        second = us[first + 2]
        kind = "second_dose" if second["gold"] != g["id"] else "repeat"
        own = [p for p in preds if p["name"] == g["name"] and _overlap(p["span"], second) > 0.2]
        merged = any(p["name"] == g["name"] and any(_overlap(ev, second) > 0.2 for ev in p["evidence"]) for p in preds)
        separate = [p for p in own if _overlap(p["span"], us[first]) <= 0.2]
        if separate:
            out = "kept_flagged" if "possible_duplicate" in separate[0]["codes"] else "kept_unflagged"
        else:
            out = "merged" if merged or own else "not_read"
        prec[f"{kind}_{out}"] += 1
    return {"counts": c, "time_err": time_err, "precedence": prec, "silent": silent, "records": records}


def _rate(n, d):
    return None if not d else round(n / d, 4)


def aggregate(scored: list[dict]) -> dict:
    c: Counter = Counter()
    prec: Counter = Counter()
    errs = []
    for s in scored:
        c.update(s["counts"])
        prec.update(s["precedence"])
        errs += s["time_err"]
    silent_n = c["wrong_patient_unflagged"] + c["wrong_patient_extra_unflagged"]
    fields = {f: {"gold": c[f"f_{f}_gold"], "pred": c[f"f_{f}_pred"], "correct": c[f"f_{f}_ok"],
                  "precision": _rate(c[f"f_{f}_ok"], c[f"f_{f}_pred"]), "recall": _rate(c[f"f_{f}_ok"], c[f"f_{f}_gold"])}
              for f in ("name", "patient", "intent", "dose", "unit", "route")}
    false_chatter = c["false_chatter"] + c["false_distractor"]
    pct = lambda xs: {"n": len(xs), "median_s": round(float(np.median(xs)), 2),  # noqa: E731
                      "p95_s": round(float(np.percentile(xs, 95)), 2)} if xs else {"n": 0}
    return {
        "recall": _rate(c["matched"], c["gold"]), "precision": _rate(c["matched"], c["pred"]),
        "dose_accuracy": _rate(c["dose_correct"], c["meds_matched"]),
        "unit_accuracy": _rate(c["unit_correct"], c["meds_matched"]),
        "route_accuracy": _rate(c["route_correct"], c["meds_matched"]),
        "wrong_patient": c["attr_wrong"] + c["wrong_patient_extra_flagged"] + c["wrong_patient_extra_unflagged"],
        "wrong_patient_unflagged": c["wrong_patient_unflagged"] + c["wrong_patient_extra_unflagged"],
        "false_entries_per_chatter_minute": _rate(false_chatter, c["chatter_s"] / 60),
        "chatter_minutes": round(c["chatter_s"] / 60, 1),
        "silent_wrong_patient": silent_n,
        "flag_precision_patient_assumed": _rate(c["assumed_flagged_wrong"], c["assumed_flagged"]),
        "flag_precision_any": _rate(c["matched_flagged_with_error"], c["matched_flagged"]),
        "unflagged_error_rate": _rate(c["matched_unflagged_with_error"], c["matched_unflagged"]),
        "merge_precision": _rate(c["evidence_correct"], c["evidence_total"]),
        "fields": fields,
        "merge_accuracy": _rate(c["repeat_merged_correctly"], c["repeated_matched"]),  # of repeats that were read
        "false_merges": c["false_merge"],
        "intent_accuracy": _rate(c["intent_correct"], c["matched"]),
        "time_error_all": pct([e for _, e in errs]),
        "time_error_recording_clock": pct([e for k, e in errs if k == "recording_clock"]),
        "time_error_spoken": pct([e for k, e in errs if k == "spoken"]),
        "precedence": dict(sorted(prec.items())),
        "counts": {k: (round(v, 1) if isinstance(v, float) else v) for k, v in sorted(c.items())},
    }


def run(root: Path, out: Path, label: str = "DEV (synthetic scenes)", cache: bool = False) -> None:
    out.mkdir(parents=True, exist_ok=True)
    start = log_run(config.ROOT / "results", runner="eval.scenes", split=label.lower(), part="run")
    asr, load_s = transcriber(root / "asr_cache.jsonl" if cache else None)
    scored, rows, groups = [], [], {}
    times = []
    silent_all = []
    for sid in scene_ids(root):
        r = run_scene(sid, asr, root)
        s = score(r["scene"], r["view"])
        scored.append(s)
        silent_all += [{"scene": sid, **x} for x in s["silent"]]
        sc = r["scene"]
        for key in (f"snr_{sc['snr_db']}", f"noise_{sc['noise']}", f"patients_{sc['patients']}", f"speakers_{sc['speakers']}"):
            groups.setdefault(key, []).append(s)
        c = s["counts"]
        rows.append({"scene": sid, "duration_s": sc["duration_s"], "patients": sc["patients"], "speakers": sc["speakers"],
                     "noise": sc["noise"], "snr_db": sc["snr_db"], "gold": c["gold"], "pred": c["pred"],
                     "matched": c["matched"], "wrong_patient": c["attr_wrong"],
                     "silent_wrong_patient": c["wrong_patient_unflagged"] + c["wrong_patient_extra_unflagged"],
                     "mentions": c["mentions_total"], "route_correct": c["route_correct"], "meds_matched": c["meds_matched"],
                     "repeated_matched": c["repeated_matched"], "repeat_merged": c["repeat_merged_correctly"],
                     "rtf": "" if cache else r["timing"]["rtf"], "max_lag_s": "" if cache else r["timing"]["max_lag_s"]})
        times.append(r["timing"])
        print(f"{sid}: gold {c['gold']} matched {c['matched']} pred {c['pred']} rtf {r['timing']['rtf']}", flush=True)
    total = aggregate(scored)
    from eval.silent import summarise

    records = [r for s in scored for r in s["records"]]
    total["silent_dangerous"] = summarise(records, total["counts"]["pred"], total["counts"]["pred_flagged"])
    by = {k: {x: aggregate(v)[x] for x in ("recall", "precision", "wrong_patient", "false_entries_per_chatter_minute")}
          | {"scenes": len(v), "gold": sum(s["counts"]["gold"] for s in v)} for k, v in sorted(groups.items())}
    m = {"label": label, "commit": start["commit"], "scenes": len(scored),
         "audio_minutes": round(sum(t["audio_s"] for t in times) / 60, 1), "model_load_s": round(load_s, 2),
         "device": asr.device, "asr_cache": ({"hits": asr.hits, "misses": asr.misses} if cache else None),
         "rtf": None if cache else round(sum(t["process_s"] for t in times) / sum(t["audio_s"] for t in times), 4),
         "max_lag_s": None if cache else max(t["max_lag_s"] for t in times), "total": total, "by_group": by}
    (out / "metrics.json").write_text(json.dumps(m, indent=1))
    (out / "silent_wrong_patient.json").write_text(json.dumps(silent_all, indent=1))
    with open(out / "per_scene.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(json.dumps({k: total[k] for k in ("recall", "precision", "wrong_patient", "wrong_patient_unflagged",
                                            "false_entries_per_chatter_minute", "merge_accuracy", "intent_accuracy")}))


# ---- 60 minutes -----------------------------------------------------------------------------------------------------
def _rss_mb() -> float:
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmRSS"):
            return int(line.split()[1]) / 1024
    return 0.0


def _gpu_mb() -> int | None:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=20).stdout.split()
        return int(out[0])
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None


def long_session(root: Path, out: Path, minutes: int = 60) -> None:
    from jatayu.session.engine import Settings
    from jatayu.session.view import session_view

    out.mkdir(parents=True, exist_ok=True)
    gpu_before = _gpu_mb()
    start = log_run(config.ROOT / "results", runner="eval.scenes", split="dev (synthetic scenes)", part="long")
    asr, _ = transcriber()
    parts, used, total = [], [], 0
    for sid in scene_ids(root):
        if total >= minutes * 60 * RATE:
            break
        a = read_scene(sid, root)[1]
        parts.append(a)
        used.append(sid)
        total += len(a)
    audio = np.concatenate(parts)[:minutes * 60 * RATE]
    work = Path(tempfile.mkdtemp(prefix="r16-long-"))
    mem = []
    try:
        engine = app_at(work, asr).state.session_engine
        s = engine.start(consent=True, settings=Settings(), started_at=T0)["session_id"]
        mem.append({"chunk": -1, "rss_mb": round(_rss_mb()), "gpu_mb": _gpu_mb()})

        def sample(i):
            if i % 10 == 9:
                mem.append({"chunk": i, "rss_mb": round(_rss_mb()), "gpu_mb": _gpu_mb()})

        times = feed(engine, s, audio, each=sample)
        finish(engine, s, times)
        t = time.perf_counter()
        view = session_view(engine.audit, s)
        view_s = time.perf_counter() - t
        t = time.perf_counter()
        ok = engine.audit.verify()
        verify_s = time.perf_counter() - t
        st = engine.status(s)
        disk = sum(p.stat().st_size for p in (work / "audio").rglob("*.wav"))
        modes = [e for e in view["events"] if e.get("type") == "asr_mode"]
        half = len(times) // 2
        m = {"label": "DEV (synthetic scenes)", "commit": start["commit"], "device": asr.device,
             "scenes_concatenated": used, "minutes": round(len(audio) / RATE / 60, 1), **realtime(times),
             "rtf_first_half": realtime(times[:half])["rtf"], "rtf_second_half": realtime(times[half:])["rtf"],
             "beam_switches": len(modes), "segments": st["segments"],
             "entries": sum(len(p["entries"]) for p in view["patients"]) + len(view["unassigned"]),
             "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024),
             "rss_mb_start": mem[0]["rss_mb"], "rss_mb_end": mem[-1]["rss_mb"],
             "gpu_mb_before_load": gpu_before, "gpu_mb_max": max((x["gpu_mb"] or 0) for x in mem) or None,
             "memory_samples": mem, "review_view_s": round(view_s, 2), "chain_verify_s": round(verify_s, 2),
             "chain_rows": ok.checked, "chain_ok": ok.ok, "audio_disk_mb": round(disk / 1e6, 1)}
        (out / "long.json").write_text(json.dumps(m, indent=1))
        print(json.dumps({k: m[k] for k in ("rtf", "max_lag_s", "peak_rss_mb", "rss_mb_start", "rss_mb_end",
                                            "gpu_mb_max", "review_view_s", "segments", "entries", "chain_ok")}))
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ---- recovery -------------------------------------------------------------------------------------------------------
def _signature(view: dict) -> dict:
    entries = [*[x for p in view["patients"] for x in p["entries"]], *view["unassigned"]]
    return {"chunk_sha": [c["sha256"] for c in view["chunks"]],
            "bounds": [(s["start_sample"], s["end_sample"]) for s in view["segments"]],
            "transcripts": [s["transcript"] for s in view["segments"]],
            "entries": sorted((e["patient"] or "-", e["entry"]["kind"],
                               (e["entry"].get("drug") or e["entry"].get("procedure"))["value"] or "-", e["intent"])
                              for e in entries),
            "segment_indexes": [s["index"] for s in view["segments"]]}


def crash_child(work: Path, sid: str, scene: str, mode: str, at: int, root: Path) -> None:
    """Feed a session and SIGKILL this process: after `at` written segments, or between writing chunk `at` to disk
    and logging it."""
    asr, _ = transcriber()
    engine = app_at(work, asr).state.session_engine
    kill = lambda: os.kill(os.getpid(), signal.SIGKILL)  # noqa: E731
    if mode == "segment":
        seen = []
        engine.on_segment = lambda s, p: (seen.append(1), len(seen) == at and kill())
    else:
        append = engine.audit.append

        def patched(event_type, incident_id, payload, **kw):
            if payload.get("type") == "chunk" and payload["index"] == at:
                kill()
            return append(event_type, incident_id, payload, **kw)

        engine.audit.append = patched
    audio = read_scene(scene, root)[1]
    finish(engine, sid, feed(engine, sid, audio))
    raise SystemExit("the kill point was never reached")


def recovery(root: Path, out: Path, scene: str = "dev-sc04") -> None:
    from jatayu.session.engine import Settings
    from jatayu.session.view import session_view

    out.mkdir(parents=True, exist_ok=True)
    start = log_run(config.ROOT / "results", runner="eval.scenes", split="dev (synthetic scenes)", part="recovery")
    asr, _ = transcriber()
    ref = _signature(run_scene(scene, asr, root)["view"])
    # the recogniser is not deterministic on garbled audio (v1 settings): how much two uninterrupted runs differ
    again = _signature(run_scene(scene, asr, root)["view"])
    control = {"bounds_identical": again["bounds"] == ref["bounds"],
               "transcripts_differing": sum(a != b for a, b in zip(again["transcripts"], ref["transcripts"])),
               "entries_identical": again["entries"] == ref["entries"]}
    print("uninterrupted run vs uninterrupted run:", control, flush=True)
    audio = read_scene(scene, root)[1]
    results = []
    for mode, at in (("segment", 2), ("segment", 9), ("segment", 17), ("chunk_unlogged", 3)):
        work = Path(tempfile.mkdtemp(prefix="r16-crash-"))
        try:
            engine = app_at(work, asr).state.session_engine
            s = engine.start(consent=True, settings=Settings(), started_at=T0)["session_id"]
            child = subprocess.run([sys.executable, "-m", "eval.scenes", "crash-child", "--work", str(work), "--sid", s,
                                    "--scene", scene, "--mode", mode, "--at", str(at), "--root", str(root)],
                                   cwd=config.ROOT, capture_output=True, text=True, timeout=900)
            engine = app_at(work, asr).state.session_engine  # the restarted server
            engine.resume()
            st = engine.status(s)
            times = feed(engine, s, audio, first=st["next_index"])
            finish(engine, s, times)
            sig = _signature(session_view(engine.audit, s))
            results.append({"kill": mode, "at": at, "child_returncode": child.returncode,
                            "chunks_stored_before_restart": st["next_index"],
                            "all_audio_identical": sig["chunk_sha"] == ref["chunk_sha"],
                            "segment_bounds_identical": sig["bounds"] == ref["bounds"],
                            "transcripts_differing": sum(a != b for a, b in zip(sig["transcripts"], ref["transcripts"])),
                            "entries_identical": sig["entries"] == ref["entries"],
                            "segments": f"{len(sig['transcripts'])}/{len(ref['transcripts'])}",
                            "entries": f"{len(sig['entries'])}/{len(ref['entries'])}",
                            "duplicate_segment_index": len(set(sig["segment_indexes"])) != len(sig["segment_indexes"]),
                            "chain_ok": engine.audit.verify().ok})
            print(results[-1], flush=True)
        finally:
            shutil.rmtree(work, ignore_errors=True)
    (out / "recovery.json").write_text(json.dumps({"label": "DEV (synthetic scenes)", "commit": start["commit"],
                                                   "scene": scene, "signal": "SIGKILL", "uninterrupted_vs_uninterrupted": control,
                                                   "runs": results}, indent=1))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("part", choices=["run", "long", "recovery", "report", "crash-child"])
    ap.add_argument("--label", default="DEV (synthetic scenes)")
    ap.add_argument("--cache", action="store_true", help="cache the recogniser's output next to the scenes (asr_cache.jsonl)")
    ap.add_argument("--root", type=Path, default=SCENES)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--minutes", type=int, default=60)
    ap.add_argument("--work", type=Path)
    ap.add_argument("--sid")
    ap.add_argument("--scene", default="dev-sc04")
    ap.add_argument("--mode")
    ap.add_argument("--at", type=int)
    a = ap.parse_args(argv)
    if a.part == "run":
        run(a.root, a.out, a.label, a.cache)
    elif a.part == "long":
        long_session(a.root, a.out, a.minutes)
    elif a.part == "recovery":
        recovery(a.root, a.out, a.scene)
    elif a.part == "crash-child":
        crash_child(a.work, a.sid, a.scene, a.mode, a.at, a.root)
    else:
        from eval.scenes_report import write_report

        write_report(a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
