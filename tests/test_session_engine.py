"""Round 16: capture (chunks, hashes, chain), segmentation, recovery, degradation, review gate, outputs, retention.

Speech is the committed Piper fixture, repeated at different gains; the fake transcriber tells the copies apart by peak
level, so it gives the same text for the same segment before and after a restart."""
import io
import json
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from jatayu.api import create_app
from jatayu.asr import AsrResult
from jatayu.audit import sha256_hex
from jatayu.audio import decode_to_16k
from jatayu.session.engine import Runtime, Settings
from jatayu.session.segmenter import StreamSegmenter

RATE = 16000
GAINS = [1.0, 0.75, 0.55, 0.4, 0.3]
TEXTS = ["patient one, adrenaline 1 mg IM given", "uh the traffic was bad today",
         "patient two, give aspirin 300 mg PO", "aspirin 300 mg PO given", "both patients give oxygen"]
CHUNK = RATE * 10


def wav_bytes(x: np.ndarray) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)  # noqa: E702
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def _speech() -> np.ndarray:
    with open("tests/fixtures/adrenaline.wav", "rb") as fh:
        samples, _ = decode_to_16k(fh.read())
    return samples / np.abs(samples).max() * 0.9


def _stream(n=len(TEXTS)) -> np.ndarray:
    sp, sil = _speech(), np.zeros(RATE * 2, np.float32)
    return np.concatenate([np.zeros(RATE, np.float32)] + [np.concatenate([sp * g, sil]) for g in GAINS[:n]])


def _chunks(x: np.ndarray) -> list[bytes]:
    return [wav_bytes(x[i:i + CHUNK]) for i in range(0, len(x), CHUNK)]


class ByLevel:
    device = "cpu"

    def __init__(self, texts=TEXTS):
        self.texts, self.beams = texts, []

    def transcribe(self, samples, beam_size=None):
        self.beams.append(beam_size)
        peak = float(np.abs(samples).max()) / 0.9
        i = int(np.argmin([abs(peak - g) for g in GAINS]))
        return AsrResult(text=self.texts[i], language="en", duration_s=len(samples) / RATE, latency_s=0.01, device="cpu")


def make(tmp_path, texts=TEXTS):
    app = create_app(db_path=tmp_path / "t.sqlite", audio_dir=tmp_path / "audio", transcriber=ByLevel(texts),
                     session_background=False)
    return app, TestClient(app), app.state.session_engine


def start(c, **kw):
    return c.post("/api/sessions", json={"consent": True, **kw}).json()["session_id"]


def send(c, sid, index, data, **form):
    return c.post(f"/api/sessions/{sid}/chunks/{index}", files={"audio": ("c.wav", data, "audio/wav")}, data=form)


def run_session(c, **kw):
    sid = start(c, **kw)
    for i, data in enumerate(_chunks(_stream())):
        assert send(c, sid, i, data).status_code == 200
    assert c.post(f"/api/sessions/{sid}/end").json()["finished"] is True
    return sid


def entries(view):
    return [e for p in view["patients"] for e in p["entries"]] + view["unassigned"]


def payloads(c, sid):
    return [(r["event_type"], json.loads(r["payload_json"]), r) for r in c.get(f"/api/audit?incident_id={sid}").json()]


# ---- capture ------------------------------------------------------------------------------------------------------
def test_start_needs_consent_and_logs_clock_source(tmp_path):
    _, c, _ = make(tmp_path)
    assert c.post("/api/sessions", json={}).status_code == 403
    sid = start(c)
    p = payloads(c, sid)[0][1]
    assert p["type"] == "session_start" and p["consent"]["acknowledged"] and "device clock" in p["clock_source"]
    assert c.get("/api/sessions/consent").json()["text"]


