"""The review view of a hands-free session (round 16, items 5, 8, 9): one timeline per patient, folded from the chain.

Every entry links to its audio segment (sample range, so the review screen can play it) and the exact transcript it
was read from. Merged repeats are evidence of the entry they were merged into. Reviewer actions (assign a patient, set
the intent, edit, mark unknown, confirm, reject) are appended rows; the view folds them in order.

Effective values:
  patient   the reviewer's assignment, else the one from the transcript (explicit or carry-over), else unassigned;
  intent    the reviewer's choice, else given if any utterance said given, else ordered if any ordered, else unclear;
  time      a spoken time if there is one, else the recording-clock time of the first utterance that said "given",
            else of the entry's own utterance.
Confirm is blocked (session check) while the patient is unassigned or the intent unclear; the required-field gate and
the high-flag ticks apply as everywhere.

Round 22: an entry whose drug is not in the lexicon may carry a `suggestion` (the drug spelt most like the heard word). It is never the value:
the entry changes only when the reviewer takes it, which is its own row in the chain (accept_suggestion).

Round 27: `not_given` lists the drugs said as not given (negated) and the orders cancelled, each with its patient and the
utterances that said so (the order's and the cancellation's). A cancelled entry is in no patient's entries: it is never
treatment, and the handover lists it after the treatment as NOT GIVEN."""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime

from jatayu.audit import AuditLog
from jatayu.incident import ENTRY, incident_state
from jatayu.models import Entry
from jatayu.required import unresolved
from jatayu.session import attribution as at
from jatayu.session import policy

RESOLVED_BY_REVIEW = {"patient": {"patient_unassigned", "patient_unclear", "patient_assumed"}, "intent": {"intent_unclear"}}
DOSE_ALERTS = {"dose_out_of_range", "possible_mg_mcg_confusion"}


def is_session(audit: AuditLog, sid: str) -> bool:
    return any(json.loads(r.payload_json).get("type") == "session_start" for r in audit.rows(sid)[:1])


