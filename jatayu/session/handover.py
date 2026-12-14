"""Per-patient ATMIST handover (round 26): read-only, built from the patient's validated FHIR-lite bundle.

  A  Age and sex            the latest age and sex said for the patient
  T  Time of incident       a spoken time of incident is not read yet: "not stated", with the time the recording started
  M  Mechanism              as said ("fell from a ladder", "wasp sting")
  I  Injuries               injuries with body site, and the complaint, as said
  S  Signs                  per vital: the first and the latest reading, with their times
  T  Treatment              confirmed entries only, with their times (how many unconfirmed ones are left out is said)

Every finding is read from the words as heard and stays "unconfirmed" until a reviewer confirms it; each line of the
handover says whether it is confirmed. Rejected findings and rejected entries are left out.

The findings go into the bundle as resources of their own: vitals, age, sex and mechanism as Observation (LOINC code for
a vital; free text otherwise), complaint and injury as Condition (free text, no code). The handover is then built from
the bundle alone, so the screen, the JSON and the PDF cannot disagree, and it is added to the bundle as a Composition."""
from __future__ import annotations

import json
from datetime import datetime
from xml.sax.saxutils import escape

from jatayu.extract.findings import LABEL, VITALS
from jatayu.output.fhir import _canonical

LOINC = "http://loinc.org"
# LOINC codes of the vital signs (the systolic and diastolic components of a blood pressure have their own)
VITAL_CODE = {"hr": ("8867-4", "Heart rate"), "bp": ("85354-9", "Blood pressure panel"),
              "rr": ("9279-1", "Respiratory rate"), "spo2": ("59408-5", "Oxygen saturation by pulse oximetry"),
              "temp": ("8310-5", "Body temperature"), "gcs": ("9269-2", "Glasgow coma score total"),
              "pain": ("72514-3", "Pain severity 0-10 verbal numeric rating")}
GLUCOSE_CODE = {"mmol/L": ("15074-8", "Glucose [Moles/volume] in Blood"), "mg/dL": ("2339-0", "Glucose [Mass/volume] in Blood")}
BP_PART = (("8480-6", "Systolic blood pressure"), ("8462-4", "Diastolic blood pressure"))
OBS_STATUS = {"unconfirmed": "preliminary", "confirmed": "final", "rejected": "entered-in-error"}
SECTIONS = (("A", "Age and sex"), ("T", "Time of incident"), ("M", "Mechanism"), ("I", "Injuries"), ("S", "Signs"),
            ("T", "Treatment"))


def _prov(f: dict) -> list[dict]:
    record = {"finding_id": f["id"], "kind": f["kind"], "type": f["type"], "words": f["words"], "span": f["span"],
              "utterance_id": f["utterance_id"], "segment": f["segment"],
              "audio_samples": [f.get("start_sample"), f.get("end_sample")], "review_status": f["status"],
              "patient": f["patient"], "basis": f["basis"], "warnings": f["warnings"], "flags": f["flags"],
              "display": f["display"], "unit_source": f.get("unit_source"), "time_source": "recording_clock"}
    return [{"url": "urn:jatayu:provenance", "valueString": _canonical(record)}]


def _qty(value: float, unit: str | None) -> dict:
    q = {"value": value}
    if unit:
        q["unit"] = unit
    return q