def test_chunks_are_stored_hashed_and_logged_before_processing(tmp_path):
    _, c, engine = make(tmp_path)
    sid = start(c)
    order = []
    engine.on_segment = lambda s, payload: order.append("segment")
    for i, data in enumerate(_chunks(_stream())):
        send(c, sid, i, data)
    c.post(f"/api/sessions/{sid}/end")
    rows = payloads(c, sid)
    chunk_rows = [(p, r) for t, p, r in rows if p.get("type") == "chunk"]
    assert [p["index"] for p, _ in chunk_rows] == list(range(len(chunk_rows)))
    for p, r in chunk_rows:
        stored = (tmp_path / "audio" / p["path"]).read_bytes()
        assert sha256_hex(stored) == p["sha256"] == r["audio_sha256"]
    first_draft = next(i for i, (t, _, _) in enumerate(rows) if t == "draft")
    first_chunk = next(i for i, (_, p, _) in enumerate(rows) if p.get("type") == "chunk")
    assert first_chunk < first_draft
    assert any(p.get("type") == "session_end" for _, p, _ in rows)
    assert c.get("/api/audit/verify").json()["ok"] is True


def test_resend_is_idempotent_gap_and_different_audio_refused(tmp_path):
    _, c, _ = make(tmp_path)
    sid = start(c)
    data = _chunks(_stream())
    assert send(c, sid, 0, data[0]).json()["duplicate"] is False
    assert send(c, sid, 0, data[0]).json()["duplicate"] is True
    assert send(c, sid, 0, data[1]).status_code == 409
    gap = send(c, sid, 2, data[1])
    assert gap.status_code == 409 and gap.json()["detail"]["next_index"] == 1
    c.post(f"/api/sessions/{sid}/end")
    assert send(c, sid, 1, data[1]).status_code == 409


def test_recording_clock_comes_from_the_chunk_stamp(tmp_path):
    _, c, _ = make(tmp_path)
    sid = start(c, started_at="2026-12-04T09:00:00+05:30")
    for i, data in enumerate(_chunks(_stream())):
        send(c, sid, i, data, started_at=f"2026-12-04T09:{i:02d}:00+05:30")  # a device clock jumping a minute a chunk
    c.post(f"/api/sessions/{sid}/end")
    segs = c.get(f"/api/sessions/{sid}").json()["segments"]
    for s in segs:  # recording-clock time follows the stamp of the chunk the segment starts in
        chunk = s["start_sample"] // CHUNK
        assert s["start_time"].startswith(f"2026-12-04T09:{chunk:02d}:")


# ---- timeline, attribution, merge -------------------------------------------------------------------------------------
def test_timeline_per_patient_with_evidence_and_non_clinical_speech(tmp_path):
    _, c, _ = make(tmp_path)
    sid = run_session(c)
    v = c.get(f"/api/sessions/{sid}").json()
    assert [s["transcript"] for s in v["segments"]] == TEXTS
    chatter = v["segments"][1]
    assert chatter["entry_ids"] == [] and chatter["merged_into"] == []  # in the transcript, no entry
    p1, p2 = v["patients"]
    assert (p1["patient"], p2["patient"]) == ("P1", "P2")
    assert [(e["entry"]["drug"]["value"], e["basis"], e["intent"]) for e in p1["entries"]] == [("epinephrine", "explicit", "given")]
    (aspirin,) = p2["entries"]
    assert aspirin["intent"] == "given" and len(aspirin["evidence"]) == 1  # ordered then given: one entry
    assert aspirin["time_source"] == "recording_clock" and aspirin["time"] == aspirin["evidence"][0]["segment_time"]
    assert aspirin["segment"]["end_sample"] > aspirin["segment"]["start_sample"]
    assert v["unassigned"] and all(e["patient"] is None for e in v["unassigned"])
    assert all(e["unconfirmed"] for e in entries(v))
    audio = c.get(f"/api/sessions/{sid}/audio?start={aspirin['segment']['start_sample']}&end={aspirin['segment']['end_sample']}")
    assert audio.status_code == 200 and audio.content[:4] == b"RIFF"


# ---- recovery ---------------------------------------------------------------------------------------------------------
def _summary(v):
    return ([s["transcript"] for s in v["segments"]],
            sorted((e["patient"] or "-", e["entry"]["kind"], e["intent"], len(e["evidence"])) for e in entries(v)),
            [x["sha256"] for x in v["chunks"]])


