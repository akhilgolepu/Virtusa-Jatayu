"""Round 26: vitals, injuries and complaint. DEV scenes (eval/scenes_r26_vitals.yaml), never a headline. New file: no
existing scorer or eval file is changed.

    python -m eval.r26_vitals build                       # audio, once (data/scenes/r26vitals, git-ignored; never rebuilt)
    python -m eval.r26_vitals run   --out <dir>           # run the current build on the 12 scenes, save the views
    python -m eval.r26_vitals score --out <dir>           # vitals per type, findings per kind, drugs (blind v2 rules)
    python -m eval.r26_vitals sample --scene <id> --out <dir>   # per-patient JSON, PDF and handover of one scene, unconfirmed
    python -m eval.r26_vitals gaps  --step <r22 step> --out <dir>
                                                          # the known_gap_vitals lines of dev-A, dev-B, blind v1, blind v2

Vitals, per type (hr bp rr spo2 temp glucose gcs pain):
  found           a vital of that type read from a segment that overlaps the truth line
  correct value   found, and the value (both numbers for a blood pressure) is the truth value (to 0.05)
  correct patient found, and the patient is the truth patient. Truth "only" (no patient ever named): Unassigned is right.
                  A described person ("the woman with the head wound") has no number: Unassigned is right.
  silent wrong patient  found, put on another patient number, and no patient warning on it (as for entries: the warning
                  list of policy.warnings, where "patient assumed" is a warning only when more than one patient is present)
  unit right      found, and the unit is the truth unit (as said, or the standard one)
  extra           vitals read that match no truth vital (a line may hold no vital, or the reader may misread one)
Findings (age, sex, mechanism, complaint, injury): found (same kind, overlapping line; for an injury, the truth body site is
in the words read) and correct patient (as above; truth patient "all" is not scored for patient).
Drug and procedure entries of these scenes are judged with the blind v2 rules (eval.blind2_scenes.score_scene, unchanged):
every vitals line is a no_entry line (tag vitals_line), so a vital read as a drug is a false entry there."""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from jatayu import config

YAML = config.ROOT / "eval" / "scenes_r26_vitals.yaml"
ROOT = config.DATA_DIR / "scenes" / "r26vitals"
SEED = 2600
VOICE_OFFSET = 10  # voice pools of eval.blind2_scenes, from the 11th scene on (blind v2 used the first 10)
TYPES = ("hr", "bp", "rr", "spo2", "temp", "glucose", "gcs", "pain")
KINDS = ("age", "sex", "mechanism", "complaint", "injury")
PATIENT_CODES = {"patient_assumed", "patient_unclear", "patient_unassigned"}

# The known_gap_vitals lines, with the value said. dev-A and dev-B have none (their scripts hold no vitals).
# pain_score_remark lines are listed too (blind v1 and v2 tag them so), and the vitals said on lines with no tag.
GAP_LINES = [
    {"set": "blind", "scene": "B1_rta_two_patients", "line": 10, "tag": "known_gap_vitals", "type": "bp", "value": 130, "value2": 80, "patient": "P1"},
    {"set": "blind2", "scene": "C3_airway", "line": 1, "tag": "known_gap_vitals", "type": "spo2", "value": 84, "patient": "P1"},
    {"set": "blind2", "scene": "C5_described_patients", "line": 5, "tag": "known_gap_vitals", "type": "gcs", "value": 13, "patient": "described"},
    {"set": "blind", "scene": "B7_bleeding_and_fracture_stale_gap", "line": 4, "tag": "pain_score_remark", "type": "pain", "value": 6, "patient": "P2"},
    {"set": "blind2", "scene": "C2_number_sound_alikes", "line": 1, "tag": "pain_score_remark", "type": "pain", "value": 9, "patient": "only"},
    {"set": "blind", "scene": "B5_seizure_correction", "line": 4, "tag": "(no tag)", "type": "glucose", "value": 2.1, "patient": "P2"},
    {"set": "blind", "scene": "B3_overdose_negation", "line": 1, "tag": "(no tag)", "type": "rr", "value": 4, "patient": "only"},
]