def finding_resource(f: dict, subject: dict) -> dict:
    """One finding as an Observation (vital, age, sex, mechanism) or a Condition (complaint, injury)."""
    if f["kind"] in ("complaint", "injury"):
        res = {"resourceType": "Condition", "subject": subject,
               "category": [{"text": "injury" if f["kind"] == "injury" else "chief complaint"}],
               "verificationStatus": {"text": "entered-in-error" if f["status"] == "rejected" else f["status"]},
               "code": {"text": f["text"] or f["words"]}, "recordedDate": f["time"]}
        if f.get("site"):
            res["bodySite"] = [{"text": f["site"]}]
        res["extension"] = _prov(f)
        return res
    res = {"resourceType": "Observation", "status": OBS_STATUS[f["status"]], "subject": subject,
           "effectiveDateTime": f["time"]}
    if f["kind"] == "vital":
        res["category"] = [{"text": "vital-signs"}]
        code = GLUCOSE_CODE.get(f["unit"]) if f["type"] == "glucose" else VITAL_CODE.get(f["type"])
        res["code"] = {"text": LABEL[f["type"]], **({"coding": [{"system": LOINC, "code": code[0], "display": code[1]}]} if code else {})}
        if f["type"] == "bp" and f.get("value2") is not None:
            res["component"] = [{"code": {"text": name, "coding": [{"system": LOINC, "code": c, "display": name}]},
                                 "valueQuantity": _qty(v, f["unit"])}
                                for (c, name), v in zip(BP_PART, (f["value"], f["value2"]))]
        else:
            res["valueQuantity"] = _qty(f["value"], f["unit"])
    else:
        res["category"] = [{"text": "handover"}]
        res["code"] = {"text": {"age": "Age", "sex": "Sex", "mechanism": "Mechanism of injury"}[f["kind"]]}
        res["valueString"] = f["text"] or f["words"]
    res["extension"] = _prov(f)
    return res


def _p(r: dict) -> dict:
    return json.loads(r["extension"][0]["valueString"])


def _line(text: str, time: str | None, status: str, words: str | None = None, warnings: list[str] | None = None) -> dict:
    return {"text": text, "time": time, "status": status, "words": words, "warnings": warnings or []}


def build(bundle: dict, started_at: str, not_given: list[dict] | tuple = ()) -> dict:
    """The ATMIST handover of one patient, from the resources of the patient's bundle only; and (round 27) the drugs said as not
    given or cancelled, each after the treatment list with the words that said so (they are never entries, never treatment)."""
    res = [e["resource"] for e in bundle["entry"]]
    found = [r for r in res if r["resourceType"] in ("Observation", "Condition") and _p(r).get("finding_id")]
    live = [r for r in found if _p(r)["review_status"] != "rejected"]
    live.sort(key=lambda r: r.get("effectiveDateTime") or r.get("recordedDate") or "")

    def of(kind):
        return [r for r in live if _p(r)["kind"] == kind]

    def when(r):
        return r.get("effectiveDateTime") or r.get("recordedDate")

    def line(r, text=None):
        p = _p(r)
        return _line(text or p["display"], when(r), p["review_status"], p["words"], [w["message"] for w in p["warnings"]])

    a = []
    if of("age"):
        a.append(line(of("age")[-1], f"Age: {of('age')[-1]['valueString']}"))
    if of("sex"):
        a.append(line(of("sex")[-1], f"Sex: {of('sex')[-1]['valueString']}"))
    t = [_line(f"Not stated. The recording started at {_hm(started_at)} (not the time of the incident).", None, "not_stated")]
    m = [line(r, r["valueString"]) for r in of("mechanism")]
    i = [line(r, f"{r['code']['text']}" + (f" (site: {r['bodySite'][0]['text']})" if r.get("bodySite") else ""))
         for r in of("injury")]
    i += [line(r, f"Complaint: {r['code']['text']}") for r in of("complaint")]
    s = []
    for v in VITALS:
        rs = [r for r in of("vital") if _p(r)["type"] == v]
        if not rs:
            continue
        first, last = rs[0], rs[-1]
        s.append({**line(first), "which": "first" if len(rs) > 1 else "only"})
        if len(rs) > 1:
            s.append({**line(last), "which": "latest"})
    clinical = [r for r in res if r["resourceType"] in ("MedicationAdministration", "Procedure")]
    treat, left_out = [], 0
    for r in sorted(clinical, key=lambda r: r.get("effectiveDateTime") or r.get("performedDateTime") or ""):
        p = _p(r)
        if p.get("review_status") == "rejected" or r["status"] == "entered-in-error":
            continue
        if p.get("review_status") != "confirmed":
            left_out += 1
            continue
        intent = (p.get("session") or {}).get("intent")
        treat.append(_line(_treatment_text(r) + (" (ordered, not stated as given)" if intent == "ordered" else "")
                           + (" (NOT GIVEN)" if r["status"] == "not-done" else ""),
                           r.get("effectiveDateTime") or r.get("performedDateTime"), "confirmed"))
    for x in not_given:
        what = " ".join(str(v) for v in (x["drug"], f"{x['dose']:g}" if x.get("dose") is not None else None, x.get("unit"), x.get("route")) if v)
        treat.append(_line(f"NOT GIVEN ({x['reason']}): {what}", x["time"], "not_given",
                           " / ".join(sg["transcript"] for sg in x["segments"] if sg.get("transcript"))))
    sections = [{"letter": letter, "title": title, "lines": lines}
                for (letter, title), lines in zip(SECTIONS, (a, t, m, i, s, treat))]
    sections[5]["unconfirmed_left_out"] = left_out
    return {"patient": bundle["identifier"]["value"].split("#")[-1], "sections": sections,
            "unconfirmed": sum(1 for r in live if _p(r)["review_status"] != "confirmed"),
            "note": "Read from the words as heard; every line marked unconfirmed is not checked by a reviewer. "
                    "Treatment lists confirmed entries only."}


