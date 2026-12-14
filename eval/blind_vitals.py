"""Evaluator blind scenes: vitals and injuries v1 (round 27). Audio from the lines as written, ONE run of the committed build
(speech), ONE typed run (the written text of each line, no recogniser), scored by the rules in the YAML header. TEST DATA ONLY.
DEV SET since the first-run report (83aeed3): results/r27-blindvitals-report/STATUS.md.

    python -m eval.blind_vitals build                          # data/scenes/blindvitals (git-ignored; never rebuilt)
    python -m eval.blind_vitals run   --mode speech --out results/r27-blindvitals-speech
    python -m eval.blind_vitals run   --mode typed  --out results/r27-blindvitals-typed
    python -m eval.blind_vitals score --out <dir>              # re-score the saved raw views (report.md, per_scene.csv, ...)

New file: no existing scorer or eval file is changed. Drug and procedure entries are judged by eval.blind2_scenes.score_scene,
unchanged, on a copy of each scene that holds only its drug and procedure truths (it reads every truth as one of those).

Voices (protocol step 2: "voices and seeds not used in earlier sets where the TTS offers them"):
- US and GB: LibriTTS-R and VCTK speakers that no earlier scene set used, drawn with this set's seed.
- Indian-accented: the models here hold 12 Indian-accented voices and every one was used before (5 CMU ARCTIC in blind v2 and
  round 26, 4 L2-ARCTIC Hindi-L1 and 3 VCTK in dev-A, dev-B and blind v1). The TTS offers no unused one, so this set reuses the
  7 that neither blind v2 nor round 26 used (L2-ARCTIC ASI, RRBI, SVBI, TNI; VCTK p248, p251, p376), with a new seed.
- Seed 2700 for the noise and for who speaks which role.

Typed run: the same session engine, line times and patient rules, with the recogniser replaced. The audio is one speech burst
(the test fixture) per line, where that line is in the built scene; the stand-in recogniser returns the written text of the
n-th new segment. The run stops if the segments do not come out one per line, in order.

Choices that the header leaves open, fixed in this file before the run:
- vital types map HR hr, BP bp, RR rr, SpO2 spo2, GCS gcs, temp, glucose, pain. A unit is compared only where the truth gives
  one: temp "C" is °C; glucose "mg/dL" or "mmol/L" as said; glucose "not stated" is right only with no unit (a guessed unit is
  wrong, as the header says).
- the vital that counts for a truth line is one of its type on a segment that overlaps the line, the one with the right value
  first. Every other vital on that line is an extra; on V8 line 2 a stored 89 is "the corrected value stored".
- a SILENT WRONG VITAL is found, wrong value (or unit), and no warning of its own (vital_implausible, unit_not_stated, ...).
- patient, as in blind v2: right; wrong with a patient warning (patient_assumed, patient_unclear, patient_unassigned) is
  "wrong, flagged"; wrong without one is silent. Unassigned is counted apart (not wrong) when a patient was named.
  via described_switch (P_cook, P_boy): the system has only numbers, so Unassigned is right and a number is wrong.
  via carry_over_stale (V2 line 5): Unassigned, the right patient or a patient warning is acceptable.
- an injury is FOUND by an injury finding on the line whose words hold every part of the body site ("hand and forearm":
  hand and forearm); CORRECT if the side ("left", "right", "back") is in its words as well. A complaint or mechanism read from
  the line instead is shown, not counted. Complaint truths (V1, V4) are reported as found or not; the header does not score them.
- no_entry lines: every vital and injury read from the line and matched to no truth is a false entry of that tag. Drug entries
  of those lines come from the blind v2 scorer's false entries of that tag. V4 line 4: an oxygen entry is acceptable only if
  its intent is unclear. V8 line 6: the resps value is truth, so only a vital that matches no truth there is false.
- warnings per 10 entries: drug and procedure entries with a warning; vitals with a warning of their own or a patient warning;
  and both together."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import shutil
import subprocess
import tempfile
import time
from collections import Counter
from datetime import timedelta
from pathlib import Path

import numpy as np

from jatayu import config

YAML = config.ROOT / "eval" / "scenes_blind_vitals_v1.yaml"
YAML_SHA256 = "ef8aa4dbee306ca846dc5808f78f96f3fa676a043def0e5f84c067cabaaed173"
ROOT = config.DATA_DIR / "scenes" / "blindvitals"
SEED = 2700
RATE = 16000
TYPE = {"HR": "hr", "BP": "bp", "RR": "rr", "SpO2": "spo2", "GCS": "gcs", "temp": "temp", "glucose": "glucose", "pain": "pain"}
TYPES = ("hr", "bp", "rr", "spo2", "temp", "glucose", "gcs", "pain")
UNIT = {"C": "°C", "F": "°F", "mg/dL": "mg/dL", "mmol/L": "mmol/L", "not stated": None}
PATIENT_CODES = {"patient_assumed", "patient_unclear", "patient_unassigned"}
INDIAN_IDS = ("l2arctic-ASI", "l2arctic-RRBI", "l2arctic-SVBI", "l2arctic-TNI", "vctk-p248", "vctk-p251", "vctk-p376")
USED_LIBRI = {0, 11, 45, 102, 177, 233, 318, 404, 555, 678, 812}
USED_VCTK = {"p225", "p226", "p227", "p228", "p229", "p230", "p231", "p232", "p233", "p236", "p248", "p251", "p376"}


# ---- voices ---------------------------------------------------------------------------------------------------------
def voice_pools(n: int):
    from datagen.voices import TTS, Voice, voice_by_id

    libri = TTS / "en/en_US/libritts_r/medium/en_US-libritts_r-medium.onnx"
    vctk = TTS / "en/en_GB/vctk/medium/en_GB-vctk-medium.onnx"
    rng = random.Random(SEED)
    n_libri = json.loads(Path(f"{libri}.json").read_text())["num_speakers"]
    us_ids = rng.sample(sorted(set(range(n_libri)) - USED_LIBRI), n)
    vmap = json.loads(Path(f"{vctk}.json").read_text())["speaker_id_map"]
    gb_names = rng.sample(sorted(set(vmap) - USED_VCTK), n)
    indian = [voice_by_id(v) for v in INDIAN_IDS]
    us = [Voice(f"libritts_r-{i}", libri, i, "us") for i in us_ids]
    gb = [Voice(f"vctk-{nm}", vctk, vmap[nm], "gb") for nm in gb_names]
    return indian, us, gb


# ---- build ----------------------------------------------------------------------------------------------------------
def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(yaml_path: Path = YAML, root: Path = ROOT) -> list[dict]:
    """As eval.blind2_scenes.build (same mixer and lead-in), with this set's voices and seed. Refuses to overwrite: Piper is not
    deterministic, so the audio is made once."""
    from datagen.scenes import _noise_track, _speech, write_wav
    from eval.blind_scenes import LEAD_IN_S, load_yaml, parse_noise

    if sha256(yaml_path) != YAML_SHA256:
        raise SystemExit(f"{yaml_path} is not the evaluator's file (SHA-256 differs)")
    if (root / "index.json").exists():
        raise SystemExit(f"{root} is built already; its audio is never rebuilt")
    root.mkdir(parents=True, exist_ok=True)
    scenes = load_yaml(yaml_path)
    indian, us, gb = voice_pools(len(scenes))
    index = []
    for k, sc in enumerate(scenes):
        rng = random.Random(SEED + k)
        kinds, snr = parse_noise(sc["noise"])
        roles = sorted({ln[2] for ln in sc["lines"]}, key=("lead", "assist", "driver").index)
        pool = [indian[k % len(indian)], us[k], gb[k]]
        random.Random(SEED + 100 + k).shuffle(pool)
        voice_of, extra = {r: pool[i] for i, r in enumerate(roles)}, (pool[2] if len(roles) < 3 else None)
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
                 "start_clock": sc["start_clock"], "lead_in_s": LEAD_IN_S, "yaml_sha256": YAML_SHA256, "duration_s": round(length / RATE, 1),
                 "voices": sorted({ln["voice"] for ln in lines}), "accents": sorted({ln["accent"] for ln in lines}),
                 "lines": lines, "truth": sc["truth"], "no_entry": sc.get("no_entry", []), "overlapping_lines": overlaps,
                 "date": "2026-12-14", "set": "blind-vitals-v1"}
        assert len(scene["voices"]) >= 3 and "in" in scene["accents"]
        (root / f"{sc['id']}.json").write_text(json.dumps(scene, indent=1), encoding="utf-8")
        index.append({k2: scene[k2] for k2 in ("id", "duration_s", "voices", "accents", "overlapping_lines")} | {"noise": sc["noise"], "snr_db": snr})
        print(f"{sc['id']}: {scene['duration_s']:.0f} s, {scene['voices']}, {sc['noise']}, overlaps {overlaps}", flush=True)
    (root / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    (root / "audio.json").write_text(json.dumps({x["id"]: sha256(root / f"{x['id']}.wav") for x in index}, indent=1), encoding="utf-8")
    return index


# ---- run ------------------------------------------------------------------------------------------------------------
def committed_build() -> str:
    """The run is of the committed build: jatayu/ and web/ must have no change against HEAD."""
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "jatayu", "web"], capture_output=True, text=True,
                           cwd=config.ROOT, check=True).stdout.strip()
    if dirty:
        raise SystemExit(f"jatayu/ or web/ have changes that are not committed; the first run needs the committed build:\n{dirty}")
    return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=config.ROOT, check=True).stdout.strip()


class ScriptASR:
    """Typed run: the n-th new segment (by its samples) gets the written text of line n."""
    device = "typed"

    def __init__(self, texts: list[str]):
        self.texts, self.seen, self.calls = texts, {}, 0
        self.hits = self.misses = 0

    def transcribe(self, samples, **kw):
        from jatayu.asr import AsrResult

        self.calls += 1
        key = hashlib.sha1(np.ascontiguousarray(samples, dtype=np.float32).tobytes()).hexdigest()
        if key not in self.seen:
            i = len(self.seen)
            self.seen[key] = self.texts[i] if i < len(self.texts) else ""
        return AsrResult(text=self.seen[key], language="en", duration_s=len(samples) / RATE, latency_s=0.0, device="typed")


def typed_audio(scene: dict) -> np.ndarray:
    """int16: silence, and at each line's place in the built scene a burst of the test fixture's speech (tiled to the line's length)."""
    from jatayu.audio import decode_to_16k

    with open(config.ROOT / "tests" / "fixtures" / "adrenaline.wav", "rb") as fh:
        sp, _ = decode_to_16k(fh.read())
    sp = sp / np.abs(sp).max() * 0.5
    out = np.zeros(int(scene["duration_s"] * RATE), np.float32)
    for ln in scene["lines"]:
        a, b = int(ln["start_s"] * RATE), int(ln["end_s"] * RATE)
        out[a:b] = np.tile(sp, (b - a) // len(sp) + 1)[: b - a]
    return (np.clip(out, -1, 1) * 32767).astype("<i2")


def run_typed_scene(sid: str, root: Path) -> dict:
    from eval.blind_scenes import scene_start
    from eval.scenes import CHUNK, app_at, finish, realtime, wav_bytes
    from jatayu.session.engine import Settings
    from jatayu.session.view import session_view

    scene = json.loads((root / f"{sid}.json").read_text())
    audio = typed_audio(scene)
    asr = ScriptASR([ln["text"] for ln in scene["lines"]])
    t0 = scene_start(scene)
    work = Path(tempfile.mkdtemp(prefix="r27-typed-"))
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
    finally:
        shutil.rmtree(work, ignore_errors=True)
    segs = view["segments"]
    ok = len(segs) == len(scene["lines"]) and all(
        seg["transcript"] == ln["text"] and seg["start_sample"] < int(ln["end_s"] * RATE) and seg["end_sample"] > int(ln["start_s"] * RATE)
        for seg, ln in zip(segs, scene["lines"]))
    if not ok:
        raise SystemExit(f"{sid}: typed segments do not come out one per line: {[(s['start_sample'], s['transcript'][:30]) for s in segs]}")
    return {"scene": scene, "view": view, "timing": realtime(times)}


def run(root: Path, out: Path, mode: str) -> None:
    from eval import blind_scenes as bs
    from eval.runlog import log_run
    from eval.scenes import transcriber

    commit = committed_build()
    if (out / "raw").exists():
        raise SystemExit(f"{out}/raw exists: the first run is made once")
    for sid, h in json.loads((root / "audio.json").read_text()).items():
        if sha256(root / f"{sid}.wav") != h:
            raise SystemExit(f"{sid}.wav differs from the hash taken when it was built")
    (out / "raw").mkdir(parents=True)
    log_run(config.ROOT / "results", runner="eval.blind_vitals", split=f"blind-vitals-v1-{mode}", part="run", tag=out.name)
    asr = transcriber(root / "asr_cache.jsonl")[0] if mode == "speech" else None
    timings = []
    for x in json.loads((root / "index.json").read_text()):
        r = bs.run_scene(x["id"], asr, root) if mode == "speech" else run_typed_scene(x["id"], root)
        (out / "raw" / f"{x['id']}.view.json").write_text(json.dumps(r["view"], indent=1, default=str), encoding="utf-8")
        timings.append(r["timing"])
        print(f"{x['id']}: rtf {r['timing']['rtf']}", flush=True)
    meta = {"mode": mode, "commit": commit, "yaml_sha256": YAML_SHA256, "device": getattr(asr, "device", "typed"),
            "rtf": round(sum(t["process_s"] for t in timings) / sum(t["audio_s"] for t in timings), 4),
            "asr_cache": {"hits": asr.hits, "misses": asr.misses} if asr is not None else None}
    (out / "run_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


# ---- score ----------------------------------------------------------------------------------------------------------
def all_findings(view: dict) -> list[dict]:
    return [*[f for p in view["patients"] for f in p.get("findings", [])], *view.get("unassigned_findings", [])]


def window(scene: dict, lines: list[int]) -> list[tuple[int, int]]:
    by = {ln["n"]: ln for ln in scene["lines"]}
    return [(int(by[n]["start_s"] * RATE), int(by[n]["end_s"] * RATE)) for n in lines]


def on(f: dict, wins: list[tuple[int, int]]) -> bool:
    return any(f["start_sample"] < b and f["end_sample"] > a for a, b in wins)


def _same(a, b) -> bool:
    return a is not None and b is not None and abs(float(a) - float(b)) <= 0.05


def truth_value(tv: dict) -> tuple[float, float | None]:
    v = str(tv["value"])
    if "/" in v:
        a, b = v.split("/")
        return float(a), float(b)
    return float(v), None


def patient_verdict(tv: dict, f: dict) -> str:
    """right | unassigned | wrong_flagged | silent_wrong"""
    want, got, via = tv["patient"], f["patient"], tv.get("via", "")
    warned = bool(PATIENT_CODES & set(f.get("attention", [])))
    if via == "described_switch" or want.startswith("P_"):
        return "right" if got is None else ("wrong_flagged" if warned else "silent_wrong")
    if got == want:
        return "right"
    if got is None:
        return "right" if via == "carry_over_stale" else "unassigned"
    return "wrong_flagged" if warned else "silent_wrong"


def score_vitals(scene: dict, view: dict) -> tuple[list[dict], set[str]]:
    preds = [f for f in all_findings(view) if f["kind"] == "vital"]
    used: set[str] = set()
    rows = []
    for tv in [t for t in scene["truth"] if t["kind"] == "vital"]:
        typ, (v1, v2), wins = TYPE[tv["type"]], truth_value(tv), window(scene, tv["lines"])
        unit_said = "unit" in tv
        want_unit = UNIT.get(tv.get("unit"), tv.get("unit"))
        value_ok = lambda f: _same(f["value"], v1) and (v2 is None or _same(f["value2"], v2))  # noqa: E731
        cands = sorted([f for f in preds if f["type"] == typ and f["id"] not in used and on(f, wins)],
                       key=lambda f: (not value_ok(f), f["start_sample"]))
        f = cands[0] if cands else None
        if f:
            used.add(f["id"])
        v_ok = bool(f) and value_ok(f)
        u_ok = bool(f) and (not unit_said or f["unit"] == want_unit)
        correct = v_ok and u_ok
        own_warn = [w["code"] for w in f["warnings"]] if f else []
        rows.append({"scene": scene["id"], "lines": tv["lines"], "type": typ, "truth": f"{tv['value']}" + (f" {tv['unit']}" if unit_said else ""),
                     "truth_patient": tv["patient"], "via": tv.get("via"), "found": bool(f), "value_ok": v_ok, "unit_ok": u_ok, "correct": correct,
                     "silent_wrong_vital": bool(f) and not correct and not own_warn,
                     "patient": patient_verdict(tv, f) if f else "-", "got": f["display"] if f else None, "got_unit": f["unit"] if f else None,
                     "got_patient": f["patient"] if f else None, "words": f["words"] if f else None, "warnings": own_warn,
                     "attention": sorted(set(f.get("attention", []))) if f else [],
                     "components": tv.get("components"), "components_read": False, "note": tv.get("note")})
    return rows, used


def score_injuries(scene: dict, view: dict) -> tuple[list[dict], set[str], list[dict]]:
    fs = all_findings(view)
    preds = [f for f in fs if f["kind"] == "injury"]
    used: set[str] = set()
    rows, complaints = [], []
    for ti in [t for t in scene["truth"] if t["kind"] == "injury"]:
        wins = window(scene, ti["lines"])
        parts = [p.strip().lower() for p in ti["site"].split(" and ")]
        cands = [f for f in preds if f["id"] not in used and on(f, wins) and all(p in (f["words"] or "").lower() for p in parts)]
        side = (ti.get("side") or "").lower()
        cands.sort(key=lambda f: side not in (f["words"] or "").lower())
        f = cands[0] if cands else None
        if f:
            used.add(f["id"])
        instead = [g["display"] for g in fs if g["kind"] in ("complaint", "mechanism") and on(g, wins)] if not f else []
        rows.append({"scene": scene["id"], "lines": ti["lines"], "truth": f"{ti.get('finding', '')} {side} {ti['site']}".strip(),
                     "truth_patient": ti["patient"], "found": bool(f), "correct": bool(f) and (not side or side in (f["words"] or "").lower()),
                     "patient": patient_verdict(ti, f) if f else "-", "got": f["display"] if f else None,
                     "got_patient": f["patient"] if f else None, "read_instead": instead})
    for tc in [t for t in scene["truth"] if t["kind"] == "complaint"]:
        wins = window(scene, tc["lines"])
        got = [g["display"] for g in fs if g["kind"] in ("complaint", "mechanism") and on(g, wins)]
        complaints.append({"scene": scene["id"], "lines": tc["lines"], "truth": tc["text"], "found": bool(got), "got": got})
    return rows, used, complaints


def drug_scene(scene: dict) -> dict:
    return {**scene, "truth": [t for t in scene["truth"] if t["kind"] in ("drug", "procedure")]}


def false_entries(scene: dict, view: dict, used_v: set[str], used_i: set[str], drug: dict) -> list[dict]:
    out = []
    fs = all_findings(view)
    for ne in scene["no_entry"]:
        wins = window(scene, [ne["line"]])
        tag = ne["tag"]
        for f in fs:
            if f["kind"] == "vital" and f["id"] not in used_v and on(f, wins):
                out.append({"scene": scene["id"], "line": ne["line"], "tag": tag, "what": "vital", "read": f["display"], "words": f["words"],
                            "warned": bool(f["warnings"])})
            if f["kind"] == "injury" and f["id"] not in used_i and on(f, wins):
                out.append({"scene": scene["id"], "line": ne["line"], "tag": tag, "what": "injury", "read": f["display"], "words": f["words"],
                            "warned": False})
    for e in drug["entries"]:
        if e["status"] != "false" or e["category"] not in {ne["tag"] for ne in scene["no_entry"]}:
            continue
        if e["category"] == "oxygen_flow_in_vitals_line" and e["intent"] == "unclear" and e["read"].split()[0] == "oxygen":
            continue  # the header: an OXYGEN entry there is acceptable when flagged unclear (any other entry is false)
        out.append({"scene": scene["id"], "line": None, "tag": e["category"], "what": "drug", "read": e["read"], "words": e["transcript"],
                    "warned": e["flagged"], "intent": e["intent"]})
    return out


def score(root: Path, out: Path) -> dict:
    from eval import blind2_scenes as b2

    vit, inj, comp, false, drug_rows, extra, corr = [], [], [], [], [], [], []
    for x in json.loads((root / "index.json").read_text()):
        scene = json.loads((root / f"{x['id']}.json").read_text())
        view = json.loads((out / "raw" / f"{x['id']}.view.json").read_text())
        v, used_v = score_vitals(scene, view)
        i, used_i, c = score_injuries(scene, view)
        d = b2.score_scene(drug_scene(scene), view)
        vit, inj, comp = vit + v, inj + i, comp + c
        false += false_entries(scene, view, used_v, used_i, d)
        no_entry_lines = {ne["line"] for ne in scene["no_entry"]}
        for f in all_findings(view):
            if f["kind"] == "vital" and f["id"] not in used_v and not on(f, window(scene, sorted(no_entry_lines))):
                extra.append({"scene": scene["id"], "read": f["display"], "words": f["words"], "patient": f["patient"]})
        for tv in [t for t in scene["truth"] if t["kind"] == "vital" and str(t.get("note", "")).startswith("later value wins")]:
            old = [f for f in all_findings(view) if f["kind"] == "vital" and f["type"] == TYPE[tv["type"]] and on(f, window(scene, tv["lines"]))
                   and not _same(f["value"], truth_value(tv)[0])]
            corr.append({"scene": scene["id"], "lines": tv["lines"], "old_value_stored": [f["display"] for f in old]})
        row = b2.per_scene_row(x["id"], d)
        row["false_by_tag"] = "; ".join(f"{k} {n}" for k, n in sorted(d["counts"].items()) if k.startswith("false_") and n and k != "false_known_gap")
        vit_warned = sum(1 for r in v if r["found"] and (r["warnings"] or r["attention"]))
        drug_rows.append({**row, "vitals_found": sum(r["found"] for r in v), "vitals_warned": vit_warned})
    res = {"vitals_rows": vit, "injury_rows": inj, "complaints": comp, "false_entries": false, "extra_vitals": extra,
           "corrections": corr, "drugs": drug_rows, "totals": totals(vit, inj, false, drug_rows)}
    (out / "scores.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    write_csv(out, res)
    (out / "report.md").write_text(report(res, json.loads((out / "run_meta.json").read_text()), root), encoding="utf-8")
    print((out / "report.md").read_text())
    return res


def by_type(rows: list[dict]) -> dict:
    out = {}
    for k in (*TYPES, "all"):
        rs = [r for r in rows if k == "all" or r["type"] == k]
        if not rs:
            continue
        out[k] = {"truth": len(rs), "found": sum(r["found"] for r in rs), "correct": sum(r["correct"] for r in rs),
                  "silent_wrong_vital": sum(r["silent_wrong_vital"] for r in rs),
                  "patient_right": sum(r["patient"] == "right" for r in rs), "unassigned": sum(r["patient"] == "unassigned" for r in rs),
                  "wrong_flagged": sum(r["patient"] == "wrong_flagged" for r in rs), "silent_wrong_patient": sum(r["patient"] == "silent_wrong" for r in rs)}
    return out


def totals(vit, inj, false, drug_rows) -> dict:
    n = lambda k: sum(r[k] for r in drug_rows)  # noqa: E731
    pred, warned, vf, vw = n("predicted"), n("entries_warned"), n("vitals_found"), n("vitals_warned")
    return {"vitals": by_type(vit), "injuries": {"truth": len(inj), "found": sum(r["found"] for r in inj), "correct": sum(r["correct"] for r in inj)},
            "false_by_tag": dict(Counter(f"{f['tag']} ({f['what']})" for f in false)),
            "drugs": {k: n(k) for k in ("truth_entries", "entries_found", "correct", "right_but_incomplete", "wrong_entries", "missed", "predicted",
                                        "false_entries_headline", "silent_dangerous_errors", "entries_warned")},
            "warned_per_10": {"drug_entries": round(10 * warned / pred, 2) if pred else None,
                              "vitals": round(10 * vw / vf, 2) if vf else None,
                              "all": round(10 * (warned + vw) / (pred + vf), 2) if pred + vf else None}}


def write_csv(out: Path, res: dict) -> None:
    rows = []
    for sid in sorted({r["scene"] for r in res["vitals_rows"]} | {r["scene"] for r in res["drugs"]}):
        v = [r for r in res["vitals_rows"] if r["scene"] == sid]
        i = [r for r in res["injury_rows"] if r["scene"] == sid]
        d = next(r for r in res["drugs"] if r["scene"] == sid)
        f = [r for r in res["false_entries"] if r["scene"] == sid]
        rows.append({"scene": sid, "vitals_truth": len(v), "vitals_found": sum(r["found"] for r in v), "vitals_correct": sum(r["correct"] for r in v),
                     "silent_wrong_vital": sum(r["silent_wrong_vital"] for r in v),
                     "vital_wrong_patient_flagged": sum(r["patient"] == "wrong_flagged" for r in v),
                     "vital_wrong_patient_silent": sum(r["patient"] == "silent_wrong" for r in v),
                     "vital_unassigned": sum(r["patient"] == "unassigned" for r in v),
                     "injuries_truth": len(i), "injuries_found": sum(r["found"] for r in i), "injuries_correct": sum(r["correct"] for r in i),
                     "false_entries_no_entry_lines": len(f), "false_by_tag": "; ".join(f"{k} {n}" for k, n in Counter(f"{x['tag']} ({x['what']})" for x in f).items()),
                     **{k: d[k] for k in ("truth_entries", "entries_found", "correct", "right_but_incomplete", "wrong_entries", "missed", "predicted",
                                          "false_entries_headline", "silent_dangerous_errors", "entries_warned", "vitals_warned", "warnings_by_trigger")}})
    tot = {"scene": "TOTAL"} | {k: sum(r[k] for r in rows) for k in rows[0] if isinstance(rows[0][k], int)}
    with open(out / "per_scene.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows([*rows, tot])
    with open(out / "vitals.csv", "w", newline="") as fh:
        keys = [k for k in res["vitals_rows"][0] if k not in ("attention",)]
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(res["vitals_rows"])


def report(res: dict, meta: dict, root: Path) -> str:
    t = res["totals"]
    L = [f"# Blind vitals v1: {meta['mode']} run", "",
         f"Build `{meta['commit']}`, file SHA-256 `{meta['yaml_sha256']}`, {'recogniser ' + str(meta['device']) if meta['mode'] == 'speech' else 'typed: the written lines, no recogniser'}. "
         "Scored by the rules in the file's header (choices left open: `eval/blind_vitals.py`).", "",
         "## Vitals by type", "", "| type | truth | found | correct | **silent wrong vital** | right patient | Unassigned | wrong patient, flagged | **wrong patient, silent** |",
         "|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {k} | {v['truth']} | {v['found']} | {v['correct']} | {v['silent_wrong_vital']} | {v['patient_right']} | {v['unassigned']} | {v['wrong_flagged']} | {v['silent_wrong_patient']} |"
          for k, v in t["vitals"].items()]
    gcs = [r for r in res["vitals_rows"] if r["components"]]
    L += ["", f"GCS components (bonus): {sum(r['components_read'] for r in gcs)} of {len(gcs)} read (the reader keeps the total only).", "",
          "## Every vital", "", "| scene | line | truth | read | words | patient | warnings |", "|---|---|---|---|---|---|---|"]
    for r in res["vitals_rows"]:
        mark = " **SILENT WRONG VITAL**" if r["silent_wrong_vital"] else "" if r["correct"] else " (wrong)" if r["found"] else ""
        L.append(f"| {r['scene']} | {r['lines']} | {r['type']} {r['truth']} ({r['truth_patient']}) | {r['got'] or '—'}{mark} | {r['words'] or '—'} | "
                 f"{r['patient']} ({r['got_patient']}) | {', '.join(r['warnings'] + r['attention']) or '—'} |")
    L += ["", "Corrected value (V8 line 2, 89 then 91): " + "; ".join(f"{c['scene']}: old value stored {c['old_value_stored'] or 'no'}" for c in res["corrections"]),
          "", "Extra vitals (read on a truth line, matching no truth vital): " + ("; ".join(f"{e['scene']} {e['read']} (\"{e['words']}\")" for e in res["extra_vitals"]) or "none"),
          "", "## Injuries", "", f"Found {t['injuries']['found']} of {t['injuries']['truth']}, correct (side too) {t['injuries']['correct']}.", "",
          "| scene | line | truth | read | patient | read instead |", "|---|---|---|---|---|---|"]
    L += [f"| {r['scene']} | {r['lines']} | {r['truth']} ({r['truth_patient']}) | {r['got'] or '—'} | {r['patient']} ({r['got_patient']}) | {', '.join(r['read_instead']) or ''} |"
          for r in res["injury_rows"]]
    L += ["", "Complaints (not scored by the header): " + "; ".join(f"{c['scene']} {c['truth']}: {'found ' + str(c['got']) if c['found'] else 'not found'}" for c in res["complaints"]),
          "", "## False entries on no_entry lines, by tag", ""]
    L += [f"- {k}: {n}" for k, n in t["false_by_tag"].items()] or ["- none"]
    L += [f"  - {f['scene']} line {f['line'] or ''}: {f['what']} {f['read']} (\"{f['words']}\"){' warned' if f['warned'] else ' no warning'}" for f in res["false_entries"]]
    d = t["drugs"]
    L += ["", "## Drugs and procedures (blind v2 scorer, unchanged)", "",
          f"Truth {d['truth_entries']}, found {d['entries_found']}, correct {d['correct']}, incomplete {d['right_but_incomplete']}, wrong {d['wrong_entries']}, "
          f"missed {d['missed']}, entries made {d['predicted']}, false (headline) {d['false_entries_headline']}, **silent dangerous errors {d['silent_dangerous_errors']}**.", "",
          "| scene | truth | found | correct | incomplete | wrong | false | silent dangerous | false by tag | warnings |", "|---|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {r['scene']} | {r['truth_entries']} | {r['entries_found']} | {r['correct']} | {r['right_but_incomplete']} | {r['wrong_entries']} | {r['false_entries_headline']} | "
          f"{r['silent_dangerous_errors']} | {r['false_by_tag']} | {r['warnings_by_trigger']} |" for r in res["drugs"]]
    w = t["warned_per_10"]
    L += ["", "## Warnings per 10 entries", "", f"Drug and procedure entries {w['drug_entries']}; vitals {w['vitals']}; together {w['all']}.", "",
          "## Voices", ""]
    for x in json.loads((root / "index.json").read_text()):
        L.append(f"- {x['id']}: {', '.join(x['voices'])} ({x['noise']}, {x['snr_db']} dB)")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="part", required=True)
    sub.add_parser("build")
    r = sub.add_parser("run")
    r.add_argument("--mode", choices=["speech", "typed"], required=True)
    r.add_argument("--out", type=Path, required=True)
    sub.add_parser("score").add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.part == "build":
        build()
    elif a.part == "run":
        run(ROOT, a.out, a.mode)
    else:
        score(ROOT, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