@pytest.mark.parametrize("crash_after", [1, 2, 3])
def test_crash_mid_processing_then_restart_loses_nothing(tmp_path, crash_after):
    _, ref_c, _ = make(tmp_path / "ref")
    ref = _summary(ref_c.get(f"/api/sessions/{run_session(ref_c)}").json())

    _, c, engine = make(tmp_path / "crash")
    sid = start(c)
    seen = []

    def boom(s, payload):
        seen.append(1)
        if len(seen) == crash_after:
            raise RuntimeError("power cut")

    engine.on_segment = boom
    data = _chunks(_stream())
    sent = 0
    with pytest.raises(RuntimeError):
        for i, d in enumerate(data):
            sent = i + 1
            send(c, sid, i, d)
    del c, engine
    _, c2, _ = make(tmp_path / "crash")  # a new process: state rebuilt from the chain and the stored chunks
    assert c2.get(f"/api/sessions/{sid}/status").json()["next_index"] == sent
    for i in range(sent, len(data)):
        assert send(c2, sid, i, data[i]).status_code == 200
    assert c2.post(f"/api/sessions/{sid}/end").json()["finished"]
    v = c2.get(f"/api/sessions/{sid}").json()
    assert _summary(v) == ref
    assert len({s["index"] for s in v["segments"]}) == len(v["segments"])
    assert c2.get("/api/audit/verify").json()["ok"]


def test_server_start_resumes_pending_audio_and_import_does_not(tmp_path):
    _, c, engine = make(tmp_path)
    sid = start(c)
    engine.process = lambda s: None  # stored and logged, never processed: the process died first
    for i, d in enumerate(_chunks(_stream())):
        send(c, sid, i, d)
    c.post(f"/api/sessions/{sid}/end")
    app2, _, _ = make(tmp_path)
    assert c.get(f"/api/sessions/{sid}").json()["segments"] == []  # building the app alone does nothing
    with TestClient(app2) as c2:  # server startup
        v = c2.get(f"/api/sessions/{sid}").json()
    assert [s["transcript"] for s in v["segments"]] == TEXTS


# ---- real time --------------------------------------------------------------------------------------------------------
def test_degrades_when_behind_logs_it_and_restores(tmp_path):
    _, c, engine = make(tmp_path)
    engine.degrade_s, engine.restore_s = -1.0, -2.0  # always "behind"
    sid = run_session(c)
    modes = [p for _, p, _ in payloads(c, sid) if p.get("type") == "asr_mode"]
    assert modes and modes[0]["beam"] == 1 and "behind" in modes[0]["reason"]
    assert 1 in engine.transcriber.beams
    assert [s["transcript"] for s in c.get(f"/api/sessions/{sid}").json()["segments"]] == TEXTS  # nothing dropped

    engine.degrade_s, engine.restore_s = 30.0, 10.0
    rt = Runtime(sid, engine.runtime(sid).started_at, Settings(), beam=1)
    engine._adjust_beam(rt)  # no backlog
    assert rt.beam == 5


# ---- review -----------------------------------------------------------------------------------------------------------
def _confirm(c, sid, e, ack=()):
    return c.post(f"/api/incidents/{sid}/confirm", json={"entry_ids": [e["entry"]["id"]], "acknowledged": list(ack)})


def _resolve(c, sid, e):
    if e["missing_required"]:
        fields = [f for f in e["missing_required"] if f in ("drug", "dose_value", "dose_unit", "route")]
        if fields:
            c.post(f"/api/incidents/{sid}/entries/{e['entry']['id']}/unknown", json={"fields": fields})