def _treatment_text(r: dict) -> str:
    if r["resourceType"] == "Procedure":
        return r["code"]["text"]
    d = r.get("dosage", {})
    dose = d.get("dose", {})
    parts = [r["medicationCodeableConcept"]["text"]]
    if "value" in dose:
        parts.append(f"{dose['value']:g}{(' ' + dose['unit']) if dose.get('unit') else ''}")
    if d.get("route"):
        parts.append(d["route"]["text"])
    return " ".join(parts)


def _hm(iso: str | None) -> str:
    return datetime.fromisoformat(iso).strftime("%H:%M:%S") if iso else "—"


def as_text(h: dict) -> list[tuple[str, str, list[str]]]:
    """(letter, title, lines as plain text) for the PDF and the Composition."""
    out = []
    for sec in h["sections"]:
        lines = []
        for ln in sec["lines"]:
            mark = "" if ln["status"] in ("confirmed", "not_stated") else " [said as not given]" if ln["status"] == "not_given" \
                else " [unconfirmed]"
            said = f" (\u201c{ln['words']}\u201d)" if ln["status"] == "not_given" and ln.get("words") else ""
            which = f" ({ln['which']})" if ln.get("which") in ("first", "latest") else ""
            at = f"{_hm(ln['time'])} " if ln["time"] else ""
            warn = f" CHECK: {'; '.join(ln['warnings'])}" if ln["warnings"] else ""
            lines.append(f"{at}{ln['text']}{which}{mark}{said}{warn}")
        if sec.get("unconfirmed_left_out"):
            n = sec["unconfirmed_left_out"]
            lines.append(f"{n} entr{'y' if n == 1 else 'ies'} not listed: [unconfirmed] (confirm in review)")
        out.append((sec["letter"], sec["title"], lines or ["Not stated."]))
    return out


def composition(h: dict, subject: dict, date: str) -> dict:
    sections = []
    for letter, title, lines in as_text(h):
        div = '<div xmlns="http://www.w3.org/1999/xhtml">' + "".join(f"<p>{escape(x)}</p>" for x in lines) + "</div>"
        sections.append({"title": f"{letter} · {title}", "code": {"text": letter},
                         "text": {"status": "generated", "div": div}})
    return {"resourceType": "Composition", "status": "final" if h["unconfirmed"] == 0 else "preliminary",
            "type": {"text": "ATMIST handover"}, "subject": subject, "date": date,
            "author": [{"display": "Scribe108 (built from this bundle; not a person)"}], "title": "ATMIST handover",
            "section": sections, "extension": [{"url": "urn:jatayu:handover", "valueString": _canonical(h)}]}