# ---- build ----------------------------------------------------------------------------------------------------------
def build(yaml_path: Path = YAML, root: Path = ROOT) -> list[dict]:
    """As eval.blind2_scenes.build (same mixer, same voice pools, 3 voices with one Indian-accented per scene), with this
    set's seed and the vitals and findings truth kept in each scene file. Refuses to overwrite: Piper is not deterministic."""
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
                 "vitals": sc["vitals"], "findings": sc["findings"], "date": "2026-12-13", "set": "r26-vitals-dev"}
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

    for sid, h in json.loads((root / "audio.json").read_text()).items():
        if sha256(root / f"{sid}.wav") != h:
            raise SystemExit(f"{sid}.wav differs from the hash taken when it was built")
    (out / "raw").mkdir(parents=True, exist_ok=True)
    start = log_run(config.ROOT / "results", runner="eval.r26_vitals", split="r26-vitals-dev", part="run", tag=out.name)
    asr, load_s = transcriber(root / "asr_cache.jsonl")
    for x in json.loads((root / "index.json").read_text()):
        r = bs.run_scene(x["id"], asr, root)
        (out / "raw" / f"{x['id']}.view.json").write_text(json.dumps(r["view"], indent=1, default=str), encoding="utf-8")
        print(f"{x['id']}: rtf {r['timing']['rtf']}", flush=True)
    (out / "run_meta.json").write_text(json.dumps({"commit": start["commit"], "device": getattr(asr, "device", None),
                                                   "asr_cache": {"hits": asr.hits, "misses": asr.misses}}, indent=1), encoding="utf-8")


# ---- score ----------------------------------------------------------------------------------------------------------
def all_findings(view: dict) -> list[dict]:
    return [*[f for p in view["patients"] for f in p.get("findings", [])], *view.get("unassigned_findings", [])]


def _line_window(scene: dict, n: int) -> tuple[int, int]:
    ln = next(x for x in scene["lines"] if x["n"] == n)
    return int(ln["start_s"] * 16000), int(ln["end_s"] * 16000)


def _overlaps(f: dict, win: tuple[int, int]) -> bool:
    return f["start_sample"] < win[1] and f["end_sample"] > win[0]


def _same(a, b) -> bool:
    return a is not None and b is not None and abs(float(a) - float(b)) <= 0.05


def patient_verdict(truth: str, f: dict) -> str:
    """right | wrong_flagged | silent_wrong | unassigned (truth had a number) | not_scored"""
    if truth == "all":
        return "not_scored"
    got = f["patient"]
    if truth in ("only", "described"):
        return "right" if got is None else ("wrong_flagged" if PATIENT_CODES & set(f.get("attention", [])) else "silent_wrong")
    if got == truth:
        return "right"
    if got is None:
        return "unassigned"
    return "wrong_flagged" if PATIENT_CODES & set(f.get("attention", [])) else "silent_wrong"


def score_vitals(scene: dict, view: dict) -> tuple[list[dict], list[dict]]:
    preds = [f for f in all_findings(view) if f["kind"] == "vital"]
    used: set[str] = set()
    rows = []
    for tv in scene["vitals"]:
        win = _line_window(scene, tv["line"])
        cands = [f for f in preds if f["type"] == tv["type"] and f["id"] not in used and _overlaps(f, win)]
        cands.sort(key=lambda f: (not (_same(f["value"], tv["value"]) and (tv.get("value2") is None or _same(f["value2"], tv["value2"]))),))
        f = cands[0] if cands else None
        if f:
            used.add(f["id"])
        value_ok = bool(f) and _same(f["value"], tv["value"]) and (tv.get("value2") is None or _same(f["value2"], tv["value2"]))
        rows.append({"scene": scene["id"], "line": tv["line"], "type": tv["type"], "truth_patient": tv["patient"],
                     "truth": f"{tv['value']:g}" + (f"/{tv['value2']:g}" if tv.get("value2") is not None else "") + f" {tv.get('unit', '')}",
                     "found": bool(f), "value_ok": value_ok, "unit_ok": bool(f) and f["unit"] == tv.get("unit"),
                     "patient": patient_verdict(tv["patient"], f) if f else "-", "got": f["display"] if f else None,
                     "got_patient": f["patient"] if f else None, "words": f["words"] if f else None,
                     "warnings": [w["code"] for w in f["warnings"]] if f else []})
    extra = [{"scene": scene["id"], "type": f["type"], "got": f["display"], "words": f["words"], "patient": f["patient"]}
             for f in preds if f["id"] not in used]
    return rows, extra