def session_view(audit: AuditLog, sid: str) -> dict:
    rows = audit.rows(sid)
    state = incident_state(audit, sid)
    start, end, settings_events, chunks, segments, events = None, None, [], [], [], []
    meta: dict[str, dict] = {}
    evidence: dict[str, list[dict]] = defaultdict(list)
    review: dict[str, dict] = defaultdict(dict)
    mentions, drug_mentions, added_from = [], [], set()
    found: list[dict] = []  # round 26: vitals, complaint, mechanism, injuries, age, sex
    found_review: dict[str, dict] = defaultdict(dict)
    not_given: list[dict] = []  # round 27 part D: said as not given (negation), never an entry
    cancels: dict[str, dict] = {}  # round 27 part D: entry id -> the words that cancelled it
    for r in rows:
        p = json.loads(r.payload_json)
        kind = p.get("type")
        if r.event_type == "draft" and p.get("reviewer_added"):  # round 17: an entry the reviewer added at review
            meta[p["reviewer_entry"]["entry_id"]] = p["reviewer_entry"]["meta"]
            if p["reviewer_entry"]["meta"].get("from_mention"):
                added_from.add(p["reviewer_entry"]["meta"]["from_mention"])
            continue
        if r.event_type == "draft" and "session" in p:
            s, utt = p["session"], p["utterance"]
            drug_mentions += s.get("drug_mentions", [])
            not_given += [{**{k: x[k] for k in ("id", "reason", "drug", "raw", "dose", "unit", "route", "cue", "where", "patient",
                                                 "basis", "message")},
                           "entry_id": None, "time": x["start_time"], "utterance_id": utt["id"],
                           "segments": [{k: x[k] for k in ("segment", "start_sample", "end_sample", "start_time", "transcript")}]}
                          for x in s.get("not_given", [])]
            cancels.update({c["entry_id"]: {**c, "utterance_id": utt["id"]} for c in s.get("cancels", [])})
            found += [{**f, "transcript": utt["raw_transcript"], "utterance_id": utt["id"],
                       "start_sample": s["segment"]["start_sample"], "end_sample": s["segment"]["end_sample"]}
                      for f in s.get("findings", [])]
            segments.append({**s["segment"], "utterance_id": utt["id"], "transcript": utt["raw_transcript"],
                             "seq": r.seq, "entry_ids": [e["id"] for e in p["entries"]],
                             "merged_into": [m["into"] for m in p.get("merged", [])]})
            mentions += s.get("mentions", [])
            meta.update(s["entries"])
            for m in p.get("merged", []):
                evidence[m["into"]].append({"utterance_id": utt["id"], "segment": s["segment"]["index"],
                                            "segment_time": m["segment_time"], "intent": m["intent"],
                                            "patient": m["patient"], "basis": m["basis"], "entry": m["entry"]})
        elif r.event_type != "edit":
            continue
        elif kind == "session_start":
            start = p
        elif kind == "session_end":
            end = p
        elif kind == "chunk":
            chunks.append({k: p[k] for k in ("index", "sha256", "samples", "sample_offset", "started_at", "partial")})
        elif kind == "assign_patient":
            review[p["entry_id"]]["patient"] = p["patient"]
        elif kind == "set_intent":
            review[p["entry_id"]]["intent"] = p["intent"]
        elif kind == "finding_review":
            if p.get("patient"):
                found_review[p["finding_id"]]["patient"] = p["patient"]
            if p.get("status"):
                found_review[p["finding_id"]]["status"] = p["status"]
        elif kind == "accept_suggestion":
            review[p["entry_id"]]["accepted"] = {k: p[k] for k in ("heard", "drug", "similarity")}
        elif kind in ("asr_mode", "retention", "review_complete", "audio_deleted", "session_processed"):
            events.append({"seq": r.seq, **p})
    if start is None:
        raise KeyError(sid)
    seg_by_index = {s["index"]: s for s in segments}
    several = policy.more_than_one_patient([s["transcript"] for s in segments])
    entries = []
    for eid, s in state.entries.items():
        m = meta.get(eid)
        if m is None:
            continue
        if eid in cancels and not m.get("added_by_reviewer"):  # cancelled: recorded as not given, linked to both utterances
            c, seg = cancels[eid], seg_by_index.get(m["seg"], {})
            x = s.entry
            not_given.append({"id": eid, "reason": "cancelled", "drug": x.drug.value, "raw": x.drug.raw, "dose": x.dose_value.value,
                              "unit": x.dose_unit.value, "route": x.route.value, "cue": c["cue"], "where": "later",
                              "patient": review.get(eid, {}).get("patient", m["patient"]), "basis": m["basis"], "message": c["message"],
                              "entry_id": eid, "time": m["segment_time"], "utterance_id": s.utterance_id,
                              "segments": [{"segment": seg.get("index", m["seg"]), "start_sample": seg.get("start_sample"),
                                            "end_sample": seg.get("end_sample"), "start_time": seg.get("start_time"),
                                            "transcript": seg.get("transcript")},
                                           {k: c[k] for k in ("segment", "start_sample", "end_sample", "start_time", "transcript")}]})
            continue
        ev = evidence.get(eid, [])
        rv = review.get(eid, {})
        patient = rv.get("patient", m["patient"])
        basis = "reviewer" if "patient" in rv else m["basis"]
        own = {"segment_time": m["segment_time"], "intent": m["intent"], "segment": m["seg"]}
        intent = rv.get("intent") or at.merged_intent([own["intent"]] + [x["intent"] for x in ev])
        stated = s.entry.time.value.isoformat() if s.entry.time is not None and s.entry.time.value else None
        if m["time_source"] == "spoken":
            t, tsrc = stated, "spoken"
        else:
            given = [x for x in [own] + ev if x["intent"] == "given"]
            t, tsrc = (given or [own])[0]["segment_time"], "recording_clock"
        if s.entry.time is not None and s.entry.time.source == "user":
            t, tsrc = stated, "user"
        drop = (RESOLVED_BY_REVIEW["patient"] if "patient" in rv else set()) | \
               (RESOLVED_BY_REVIEW["intent"] if "intent" in rv else set())
        flags = [f.model_dump() for f in s.entry.flags if f.code not in drop]
        seg = seg_by_index.get(m["seg"], {})
        added = bool(m.get("added_by_reviewer"))
        if added:  # linked to the audio time the reviewer gave, with the words said around it
            a = m["audio"]
            near = [x for x in segments if x["start_sample"] < a["end_sample"] and x["end_sample"] > a["start_sample"]]
            seg = {"index": near[0]["index"] if near else -1, "start_sample": a["start_sample"], "end_sample": a["end_sample"],
                   "start_time": a["start_time"], "transcript": " ".join(x["transcript"] for x in near) or None}
        missing = [] if s.status == "rejected" else unresolved(s.entry, s.unknown)
        number_without_unit = "dose_unit" in missing and "dose_value" not in missing and "dose_value" not in s.unknown
        entries.append({
            "entry": s.entry.model_dump(mode="json"), "status": s.status, "history": s.history,
            "unknown": s.unknown, "missing_required": missing,
            "patient": patient, "basis": basis, "intent": intent, "time": t, "time_source": tsrc, "flags": flags,
            "carry_over": m.get("carry_over"), "added_by_reviewer": added,
            # round 22: the nearest lexicon drug, while the drug is an unknown word; and what the reviewer took, while it still is the drug
            "suggestion": m.get("suggestion") if any(f["code"] == "drug_not_in_lexicon" for f in flags) else None,
            "accepted_suggestion": rv["accepted"] if rv.get("accepted") and s.entry.drug.value == rv["accepted"]["drug"] else None,
            "attention": policy.warnings(flags, several, number_without_unit),  # warnings only; the info label is on every entry
            "info": policy.info_label(basis, m.get("carry_over"), intent, missing), "unconfirmed": s.status != "confirmed",
            "segment": {"index": seg.get("index", m["seg"]), "start_sample": seg.get("start_sample"),
                        "end_sample": seg.get("end_sample"), "start_time": seg.get("start_time"),
                        "transcript": seg.get("transcript"), "utterance_id": s.utterance_id},
            "evidence": [{k: x[k] for k in ("utterance_id", "segment", "segment_time", "intent", "patient", "basis")}
                         | {"transcript": seg_by_index.get(x["segment"], {}).get("transcript"),
                            "start_sample": seg_by_index.get(x["segment"], {}).get("start_sample"),
                            "end_sample": seg_by_index.get(x["segment"], {}).get("end_sample")} for x in ev],
        })
    named = sorted({m["patient"] for m in mentions if m["patient"] != at.UNREAD} | {e["patient"] for e in entries if e["patient"]},
                   key=lambda p: int(p[1:]))
    by_patient = {p: [] for p in named}
    unassigned = []
    for e in entries:
        (by_patient[e["patient"]] if e["patient"] else unassigned).append(e)
    order = lambda e: (e["status"] in ("confirmed", "rejected"), not e["attention"], e["time"] or "")  # noqa: E731
    for lst in [*by_patient.values(), unassigned]:
        lst.sort(key=order)
    finished = end is not None and any(e.get("type") == "session_processed" for e in events)
    facts = [fold_finding(f, found_review.get(f["id"], {}), several) for f in found]
    for f in facts:
        if f["patient"] and f["patient"] not in by_patient:
            by_patient[f["patient"]] = []
    named = sorted(by_patient, key=lambda p: int(p[1:]))
    retention = start["settings"]["retention"]
    for e in events:
        if e.get("type") == "retention":
            retention = e["retention"]
    return {"session_id": sid, "started_at": start["started_at"], "ended": end is not None,
            "settings": {**start["settings"], "retention": retention}, "consent": start.get("consent"),
            "chunks": chunks, "segments": segments, "events": events,
            "patients": [{"patient": p, "label": f"Unidentified patient {p[1:]}", "entries": by_patient[p],
                          "findings": [f for f in facts if f["patient"] == p]} for p in named],
            "unassigned": unassigned, "unassigned_findings": [f for f in facts if not f["patient"]], "one_patient": one_patient(entries, segments, finished),
            "drug_mentions": [{**d, "handled": d["id"] in added_from} for d in drug_mentions],
            "not_given": sorted(not_given, key=lambda x: x["time"] or ""),
            "audio_deleted": any(e.get("type") == "audio_deleted" for e in events),
            "review_complete": any(e.get("type") == "review_complete" for e in events)}


