"""Outputs of a hands-free session (round 16, item 9): JSON (FHIR-lite) and PDF per patient, plus an incident timeline.

Per patient: the patient's entries only, subject "Unidentified patient N" (identifier <session id>#PN). Each resource's
provenance carries the attribution (patient, basis), the intent, the time source, the audio segment and the evidence
utterances, and `unconfirmed: true` until a reviewer confirms it; the PDF prints UNCONFIRMED. An entry only ever
ORDERED (never said as given) stays FHIR status in-progress even when confirmed: the export never claims an
administration that was not stated. Unassigned entries are in no patient's record: the timeline PDF lists them, and
every per-patient export says how many there are.

The required-field gate (round 15) applies: an export is refused while an entry in it has an empty required field
not marked unknown."""
from __future__ import annotations

import io
import json
from datetime import datetime
from xml.sax.saxutils import escape

from jatayu.output.fhir import PATIENT_SYSTEM, _canonical, _communication, _meta, _resource, validate_bundle
from jatayu.session import handover
from jatayu.session.view import entry_for_output

FHIR_STATUS = {"confirmed": "completed", "rejected": "entered-in-error"}


def _subject(sid: str, patient: str) -> dict:
    return {"identifier": {"system": PATIENT_SYSTEM, "value": f"{sid}#{patient}"},
            "display": f"Unidentified patient {patient[1:]}"}


def _resource_for(sid: str, e: dict, lexicon) -> dict:
    status = FHIR_STATUS.get(e["status"], "in-progress")
    if status == "completed" and e["intent"] == "ordered":
        status = "in-progress"  # ordered, never stated as given: not written as an administration
    res = _resource(entry_for_output(e), lexicon, sid, status, e["segment"]["utterance_id"], e["status"], e["unknown"])
    if e["patient"]:
        res["subject"] = _subject(sid, e["patient"])
    record = json.loads(res["extension"][0]["valueString"])
    record["unconfirmed"] = e["unconfirmed"]
    still = {f["code"] for f in e["flags"]}
    resolved = [f["code"] for f in record["flags"] if f["code"] not in still]
    record["flags"] = e["flags"]  # what still applies after review; the chain keeps the original row
    record["session"] = {"resolved_by_review": resolved, "patient": e["patient"], "basis": e["basis"], "intent": e["intent"],
                         "time_source": e["time_source"], "segment": e["segment"]["index"],
                         "audio_samples": [e["segment"]["start_sample"], e["segment"]["end_sample"]],
                         "added_by_reviewer": e["added_by_reviewer"], "accepted_suggestion": e["accepted_suggestion"],
                         "carry_over": e["carry_over"],
                         "evidence_utterances": [x["utterance_id"] for x in e["evidence"]]}
    res["extension"][0]["valueString"] = _canonical(record)
    return res


def patient_bundle(view: dict, patient: str, lexicon, device: str) -> dict:
    p = next((x for x in view["patients"] if x["patient"] == patient), None)
    if p is None:
        raise KeyError(patient)
    sid = view["session_id"]
    entries = p["entries"]
    utt_ids = {e["segment"]["utterance_id"] for e in entries} | {x["utterance_id"] for e in entries for x in e["evidence"]}
    found = p.get("findings", [])
    utt_ids |= {f["utterance_id"] for f in found}
    comms = [_communication(sid, s["utterance_id"], s["transcript"], s["start_time"])
             for s in view["segments"] if s["utterance_id"] in utt_ids]
    bundle = {"resourceType": "Bundle", "type": "collection",
              "identifier": {"system": "urn:jatayu:incident", "value": f"{sid}#{patient}"},
              "timestamp": view["started_at"], "meta": _meta(device),
              "entry": [{"resource": _resource_for(sid, e, lexicon)} for e in sorted(entries, key=lambda e: e["time"] or "")]
              + [{"resource": handover.finding_resource(f, _subject(sid, patient))} for f in found]  # round 26
              + [{"resource": c} for c in comms]}
    n_added, n_accepted = sum(e["added_by_reviewer"] for e in entries), sum(bool(e["accepted_suggestion"]) for e in entries)
    bundle["meta"]["tag"] += [{"system": "urn:jatayu:origin", "code": "from-recording", "display": str(len(entries) - n_added - n_accepted)},
                              {"system": "urn:jatayu:origin", "code": "accepted-suggestion", "display": str(n_accepted)},
                              {"system": "urn:jatayu:origin", "code": "added-by-reviewer", "display": str(n_added)}]
    validate_bundle(bundle)
    # round 26: the ATMIST handover, built from the validated bundle only, then added to it
    h = handover.build(bundle, view["started_at"], [x for x in view.get("not_given", []) if x["patient"] == patient])
    bundle["entry"].append({"resource": handover.composition(h, _subject(sid, patient), view["started_at"])})
    validate_bundle(bundle)
    return bundle


def handover_of(bundle: dict) -> dict:
    """The handover a patient bundle carries (its Composition)."""
    comp = next(e["resource"] for e in bundle["entry"] if e["resource"]["resourceType"] == "Composition")
    return json.loads(comp["extension"][0]["valueString"])


def counts(view: dict) -> dict:
    """Entries counted separately: those the system heard, those whose drug the reviewer took from a suggestion (round 22), and
    those the reviewer added at review."""
    every = [*[e for p in view["patients"] for e in p["entries"]], *view["unassigned"]]
    live = [e for e in every if e["status"] != "rejected"]
    added, accepted = sum(e["added_by_reviewer"] for e in live), sum(bool(e["accepted_suggestion"]) for e in live)
    return {"from_recording": len(live) - added - accepted, "accepted_suggestion": accepted, "added_by_reviewer": added}