def test_unassigned_and_unclear_block_confirm_until_the_reviewer_decides(tmp_path):
    _, c, _ = make(tmp_path, ["aspirin 300 mg PO", *TEXTS[1:]])
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(1)))
    c.post(f"/api/sessions/{sid}/end")
    (e,) = c.get(f"/api/sessions/{sid}").json()["unassigned"]
    r = _confirm(c, sid, e)
    assert r.status_code == 409
    assert {b["code"] for b in r.json()["detail"]["session"]} == {"patient_unassigned", "intent_unclear"}
    eid = e["entry"]["id"]
    assert c.post(f"/api/sessions/{sid}/entries/{eid}/patient", json={"patient": "P0"}).status_code == 422
    assert c.post(f"/api/sessions/{sid}/entries/{eid}/patient", json={"patient": "P1"}).status_code == 200
    assert c.post(f"/api/sessions/{sid}/entries/{eid}/intent", json={"intent": "given"}).status_code == 200
    v = c.get(f"/api/sessions/{sid}").json()
    (e,) = v["patients"][0]["entries"]
    assert (e["basis"], e["intent"], v["unassigned"]) == ("reviewer", "given", [])
    assert "patient_unassigned" not in e["attention"] and "intent_unclear" not in e["attention"]
    assert _confirm(c, sid, e, ["dose_out_of_range"]).status_code == 200
    assert c.post(f"/api/sessions/{sid}/entries/{eid}/patient", json={"patient": "P2"}).status_code == 409


def test_possible_duplicate_needs_an_explicit_tick(tmp_path):
    texts = ["patient one, aspirin 300 mg PO given", "patient two is breathing", "aspirin 300 mg PO given", "x", "y"]
    _, c, _ = make(tmp_path, texts)
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(3)))
    c.post(f"/api/sessions/{sid}/end")
    v = c.get(f"/api/sessions/{sid}").json()
    by = {p["patient"]: p["entries"] for p in v["patients"]}
    (first,), (second,) = by["P1"], by["P2"]  # both kept: 20 s merge never overrides a different patient between
    assert second["basis"] == "carry_over" and "possible_duplicate" in second["attention"] and first["evidence"] == []
    r = _confirm(c, sid, second)  # carried over: the patient must be confirmed first (round 17)
    assert r.status_code == 409 and r.json()["detail"]["session"][0]["code"] == "patient_assumed"
    assert c.post(f"/api/sessions/{sid}/entries/{second['entry']['id']}/patient", json={"patient": "P2"}).status_code == 200
    r = _confirm(c, sid, second)
    assert r.status_code == 409 and r.json()["detail"]["unacknowledged"][0]["code"] == "possible_duplicate"
    assert _confirm(c, sid, second, ["possible_duplicate"]).status_code == 200


def test_silent_dose_alert_is_off_by_default(tmp_path):
    _, c, _ = make(tmp_path)
    assert c.get(f"/api/sessions/{run_session(c)}/status").json()["alerts"] == []
    on = run_session(c, silent_dose_alert=True)
    assert [a["codes"] for a in c.get(f"/api/sessions/{on}/status").json()["alerts"]] == [["dose_out_of_range"]]


# ---- outputs ----------------------------------------------------------------------------------------------------------
def test_per_patient_json_pdf_and_timeline_are_labelled_unconfirmed(tmp_path):
    _, c, _ = make(tmp_path)
    sid = run_session(c)
    b = c.get(f"/api/sessions/{sid}/patients/P2/bundle").json()
    meds = [x["resource"] for x in b["entry"] if x["resource"]["resourceType"] in ("MedicationAdministration", "Procedure")]  # round 26: the bundle also holds the handover
    assert len(meds) == 1
    assert meds[0]["subject"]["display"] == "Unidentified patient 2"
    prov = json.loads(meds[0]["extension"][0]["valueString"])
    assert prov["unconfirmed"] is True and prov["session"]["patient"] == "P2"
    assert len(prov["session"]["evidence_utterances"]) == 1
    pdf = c.get(f"/api/sessions/{sid}/patients/P2/note.pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    text = " ".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf.content)).pages)
    assert "UNCONFIRMED" in text and "GIVEN" in text and "DRAFT" not in text
    assert c.get(f"/api/sessions/{sid}/timeline.pdf").content[:4] == b"%PDF"
    assert c.get(f"/api/sessions/{sid}/patients/P9/bundle").status_code == 404


def test_ordered_only_is_never_exported_as_administered(tmp_path):
    texts = ["patient one, give aspirin 300 mg PO", "x", "y", "z", "w"]
    _, c, _ = make(tmp_path, texts)
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(1)))
    c.post(f"/api/sessions/{sid}/end")
    (e,) = c.get(f"/api/sessions/{sid}").json()["patients"][0]["entries"]
    assert _confirm(c, sid, e, [f["code"] for f in e["flags"]]).status_code == 200
    b = c.get(f"/api/sessions/{sid}/patients/P1/bundle").json()
    (med,) = [x["resource"] for x in b["entry"] if x["resource"]["resourceType"] in ("MedicationAdministration", "Procedure")]
    assert med["status"] == "in-progress"
    assert json.loads(med["extension"][0]["valueString"])["session"]["intent"] == "ordered"


