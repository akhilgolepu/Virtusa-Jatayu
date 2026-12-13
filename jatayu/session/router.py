"""HTTP API of hands-free incident mode (round 16).

  GET  /api/sessions/consent                         the notice shown before Start
  POST /api/sessions                                 Start (consent required); settings: carry-over, merge window,
                                                     retention, silent dose alert
  GET  /api/sessions                                 hands-free sessions
  POST /api/sessions/{sid}/chunks/{index}            one numbered audio chunk (stored, hashed, logged, then queued)
  POST /api/sessions/{sid}/end                       End
  GET  /api/sessions/{sid}/status                    received / processed / backlog / beam (+ silent alerts if on)
  GET  /api/sessions/{sid}                           the review view: per-patient timelines, unassigned, segments
  GET  /api/sessions/{sid}/audio?start=&end=&pad_s=  the audio of a sample range (a segment), WAV; pad_s adds up to 5 s on
                                                     either side, as far as the recording goes (the review screen: 1 s)
  POST /api/sessions/{sid}/entries                   reviewer adds an entry the system missed (round 17): patient, drug,
                                                     dose, route, intent, time, linked to a time in the recording
  POST /api/sessions/{sid}/entries/{eid}/patient     reviewer assigns or confirms a patient (P1..P9)
  POST /api/sessions/{sid}/one_patient               reviewer confirms the patient of every carried-over entry at once
                                                     (round 20); refused unless the view offers it (`one_patient`)
  POST /api/sessions/{sid}/entries/{eid}/intent      reviewer sets ordered / given
  POST /api/sessions/{sid}/entries/{eid}/accept_suggestion   reviewer takes the suggested drug for an unknown word (round 22)
  POST /api/sessions/{sid}/findings/{fid}/review     reviewer confirms or rejects a vital / injury / complaint (round 26),
                                                     and/or sets its patient
  GET  /api/sessions/{sid}/patients/{P}/handover     the ATMIST handover of one patient (round 26), from its bundle
  POST /api/sessions/{sid}/retention                 keep | delete_after_review
  POST /api/sessions/{sid}/review_complete           every entry confirmed or rejected; deletes the audio if the
                                                     retention says so (the chain keeps every hash)
  GET  /api/sessions/{sid}/patients/{P}/bundle       FHIR-lite JSON of one patient
  GET  /api/sessions/{sid}/patients/{P}/note.pdf     PDF of one patient
  GET  /api/sessions/{sid}/timeline.pdf              the whole incident in time order

Edit, mark unknown, reject and confirm use the incident endpoints (a session is an incident); confirm also applies the
session check (patient assigned, intent set)."""
from __future__ import annotations

import re
import threading
from datetime import datetime

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

from jatayu.audit import AuditLog
from jatayu.incident import apply_user_edit, incident_state
from jatayu.session import outputs
from jatayu.session.engine import CHUNK_S, CONSENT_TEXT, CONSENT_VERSION, RETENTION, SessionEngine, SessionError, Settings
from jatayu.session.view import alerts, is_session, session_view

_PATIENT = re.compile(r"^P[1-9]$")


class StartIn(BaseModel):
    consent: bool = False
    label: str | None = None
    carry_over_s: float = 60.0
    pause_s: float = 30.0
    merge_s: float = 20.0
    retention: str = "keep"
    silent_dose_alert: bool = False
    started_at: str | None = None  # device time of the first sample (ISO 8601); default: server time now


class PatientIn(BaseModel):
    patient: str


class OnePatientIn(BaseModel):
    patient: str
    entry_ids: list[str]  # the entries the reviewer saw: if the offer has changed since, nothing is written


class IntentIn(BaseModel):
    intent: str


class FindingIn(BaseModel):  # round 26: confirm or reject a finding, and/or set its patient
    status: str | None = None
    patient: str | None = None


class AcceptIn(BaseModel):
    drug: str  # the suggestion the reviewer saw: if it is another one now, nothing is written


class AddEntryIn(BaseModel):
    """An entry the reviewer adds (round 17). audio_s: seconds into the recording the entry is linked to."""
    patient: str
    drug: str
    intent: str
    audio_s: float
    dose_value: float | None = None
    dose_unit: str | None = None
    route: str | None = None
    time: str | None = None  # ISO 8601; default: the recording-clock time at audio_s
    from_mention: str | None = None


class RetentionIn(BaseModel):
    retention: str