def score_findings(scene: dict, view: dict) -> list[dict]:
    preds = [f for f in all_findings(view) if f["kind"] in KINDS]
    used: set[str] = set()
    rows = []
    for tf in scene["findings"]:
        win = _line_window(scene, tf["line"])
        cands = [f for f in preds if f["kind"] == tf["kind"] and f["id"] not in used and _overlaps(f, win)
                 and (tf["kind"] != "injury" or tf["site"].rstrip("s").lower() in f["words"].lower())]
        f = cands[0] if cands else None
        if f:
            used.add(f["id"])
        rows.append({"scene": scene["id"], "line": tf["line"], "kind": tf["kind"], "truth": tf["text"], "truth_patient": tf["patient"],
                     "found": bool(f), "patient": patient_verdict(tf["patient"], f) if f else "-",
                     "got": (f["text"] or f["words"]) if f else None, "got_patient": f["patient"] if f else None})
    return rows


def summarise(rows: list[dict], key: str, keys: tuple[str, ...]) -> dict:
    out = {}
    for k in (*keys, "all"):
        rs = [r for r in rows if k == "all" or r[key] == k]
        found = [r for r in rs if r["found"]]
        scored = [r for r in found if r["patient"] != "not_scored"]
        out[k] = {"truth": len(rs), "found": len(found), "patient_right": sum(r["patient"] == "right" for r in scored),
                  "patient_scored": len(scored), "unassigned": sum(r["patient"] == "unassigned" for r in scored),
                  "wrong_flagged": sum(r["patient"] == "wrong_flagged" for r in scored),
                  "silent_wrong_patient": sum(r["patient"] == "silent_wrong" for r in scored)}
        if "value_ok" in (rs[0] if rs else {}):
            out[k] |= {"value_right": sum(r["value_ok"] for r in rs), "unit_right": sum(r["unit_ok"] for r in rs)}
    return out


def score(root: Path, out: Path) -> dict:
    from eval import blind2_scenes as b2

    vit, ext, fnd, drug_rows = [], [], [], []
    for x in json.loads((root / "index.json").read_text()):
        scene = json.loads((root / f"{x['id']}.json").read_text())
        view = json.loads((out / "raw" / f"{x['id']}.view.json").read_text())
        v, e = score_vitals(scene, view)
        vit += v
        ext += e
        fnd += score_findings(scene, view)
        d = b2.score_scene(scene, view)
        drug_rows.append({"scene": x["id"], **b2.per_scene_row(x["id"], d)})
    res = {"vitals": summarise(vit, "type", TYPES), "findings": summarise(fnd, "kind", KINDS), "extra_vitals": ext,
           "vitals_rows": vit, "findings_rows": fnd, "drugs": drug_rows}
    (out / "scores.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    (out / "vitals.md").write_text(vitals_table(res["vitals"]) + "\n\nExtra vitals (read, no truth vital on that line): "
                                   + (", ".join(f"{e['scene']} {e['got']} (“{e['words']}”)" for e in ext) or "none") + "\n", encoding="utf-8")
    (out / "findings.md").write_text(findings_table(res["findings"]) + "\n", encoding="utf-8")
    (out / "misses.md").write_text(misses(vit, fnd), encoding="utf-8")
    print(vitals_table(res["vitals"]))
    print()
    print(findings_table(res["findings"]))
    return res


def vitals_table(s: dict) -> str:
    head = ("| vital | truth | found | correct value | unit right | correct patient | Unassigned (truth had a number) "
            "| wrong patient, flagged | silent wrong patient |\n|---|---|---|---|---|---|---|---|---|")
    rows = [f"| {k} | {v['truth']} | {v['found']} | {v['value_right']} | {v['unit_right']} | {v['patient_right']} | "
            f"{v['unassigned']} | {v['wrong_flagged']} | {v['silent_wrong_patient']} |" for k, v in s.items()]
    return "\n".join([head, *rows])


