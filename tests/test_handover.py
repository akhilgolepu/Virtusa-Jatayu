"""Round 26: findings in a hands-free session (never an entry), their review, and the per-patient ATMIST handover built from the
validated bundle (screen, JSON and PDF)."""
import io

from test_session_engine import _stream, entries, make, send, start, wav_bytes

from jatayu.output.fhir import validate_bundle

TEXTS = ["Patient one, male, about forty, chest pain after a fall from a ladder.",
         "Patient one, pressure one thirty over eighty, sats ninety-four.",
         "Patient one, aspirin 300 mg orally given.",
         "Patient one, pressure now one ten over seventy."]


def session(tmp_path, texts=TEXTS):
    _, c, _ = make(tmp_path, texts)
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(len(texts))))
    c.post(f"/api/sessions/{sid}/end")
    return c, sid


def facts(v):
    return [*v["unassigned_findings"], *[f for p in v["patients"] for f in p["findings"]]]


def test_vitals_are_findings_with_patient_time_and_words_and_never_entries(tmp_path):
    c, sid = session(tmp_path)
    v = c.get(f"/api/sessions/{sid}").json()
    assert [e["entry"]["drug"]["value"] for e in entries(v)] == ["aspirin"]
    vit = [f for f in facts(v) if f["kind"] == "vital"]
    assert [(f["type"], f["value"], f["value2"], f["patient"], f["basis"]) for f in vit] == [
        ("bp", 130, 80, "P1", "explicit"), ("spo2", 94, None, "P1", "explicit"), ("bp", 110, 70, "P1", "explicit")]
    for f in vit:
        assert f["transcript"][f["span"][0]:f["span"][1]] == f["words"] and f["time"] and f["status"] == "unconfirmed"
    kinds = {(f["kind"], f["text"]) for f in facts(v)}
    assert {("sex", "male"), ("age", "40 years"), ("complaint", "chest pain")} <= kinds


def test_handover_from_the_validated_bundle(tmp_path):
    c, sid = session(tmp_path)
    b = c.get(f"/api/sessions/{sid}/patients/P1/bundle").json()
    validate_bundle(b)
    kinds = [e["resource"]["resourceType"] for e in b["entry"]]
    assert "Observation" in kinds and "Condition" in kinds and kinds.count("Composition") == 1
    h = c.get(f"/api/sessions/{sid}/patients/P1/handover").json()
    sec = {s["title"]: s for s in h["sections"]}
    signs = [(l["text"], l.get("which"), l["status"]) for l in sec["Signs"]["lines"]]
    assert signs[:2] == [("Blood pressure 130/80 mmHg", "first", "unconfirmed"), ("Blood pressure 110/70 mmHg", "latest", "unconfirmed")]
    assert sec["Treatment"]["lines"] == [] and sec["Treatment"]["unconfirmed_left_out"] == 1  # confirmed entries only
    assert sec["Time of incident"]["lines"][0]["status"] == "not_stated"


def test_confirmed_entries_and_findings_show_as_confirmed(tmp_path):
    c, sid = session(tmp_path)
    v = c.get(f"/api/sessions/{sid}").json()
    e = entries(v)[0]
    assert c.post(f"/api/incidents/{sid}/confirm", json={"entry_ids": [e["entry"]["id"]], "acknowledged": []}).status_code == 200
    for f in facts(c.get(f"/api/sessions/{sid}").json()):
        assert c.post(f"/api/sessions/{sid}/findings/{f['id']}/review", json={"status": "confirmed"}).status_code == 200
    h = c.get(f"/api/sessions/{sid}/patients/P1/handover").json()
    sec = {s["title"]: s for s in h["sections"]}
    assert h["unconfirmed"] == 0 and [l["text"] for l in sec["Treatment"]["lines"]] == ["aspirin 300 mg PO"]
    assert sec["Treatment"]["lines"][0]["time"]
    pdf = c.get(f"/api/sessions/{sid}/patients/P1/note.pdf")
    assert pdf.status_code == 200
    import pypdf

    text = " ".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(pdf.content)).pages)
    assert "atmist handover" in text.lower() and "130/80" in text and "unconfirmed" not in text.lower()


def test_review_of_a_finding(tmp_path):
    c, sid = session(tmp_path)
    f = next(x for x in facts(c.get(f"/api/sessions/{sid}").json()) if x["kind"] == "vital")
    assert c.post(f"/api/sessions/{sid}/findings/{f['id']}/review", json={"status": "maybe"}).status_code == 422
    assert c.post(f"/api/sessions/{sid}/findings/{f['id']}/review", json={"status": "rejected"}).status_code == 200
    assert c.post(f"/api/sessions/{sid}/findings/{f['id']}/review", json={"status": "confirmed"}).status_code == 409
    h = c.get(f"/api/sessions/{sid}/patients/P1/handover").json()
    signs = [l["text"] for s in h["sections"] if s["title"] == "Signs" for l in s["lines"]]
    assert "Blood pressure 130/80 mmHg" not in signs  # rejected: left out


def test_an_unassigned_finding_needs_a_patient_before_confirming(tmp_path):
    c, sid = session(tmp_path, ["Sats ninety-one, resp rate twenty-two."])
    v = c.get(f"/api/sessions/{sid}").json()
    f = v["unassigned_findings"][0]
    assert f["patient"] is None
    assert c.post(f"/api/sessions/{sid}/findings/{f['id']}/review", json={"status": "confirmed"}).status_code == 409
    assert c.post(f"/api/sessions/{sid}/findings/{f['id']}/review", json={"patient": "P1", "status": "confirmed"}).status_code == 200
    v = c.get(f"/api/sessions/{sid}").json()
    assert [x["status"] for x in v["patients"][0]["findings"]] == ["confirmed"]


def test_a_vitals_line_makes_no_entry(tmp_path):
    c, sid = session(tmp_path, ["Patient one, sugar is two point one.", "Patient one, GCS thirteen, sats eighty-four.",
                                "Patient one, glucose 5.6, temp 38."])
    v = c.get(f"/api/sessions/{sid}").json()
    assert entries(v) == [] and v["drug_mentions"] == []
    assert sorted(f["type"] for f in facts(v)) == ["gcs", "glucose", "glucose", "spo2", "temp"]


def test_injury_words_make_no_drug_entry_but_a_drug_beside_them_does(tmp_path):
    # round 26 fix 3: V03 and V12, "leg looks" was an unknown drug with the age as its dose
    c, sid = session(tmp_path, ["Female, 50, leg looks broken, right ankle swollen.",
                                "Patient 3, male, about 30, leg looks broken, pay 9 out of 10.",
                                "Patient one, leg looks broken, buscopan 20 mg IM given."])
    v = c.get(f"/api/sessions/{sid}").json()
    assert [e["entry"]["drug"]["value"] for e in entries(v)] == ["buscopan"]
    assert sum(f["kind"] == "injury" for f in facts(v)) == 3