def test_export_blocked_while_a_required_field_is_empty(tmp_path):
    texts = ["patient one, aspirin given", "x", "y", "z", "w"]
    _, c, _ = make(tmp_path, texts)
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(1)))
    c.post(f"/api/sessions/{sid}/end")
    r = c.get(f"/api/sessions/{sid}/patients/P1/bundle")
    assert r.status_code == 409 and r.json()["detail"]["missing_required"]
    assert c.get(f"/api/sessions/{sid}/patients/P1/note.pdf").status_code == 409
    (e,) = c.get(f"/api/sessions/{sid}").json()["patients"][0]["entries"]
    _resolve(c, sid, e)
    assert c.get(f"/api/sessions/{sid}/patients/P1/bundle").status_code == 200


# ---- privacy ------------------------------------------------------------------------------------------------------
def _review_all(c, sid):
    for e in entries(c.get(f"/api/sessions/{sid}").json()):
        c.post(f"/api/incidents/{sid}/entries/{e['entry']['id']}/reject", json={"reason": "test"})


@pytest.mark.parametrize("retention,kept", [("keep", True), ("delete_after_review", False)])
def test_audio_retention_after_review_keeps_hashes(tmp_path, retention, kept):
    _, c, _ = make(tmp_path)
    sid = run_session(c, retention=retention)
    assert c.post(f"/api/sessions/{sid}/review_complete").status_code == 409  # entries not reviewed yet
    _review_all(c, sid)
    assert c.post(f"/api/sessions/{sid}/review_complete").status_code == 200
    v = c.get(f"/api/sessions/{sid}").json()
    files = list((tmp_path / "audio" / "sessions" / sid).glob("*.wav"))
    assert bool(files) is kept
    assert all(len(x["sha256"]) == 64 for x in v["chunks"]) and v["review_complete"]
    seg = v["segments"][0]
    code = c.get(f"/api/sessions/{sid}/audio?start={seg['start_sample']}&end={seg['end_sample']}").status_code
    assert code == (200 if kept else 410)
    assert c.get("/api/audit/verify").json()["ok"]


@pytest.mark.parametrize("after", [0, 1, 2, 3])
def test_a_segmenter_restarted_after_a_segment_cuts_where_the_uninterrupted_one_does(after):
    audio = _stream()

    def cut(start):
        seg = StreamSegmenter(start_sample=start)
        out = []
        for i in range(start // CHUNK, (len(audio) + CHUNK - 1) // CHUNK):
            out += [(s.start, s.end) for s in seg.feed(audio[max(start, i * CHUNK):(i + 1) * CHUNK])]
        return out + [(s.start, s.end) for s in seg.flush()]

    full = cut(0)
    assert len(full) == len(TEXTS)
    assert cut(full[after][1]) == full[after + 1:]


def test_v1_endpoints_never_export_a_session_as_one_patient_or_add_to_it(tmp_path):
    _, c, _ = make(tmp_path)
    sid = run_session(c)
    assert c.get(f"/api/incidents/{sid}").json()["hands_free"] is True
    for path in ("bundle", "note.pdf"):
        r = c.get(f"/api/incidents/{sid}/{path}")
        assert r.status_code == 409 and r.json()["detail"]["session"] is True
    assert c.post("/api/utterances", data={"incident_id": sid, "text": "aspirin 300 mg PO"}).status_code == 409
    other = c.post("/api/incidents", json={}).json()["id"]
    assert c.get(f"/api/incidents/{other}").json()["hands_free"] is False
    assert c.get(f"/api/incidents/{other}/bundle").status_code == 200