def blocked(entries: list[dict]) -> list[dict]:
    from jatayu.required import describe

    return [{"entry_id": e["entry"]["id"], "fields": e["missing_required"],
             "message": f"enter or mark unknown: {describe(e['missing_required'])}"} for e in entries if e["missing_required"]]


def patient_pdf(view: dict, patient: str, bundle: dict, rows, verify, device: str) -> bytes:
    from jatayu.output.pdf import render_note

    n_unassigned = len(view["unassigned"])
    own = next(x for x in view["patients"] if x["patient"] == patient)["entries"]
    n_added = sum(e["added_by_reviewer"] and e["status"] != "rejected" for e in own)
    n_accepted = sum(bool(e["accepted_suggestion"]) and e["status"] != "rejected" for e in own)
    label = f"Unidentified patient {patient[1:]} · hands-free session"
    if n_accepted:
        label += f" · {n_accepted} drug name{'' if n_accepted == 1 else 's'} ACCEPTED FROM A SUGGESTION (the system heard another word)"
    if n_added:
        label += f" · {n_added} entr{'y' if n_added == 1 else 'ies'} ADDED BY REVIEWER (not heard by the system)"
    if n_unassigned:
        label += f" · {n_unassigned} unassigned entr{'y' if n_unassigned == 1 else 'ies'} not in this record (see timeline)"
    inc = {"id": f"{view['session_id']}#{patient}", "label": label, "started_at": view["started_at"], "device": device}
    return render_note(inc, bundle, rows, verify, handover=handover.as_text(handover_of(bundle)))


def timeline_pdf(view: dict, verify, device: str) -> bytes:
    """Every entry of the incident in time order, with its patient, basis, intent and review status."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    from jatayu.config import DISCLAIMER

    ss = getSampleStyleSheet()
    body, small = ss["BodyText"], ss["BodyText"].clone("small", fontSize=7, leading=8.5)
    all_entries = [*[e for p in view["patients"] for e in p["entries"]], *view["unassigned"]]
    all_entries.sort(key=lambda e: e["time"] or "")

    def t(s):
        return datetime.fromisoformat(s).strftime("%H:%M:%S") if s else "—"

    head = ["TIME", "PATIENT", "ENTRY", "INTENT", "STATUS", "WARNINGS"]
    rows = [[Paragraph(f"<b>{h}</b>", small) for h in head]]
    for e in all_entries:
        x = e["entry"]
        if x["kind"] == "medication":
            unit = x["dose_unit"]["value"] or ""
            dose = "" if x["dose_value"]["value"] is None else f" {x['dose_value']['value']:g} {unit}"
            what = f"{x['drug']['value'] or 'drug unknown'}{dose} {x['route']['value'] or ''}"
        else:
            what = x["procedure"]["value"] or "procedure"
        ago = e["info"]["named_s_ago"]
        who = (f"{e['patient']} ({e['basis'].replace('_', '-')}{f', named {ago:.0f} s earlier' if ago is not None else ''})"
               if e["patient"] else "<b>UNASSIGNED</b>")
        status = "CONFIRMED" if e["status"] == "confirmed" else "REJECTED" if e["status"] == "rejected" else "UNCONFIRMED"
        rows.append([Paragraph(f"{t(e['time'])}<br/>{e['time_source'].replace('_', ' ')}", small), Paragraph(who, small),
                     Paragraph(escape(what) + (f"<br/>+{len(e['evidence'])} repeat(s) merged" if e["evidence"] else ""), small),
                     Paragraph(e["intent"].upper(), small), Paragraph(f"<b>{status}</b>", small),
                     Paragraph(", ".join(sorted(set(e["attention"])) + (["ADDED BY REVIEWER"] if e["added_by_reviewer"] else [])
                                         + ([escape(f"ACCEPTED SUGGESTION (heard “{e['accepted_suggestion']['heard']}”)")] if e["accepted_suggestion"] else []))
                               or "—", small)])
    table = Table(rows, colWidths=[20 * mm, 24 * mm, 52 * mm, 18 * mm, 22 * mm, 38 * mm], repeatRows=1)
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c8c4bd")),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#efece6"))]))
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=14 * mm,
                            bottomMargin=16 * mm, title=f"Scribe108 incident timeline {view['session_id'][:8]}",
                            author="Scribe108")
    story = [Paragraph("<b>Scribe108 · incident timeline (hands-free session)</b>", ss["Title"]),
             Paragraph(f"Session {view['session_id']} · started {escape(view['started_at'])} · device {escape(device)} · "
                       f"{len(view['patients'])} patient(s) · {len(view['unassigned'])} unassigned · "
                       f"{counts(view)['from_recording']} entries from the recording, {counts(view)['accepted_suggestion']} "
                       f"with a drug accepted from a suggestion, {counts(view)['added_by_reviewer']} added by the reviewer · "
                       f"carry-over window {view['settings']['carry_over_s']:g} s", body),
             Paragraph("Every entry is UNCONFIRMED until a reviewer confirms it. Unassigned entries belong to no "
                       "patient record until a reviewer assigns them.", body), Spacer(1, 4 * mm), table,
             Spacer(1, 4 * mm), Paragraph(f"Chain verified: {verify.ok} ({verify.checked} rows). {escape(DISCLAIMER)}", small)]
    doc.build(story)
    return buf.getvalue()