def fold_finding(f: dict, rv: dict, several: bool = False) -> dict:
    """Round 26: a finding as reviewed. Patient: the reviewer's, else the one read from the words. Status: confirmed or
    rejected by the reviewer, else unconfirmed. attention: the warnings (patient, as for an entry; and the vital's own)."""
    patient = rv.get("patient", f["patient"])
    flags = [x for x in f["flags"] if not ("patient" in rv and x["code"] in RESOLVED_BY_REVIEW["patient"])]
    return {**f, "patient": patient, "basis": "reviewer" if "patient" in rv else f["basis"], "flags": flags,
            "status": rv.get("status", "unconfirmed"),
            "attention": policy.warnings(flags, several) + [w["code"] for w in f.get("warnings", [])]}


def one_patient(entries: list[dict], segments: list[dict], finished: bool) -> dict | None:
    """Round 20: one confirm for every carried-over entry, offered only when the whole session has been read, exactly one patient
    was named, nothing said points to another (policy.only_patient) and the reviewer has not put an entry on anybody else.
    Unassigned entries are not part of it: the system never had a patient for them, so the reviewer assigns each one."""
    who = policy.only_patient([s["transcript"] for s in segments]) if finished else None
    if who is None or any(e["patient"] not in (None, who) for e in entries):
        return None
    ids = [e["entry"]["id"] for e in entries if e["basis"] == "carry_over" and e["status"] not in ("confirmed", "rejected")]
    return {"patient": who, "entry_ids": ids} if len(ids) > 1 else None