def create_session_router(engine: SessionEngine, audit: AuditLog, incidents, lexicon, device: str,
                          write_lock: threading.Lock) -> APIRouter:
    r = APIRouter(prefix="/api/sessions")

    def _err(exc: SessionError):
        return HTTPException(exc.status, exc.detail)

    def _view(sid: str) -> dict:
        if incidents.get(sid) is None or not is_session(audit, sid):
            raise HTTPException(404, "unknown session")
        return session_view(audit, sid)

    def _entry(view: dict, eid: str) -> dict:
        for e in [*[x for p in view["patients"] for x in p["entries"]], *view["unassigned"]]:
            if e["entry"]["id"] == eid:
                return e
        raise HTTPException(404, "unknown entry")

    @r.get("/consent")
    def consent():
        return {"version": CONSENT_VERSION, "text": CONSENT_TEXT, "retention_options": list(RETENTION),
                "chunk_seconds": CHUNK_S}

    @r.post("")
    def start(body: StartIn):
        if not (0 < body.carry_over_s <= 600 and 0 < body.merge_s <= 120 and 0 < body.pause_s <= 600):
            raise HTTPException(422, "carry_over_s and pause_s must be in (0, 600] and merge_s in (0, 120]")
        try:
            t0 = datetime.fromisoformat(body.started_at) if body.started_at else None
            if t0 is not None and t0.tzinfo is None:
                t0 = t0.astimezone()
            return engine.start(consent=body.consent, label=body.label, started_at=t0,
                                settings=Settings(body.carry_over_s, body.merge_s, body.retention, body.silent_dose_alert,
                                                  body.pause_s))
        except SessionError as exc:
            raise _err(exc) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @r.get("")
    def list_sessions():
        return [inc for inc in incidents.list() if is_session(audit, inc["id"])]

    @r.post("/{sid}/chunks/{index}")
    def chunk(sid: str, index: int, audio: UploadFile = File(...), started_at: str | None = Form(None),
              partial: bool = Form(False)):
        if incidents.get(sid) is None:
            raise HTTPException(404, "unknown session")
        try:
            t = datetime.fromisoformat(started_at) if started_at else None
            if t is not None and t.tzinfo is None:
                t = t.astimezone()
            return engine.add_chunk(sid, index, audio.file.read(), t, partial)
        except SessionError as exc:
            raise _err(exc) from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @r.post("/{sid}/end")
    def end(sid: str):
        if incidents.get(sid) is None:
            raise HTTPException(404, "unknown session")
        try:
            return engine.end(sid)
        except SessionError as exc:
            raise _err(exc) from exc

    @r.get("/{sid}/status")
    def status(sid: str):
        if incidents.get(sid) is None:
            raise HTTPException(404, "unknown session")
        try:
            st = engine.status(sid)
        except SessionError as exc:
            raise _err(exc) from exc
        # the view folds every row: only build it during recording when the silent alert is on
        return {**st, "alerts": alerts(session_view(audit, sid)) if st["settings"]["silent_dose_alert"] else []}

    @r.get("/{sid}")
    def view(sid: str):
        try:
            status = engine.status(sid)  # before the entries: the screen stops asking once this says finished, so they must be at least as new
        except SessionError:
            status = None
        v = _view(sid) | {"status": status}
        v["alerts"] = alerts(v)
        v["counts"] = outputs.counts(v)
        v["lexicon"] = {"drugs": sorted(lexicon.drug_names()), "routes": lexicon.route_codes()}
        return v

    @r.get("/{sid}/audio")
    def audio(sid: str, start: int, end: int, pad_s: float = 0.0):
        _view(sid)
        if not 0 <= pad_s <= 5:
            raise HTTPException(422, "pad_s must be 0 to 5")
        if not 0 <= start < end or end - start > 16000 * 120:
            raise HTTPException(422, "give 0 <= start < end, at most 120 s")
        try:
            pad = int(pad_s * 16000)  # segment_audio stops at the end of the recording
            return Response(engine.segment_audio(sid, max(0, start - pad), end + pad), media_type="audio/wav")
        except SessionError as exc:
            raise _err(exc) from exc

    def _review_write(sid: str, eid: str, payload: dict):
        with write_lock:
            e = _entry(_view(sid), eid)
            if e["status"] in ("confirmed", "rejected"):
                raise HTTPException(409, f"the entry is already {e['status']}")
            seq = incident_state(audit, sid).entries[eid].history[-1]
            row = audit.append("edit", sid, {**payload, "entry_id": eid}, supersedes_seq=seq)
        return {"seq": row.seq}

    @r.post("/{sid}/entries/{eid}/patient")
    def assign_patient(sid: str, eid: str, body: PatientIn):
        if not _PATIENT.match(body.patient):
            raise HTTPException(422, "patient must be P1..P9")
        return _review_write(sid, eid, {"type": "assign_patient", "patient": body.patient})

    @r.post("/{sid}/one_patient")
    def one_patient(sid: str, body: OnePatientIn):
        with write_lock:
            offer = _view(sid)["one_patient"]
            if offer is None:
                raise HTTPException(409, "more than one patient may be present, or the session is not finished: confirm the patient of each entry")
            if body.patient != offer["patient"] or set(body.entry_ids) != set(offer["entry_ids"]):
                raise HTTPException(409, "stale: the entries changed since they were shown")
            state = incident_state(audit, sid)
            rows = [audit.append("edit", sid, {"type": "assign_patient", "patient": offer["patient"], "entry_id": eid,
                                               "one_confirm_for": len(offer["entry_ids"])}, supersedes_seq=state.entries[eid].history[-1])
                    for eid in offer["entry_ids"]]
        return {"seqs": [r.seq for r in rows]}

    @r.post("/{sid}/entries/{eid}/intent")
    def set_intent(sid: str, eid: str, body: IntentIn):
        if body.intent not in ("ordered", "given"):
            raise HTTPException(422, "intent must be ordered or given")
        return _review_write(sid, eid, {"type": "set_intent", "intent": body.intent})

    @r.post("/{sid}/entries/{eid}/accept_suggestion")
    def accept_suggestion(sid: str, eid: str, body: AcceptIn):
        with write_lock:
            v = _view(sid)
            e = _entry(v, eid)
            if e["status"] in ("confirmed", "rejected"):
                raise HTTPException(409, f"the entry is already {e['status']}")
            s = e["suggestion"]
            if s is None or s["drug"] != body.drug:
                raise HTTPException(409, "there is no such suggestion for this entry now")
            current = incident_state(audit, sid).entries[eid]
            old = current.entry
            entry = apply_user_edit(old, old.model_copy(update={"drug": old.drug.model_copy(update={"value": s["drug"]})}))
            entry = entry.model_copy(update={"drug": entry.drug.model_copy(update={"raw": old.drug.raw})})  # the heard word is never lost
            others = {x["entry"]["id"] for p in v["patients"] if p["patient"] == e["patient"] for x in p["entries"] if x["status"] != "rejected"} - {eid}
            entry = engine.validator([entry], [x.entry for i, x in incident_state(audit, sid).entries.items() if i in others])[0]
            row = audit.append("edit", sid, {"type": "accept_suggestion", "entry_id": eid, "heard": old.drug.raw, "drug": s["drug"],
                                             "similarity": s["similarity"], "entry": entry.model_dump(mode="json")}, supersedes_seq=current.history[-1])
        return {"seq": row.seq, "entry": entry.model_dump(mode="json")}

    @r.post("/{sid}/entries")
    def add_entry(sid: str, body: AddEntryIn):
        if not _PATIENT.match(body.patient):
            raise HTTPException(422, "patient must be P1..P9")
        try:
            t = datetime.fromisoformat(body.time) if body.time else None
            if t is not None and t.tzinfo is None:
                t = t.astimezone()
        except ValueError as exc:
            raise HTTPException(422, f"time: {exc}") from exc
        with write_lock:
            _view(sid)
            try:
                return engine.add_entry(sid, patient=body.patient, drug=body.drug, intent=body.intent, audio_s=body.audio_s,
                                        dose_value=body.dose_value, dose_unit=body.dose_unit, route=body.route, time=t,
                                        from_mention=body.from_mention)
            except SessionError as exc:
                raise _err(exc) from exc

    @r.post("/{sid}/retention")
    def retention(sid: str, body: RetentionIn):
        v = _view(sid)
        if body.retention not in RETENTION:
            raise HTTPException(422, f"retention must be one of {list(RETENTION)}")
        if v["audio_deleted"]:
            raise HTTPException(409, "the audio is already deleted")
        row = audit.append("edit", sid, {"type": "retention", "retention": body.retention})
        return {"seq": row.seq, "retention": body.retention}

    @r.post("/{sid}/review_complete")
    def review_complete(sid: str):
        with write_lock:
            v = _view(sid)
            if not v["ended"]:
                raise HTTPException(409, "end the session first")
            st = engine.status(sid)
            if not st["finished"]:
                raise HTTPException(409, "the session is still being processed")
            open_ = [e["entry"]["id"] for p in v["patients"] for e in p["entries"] if e["status"] not in ("confirmed", "rejected")]
            open_ += [e["entry"]["id"] for e in v["unassigned"] if e["status"] != "rejected"]
            if open_:
                raise HTTPException(409, {"unreviewed": open_,
                                          "message": "confirm or reject every entry (unassigned ones too) first"})
            row = audit.append("edit", sid, {"type": "review_complete", "retention": v["settings"]["retention"]})
            deleted = []
            if v["settings"]["retention"] == "delete_after_review" and not v["audio_deleted"]:
                for c in engine.runtime(sid).chunks:
                    path = engine.audio_root / c.path
                    if path.exists():
                        path.unlink()
                        deleted.append({"index": c.index, "sha256": c.sha256})
                audit.append("edit", sid, {"type": "audio_deleted", "chunks": deleted,
                                           "note": "audio files deleted after review; each chunk's SHA-256 stays in "
                                                   "the chain (chunk rows and this row)"})
        return {"seq": row.seq, "audio_deleted": len(deleted)}

    def _patient_entries(v: dict, patient: str) -> list[dict]:
        p = next((x for x in v["patients"] if x["patient"] == patient), None)
        if p is None:
            raise HTTPException(404, "unknown patient")
        return p["entries"]

    def _patient_bundle(sid: str, patient: str) -> tuple[dict, dict]:
        v = _view(sid)
        blocked = outputs.blocked([e for e in _patient_entries(v, patient) if e["status"] != "rejected"])
        if blocked:
            raise HTTPException(409, {"missing_required": blocked,
                                      "message": "export blocked: a required field is empty; enter it or mark it unknown"})
        return v, outputs.patient_bundle(v, patient, lexicon, device)

    @r.post("/{sid}/findings/{fid}/review")
    def review_finding(sid: str, fid: str, body: FindingIn):
        if body.status not in (None, "confirmed", "rejected") or (body.status is None and body.patient is None):
            raise HTTPException(422, "give status confirmed or rejected, and/or a patient")
        if body.patient is not None and not _PATIENT.match(body.patient):
            raise HTTPException(422, "patient must be P1..P9")
        with write_lock:
            v = _view(sid)
            f = next((x for x in [*[y for p in v["patients"] for y in p["findings"]], *v["unassigned_findings"]]
                      if x["id"] == fid), None)
            if f is None:
                raise HTTPException(404, "unknown finding")
            if f["status"] != "unconfirmed":
                raise HTTPException(409, f"the finding is already {f['status']}")
            if body.status == "confirmed" and not (body.patient or f["patient"]):
                raise HTTPException(409, "assign a patient before confirming (never assigned automatically)")
            row = audit.append("edit", sid, {"type": "finding_review", "finding_id": fid,
                                             **({"status": body.status} if body.status else {}),
                                             **({"patient": body.patient} if body.patient else {})})
        return {"seq": row.seq}

    @r.get("/{sid}/patients/{patient}/handover")
    def patient_handover(sid: str, patient: str):
        """Round 26: read-only, from the same validated bundle as the JSON export (no export gate: nothing leaves)."""
        v = _view(sid)
        _patient_entries(v, patient)
        return outputs.handover_of(outputs.patient_bundle(v, patient, lexicon, device))

    @r.get("/{sid}/patients/{patient}/bundle")
    def patient_bundle(sid: str, patient: str):
        return _patient_bundle(sid, patient)[1]

    @r.get("/{sid}/patients/{patient}/note.pdf")
    def patient_pdf(sid: str, patient: str):
        v, bundle = _patient_bundle(sid, patient)
        pdf = outputs.patient_pdf(v, patient, bundle, audit.rows(sid), audit.verify(), device)
        return Response(pdf, media_type="application/pdf",
                        headers={"Content-Disposition": f'inline; filename="scribe108-{sid[:8]}-{patient}.pdf"'})

    @r.get("/{sid}/timeline.pdf")
    def timeline(sid: str):
        pdf = outputs.timeline_pdf(_view(sid), audit.verify(), device)
        return Response(pdf, media_type="application/pdf",
                        headers={"Content-Disposition": f'inline; filename="scribe108-{sid[:8]}-timeline.pdf"'})

    return r