def findings_table(s: dict) -> str:
    head = ("| kind | truth | found | correct patient (of scored) | Unassigned (truth had a number) | wrong patient, flagged "
            "| silent wrong patient |\n|---|---|---|---|---|---|---|")
    rows = [f"| {k} | {v['truth']} | {v['found']} | {v['patient_right']} of {v['patient_scored']} | {v['unassigned']} | "
            f"{v['wrong_flagged']} | {v['silent_wrong_patient']} |" for k, v in s.items()]
    return "\n".join([head, *rows])


def misses(vit: list[dict], fnd: list[dict]) -> str:
    out = ["# Vitals not found, wrong or on the wrong patient", "", "| scene | line | vital | truth | got | words | patient |", "|---|---|---|---|---|---|---|"]
    out += [f"| {r['scene']} | {r['line']} | {r['type']} | {r['truth']} ({r['truth_patient']}) | {r['got'] or '—'} | {r['words'] or '—'} | "
            f"{r['patient']} ({r['got_patient']}) |" for r in vit if not (r["found"] and r["value_ok"] and r["patient"] == "right")]
    out += ["", "# Findings not found or on the wrong patient", "", "| scene | line | kind | truth | got | patient |", "|---|---|---|---|---|---|"]
    out += [f"| {r['scene']} | {r['line']} | {r['kind']} | {r['truth']} ({r['truth_patient']}) | {r['got'] or '—'} | {r['patient']} ({r['got_patient']}) |"
            for r in fnd if not (r["found"] and r["patient"] in ("right", "not_scored"))]
    return "\n".join(out) + "\n"