def confirm_blockers(view: dict, entry_ids: list[str]) -> list[dict]:
    out = []
    for e in [*[x for p in view["patients"] for x in p["entries"]], *view["unassigned"]]:
        if e["entry"]["id"] not in entry_ids:
            continue
        if e["patient"] is None:
            out.append({"entry_id": e["entry"]["id"], "code": "patient_unassigned",
                        "message": "assign a patient before confirming (never assigned automatically)"})
        if e["basis"] == "carry_over":  # nobody was named for this entry: the reviewer confirms the patient
            out.append({"entry_id": e["entry"]["id"], "code": "patient_assumed",
                        "message": "confirm the patient (it was assumed from the last patient named)"})
        if e["intent"] == "unclear":
            out.append({"entry_id": e["entry"]["id"], "code": "intent_unclear",
                        "message": "set whether it was ordered or given before confirming"})
    return out


def entry_for_output(e: dict) -> Entry:
    """The entry as exported: its effective time (a recording-clock time of the 'given' utterance, if merged)."""
    entry = ENTRY.validate_python(e["entry"])
    if e["time"] and entry.time is not None and e["time_source"] == "recording_clock":
        t = datetime.fromisoformat(e["time"])
        entry = entry.model_copy(update={"time": entry.time.model_copy(update={"value": t})})
    return entry


def alerts(view: dict) -> list[dict]:
    """The optional silent on-screen alert: dangerous-dose flags only, when the session enabled it (off by default)."""
    if not view["settings"].get("silent_dose_alert"):
        return []
    out = []
    for e in [*[x for p in view["patients"] for x in p["entries"]], *view["unassigned"]]:
        codes = [f["code"] for f in e["flags"] if f["code"] in DOSE_ALERTS]
        if codes:
            out.append({"entry_id": e["entry"]["id"], "patient": e["patient"], "codes": codes,
                        "drug": (e["entry"].get("drug") or {}).get("value")})
    return out