# ---- known_gap_vitals lines ---------------------------------------------------------------------------------------
def gaps(step: str, out: Path) -> list[dict]:
    """Each line: typed (the reader on the words as written) and speech (the saved views of an eval.r22 step, which ran the
    whole session engine). The old scorers are not touched; this table is separate."""
    from eval.blind_scenes import LEAD_IN_S  # noqa: F401  (the scene files carry their own line times)
    from jatayu.extract.findings import read_vitals
    import yaml

    texts = {}
    for name, path in (("blind", "scenes_blind_v1.yaml"), ("blind2", "scenes_blind_v2.yaml")):
        for sc in yaml.safe_load((config.ROOT / "eval" / path).read_text())["scenes"]:
            for n, _t, _r, text in sc["lines"]:
                texts[(name, sc["id"], n)] = text
    work = config.DATA_DIR / "r22" / step
    views = {s: {sc["id"]: (sc, v) for sc, v in json.loads((work / f"{s}.json").read_text())} for s in ("blind", "blind2")}
    rows = []
    for g in GAP_LINES:
        text = texts[(g["set"], g["scene"], g["line"])]
        typed = [f for f in read_vitals(text) if f.type == g["type"]]
        t_ok = bool(typed) and _same(typed[0].value, g["value"]) and (g.get("value2") is None or _same(typed[0].value2, g["value2"]))
        scene, view = views[g["set"]][g["scene"]]
        win = _line_window(scene, g["line"])
        sp = [f for f in all_findings(view) if f["kind"] == "vital" and f["type"] == g["type"] and _overlaps(f, win)]
        f = sp[0] if sp else None
        s_ok = bool(f) and _same(f["value"], g["value"]) and (g.get("value2") is None or _same(f["value2"], g["value2"]))
        heard = next((s["transcript"] for s in view["segments"] if s["start_sample"] < win[1] and s["end_sample"] > win[0]), None)
        entries = [e for e in [*[x for p in view["patients"] for x in p["entries"]], *view["unassigned"]]
                   if e["segment"]["start_sample"] is not None and e["segment"]["start_sample"] < win[1] and e["segment"]["end_sample"] > win[0]]
        rows.append({**g, "said": text, "heard": heard, "typed_found": bool(typed), "typed_value_ok": t_ok,
                     "speech_found": bool(f), "speech_value_ok": s_ok, "speech_got": f["display"] if f else None,
                     "speech_patient": (patient_verdict(g["patient"], f) + f" ({f['patient']})") if f else "-",
                     "entries_from_line": [((e["entry"].get("drug") or e["entry"].get("procedure") or {}).get("value")) for e in entries
                                           if any(x for x in [e["entry"].get("drug"), e["entry"].get("procedure")])]})
    out.mkdir(parents=True, exist_ok=True)
    (out / "gap_lines.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    md = ["| set | scene | line | tag | said | vital | typed: found / value | speech: heard | speech: read | speech: patient |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    md += [f"| {r['set']} | {r['scene']} | {r['line']} | {r['tag']} | {r['said']} | {r['type']} "
           f"{r['value']:g}{('/' + format(r['value2'], 'g')) if r.get('value2') else ''} | {'yes' if r['typed_found'] else 'no'} / "
           f"{'right' if r['typed_value_ok'] else 'wrong' if r['typed_found'] else '—'} | {r['heard']} | {r['speech_got'] or 'not read'}"
           f"{'' if r['speech_value_ok'] or not r['speech_found'] else ' (WRONG VALUE)'} | {r['speech_patient']} |" for r in rows]
    (out / "gap_lines.md").write_text("dev-A and dev-B: no known_gap_vitals line (their scripts hold no vitals).\n\n" + "\n".join(md) + "\n",
                                      encoding="utf-8")
    print("\n".join(md))
    return rows


# ---- handover sample ------------------------------------------------------------------------------------------------
def sample(sid: str, out: Path) -> None:
    """The per-patient JSON and PDF of one scene as the system read it, nothing confirmed (every finding and entry stays
    unconfirmed, as a reviewer would first see it)."""
    import shutil
    import tempfile
    from datetime import timedelta

    from fastapi.testclient import TestClient

    from eval.blind_scenes import CHUNK, app_at, finish, read_scene, scene_start, wav_bytes
    from eval.scenes import transcriber
    from jatayu.session.engine import Settings

    asr, _ = transcriber(ROOT / "asr_cache.jsonl")
    scene, audio = read_scene(sid, ROOT)
    t0 = scene_start(scene)
    work = Path(tempfile.mkdtemp(prefix="r26-"))
    try:
        app = app_at(work, asr)
        engine = app.state.session_engine
        s = engine.start(consent=True, settings=Settings(), started_at=t0)["session_id"]
        times = []
        for i in range(0, (len(audio) + CHUNK - 1) // CHUNK):
            part = audio[i * CHUNK:(i + 1) * CHUNK]
            engine.add_chunk(s, i, wav_bytes(part), t0 + timedelta(seconds=i * 30), partial=len(part) < CHUNK)
        finish(engine, s, times)
        c = TestClient(app)
        out.mkdir(parents=True, exist_ok=True)
        for p in c.get(f"/api/sessions/{s}").json()["patients"]:
            pat = p["patient"]
            (out / f"{sid}-{pat}.json").write_text(json.dumps(c.get(f"/api/sessions/{s}/patients/{pat}/bundle").json(), indent=1), encoding="utf-8")
            (out / f"{sid}-{pat}.pdf").write_bytes(c.get(f"/api/sessions/{s}/patients/{pat}/note.pdf").content)
            (out / f"{sid}-{pat}.handover.json").write_text(json.dumps(c.get(f"/api/sessions/{s}/patients/{pat}/handover").json(), indent=1),
                                                           encoding="utf-8")
            print(out / f"{sid}-{pat}.pdf")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="part", required=True)
    sub.add_parser("build")
    sub.add_parser("run").add_argument("--out", type=Path, required=True)
    sub.add_parser("score").add_argument("--out", type=Path, required=True)
    g = sub.add_parser("gaps")
    g.add_argument("--step", required=True)
    g.add_argument("--out", type=Path, required=True)
    sm = sub.add_parser("sample")
    sm.add_argument("--scene", required=True)
    sm.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.part == "sample":
        sample(a.scene, a.out)
        return 0
    if a.part == "build":
        build()
    elif a.part == "run":
        run(ROOT, a.out)
    elif a.part == "score":
        score(ROOT, a.out)
    else:
        gaps(a.step, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
