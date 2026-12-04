"""Required-field confirm gate (round 13, authorised and built in round 15).

An entry cannot be confirmed, and the incident cannot be exported (JSON bundle or PDF), while a required field is empty
("not stated") unless the responder marks that field "unknown". The mark is its own audit event. A tick on the
field_missing flag alone no longer confirms. Round 12 recorded these as xfail(strict); they are now plain tests."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from jatayu.api import create_app
from jatayu.output.fhir import clinical, provenance


def _client(tmp_path):
    return TestClient(create_app(db_path=tmp_path / "j.sqlite", audio_dir=tmp_path / "a", recordings_dir=tmp_path / "r"))


def _entry(c, inc, text):
    [e] = c.post("/api/utterances", data={"incident_id": inc, "text": text}).json()["entries"]
    return e


def _confirm(c, inc, e, ack):
    return c.post(f"/api/incidents/{inc}/confirm", json={"entry_ids": [e["id"]], "acknowledged": ack})


def _unknown(c, inc, e, fields):
    return c.post(f"/api/incidents/{inc}/entries/{e['id']}/unknown", json={"fields": fields})


def _new(c):
    return c.post("/api/incidents", json={}).json()["id"]


# ---- a dose with no unit ----------------------------------------------------------------------------------------
def test_required_dose_without_unit_cannot_be_confirmed_by_a_tick_alone(tmp_path):
    c = _client(tmp_path)
    inc = _new(c)
    e = _entry(c, inc, "gave aspirin 300 PO")
    r = _confirm(c, inc, e, ["field_missing"])
    assert r.status_code == 409 and r.json()["detail"]["missing_required"][0]["fields"] == ["dose_unit"]


def test_marking_the_unit_unknown_is_logged_and_then_the_tick_confirms(tmp_path):
    c = _client(tmp_path)
    inc = _new(c)
    e = _entry(c, inc, "gave aspirin 300 PO")
    assert _unknown(c, inc, e, ["dose_unit"]).status_code == 200
    rows = c.get("/api/audit", params={"incident_id": inc}).json()
    marks = [json.loads(r["payload_json"]) for r in rows if '"mark_unknown"' in r["payload_json"]]
    assert marks == [{"type": "mark_unknown", "entry_id": e["id"], "fields": ["dose_unit"]}]  # the choice is in the chain
    assert _confirm(c, inc, e, []).status_code == 409  # the high field_missing flag still needs its tick
    assert _confirm(c, inc, e, ["field_missing"]).status_code == 200
    [s] = c.get(f"/api/incidents/{inc}").json()["entries"]
    assert s["status"] == "confirmed" and s["unknown"] == ["dose_unit"] and s["missing_required"] == []
    assert c.get("/api/audit/verify").json()["ok"]


def test_a_value_entered_later_replaces_unknown(tmp_path):
    c = _client(tmp_path)
    inc = _new(c)
    e = _entry(c, inc, "gave aspirin 300 PO")
    _unknown(c, inc, e, ["dose_unit"])
    r = c.post(f"/api/incidents/{inc}/entries/{e['id']}/edit",
               json={"entry": {**e, "dose_unit": {**e["dose_unit"], "value": "mg"}}})
    assert r.status_code == 200
    [s] = c.get(f"/api/incidents/{inc}").json()["entries"]
    assert s["unknown"] == [] and s["missing_required"] == []


# ---- an entry with no drug ---------------------------------------------------------------------------------------
def _drugless(c, inc):
    e = _entry(c, inc, "gave ondansetron 4 mg IV")
    edited = c.post(f"/api/incidents/{inc}/entries/{e['id']}/edit",
                    json={"entry": {**e, "drug": {**e["drug"], "value": None}}})
    assert edited.status_code == 200
    return edited.json()["entry"]


def test_required_entry_with_no_drug_cannot_be_confirmed(tmp_path):
    c = _client(tmp_path)
    inc = _new(c)
    r = _confirm(c, inc, _drugless(c, inc), [])
    assert r.status_code == 409 and r.json()["detail"]["missing_required"][0]["fields"] == ["drug"]


def test_a_drug_marked_unknown_confirms_and_exports_as_unknown(tmp_path):
    c = _client(tmp_path)
    inc = _new(c)
    e = _drugless(c, inc)
    assert c.get(f"/api/incidents/{inc}/bundle").status_code == 409
    assert _unknown(c, inc, e, ["drug"]).status_code == 200
    assert _confirm(c, inc, e, []).status_code == 200
    [res] = clinical(c.get(f"/api/incidents/{inc}/bundle").json())
    assert res["medicationCodeableConcept"] == {"text": "unknown (marked by responder)"}
    assert provenance(res)["unknown_fields"] == ["drug"]
    pdf = c.get(f"/api/incidents/{inc}/note.pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


# ---- export ------------------------------------------------------------------------------------------------------
def test_export_is_blocked_until_every_empty_required_field_is_entered_or_marked(tmp_path):
    c = _client(tmp_path)
    inc = _new(c)
    e = _entry(c, inc, "gave aspirin 300 PO")
    for path in ("bundle", "note.pdf"):
        r = c.get(f"/api/incidents/{inc}/{path}")
        assert r.status_code == 409 and r.json()["detail"]["missing_required"][0]["entry_id"] == e["id"]
    _unknown(c, inc, e, ["dose_unit"])
    [res] = clinical(c.get(f"/api/incidents/{inc}/bundle").json())
    assert provenance(res)["unknown_fields"] == ["dose_unit"] and res["dosage"]["dose"]["value"] == 300
    assert c.get(f"/api/incidents/{inc}/note.pdf").status_code == 200


def test_a_rejected_entry_does_not_block_export(tmp_path):
    c = _client(tmp_path)
    inc = _new(c)
    e = _entry(c, inc, "gave aspirin 300 PO")
    c.post(f"/api/incidents/{inc}/entries/{e['id']}/reject", json={"reason": None})
    assert c.get(f"/api/incidents/{inc}/bundle").status_code == 200


def test_complete_entries_need_nothing_extra(tmp_path):
    c = _client(tmp_path)
    inc = _new(c)
    e = _entry(c, inc, "gave ondansetron 4 mg IV")
    assert _confirm(c, inc, e, []).status_code == 200
    assert c.get(f"/api/incidents/{inc}/bundle").status_code == 200


def test_only_empty_markable_fields_can_be_marked_unknown(tmp_path):
    c = _client(tmp_path)
    inc = _new(c)
    e = _entry(c, inc, "gave aspirin 300 PO")
    assert _unknown(c, inc, e, ["dose_value"]).status_code == 422  # it has a value
    assert _unknown(c, inc, e, ["time"]).status_code == 422  # never left blank: edit instead
    assert _unknown(c, inc, e, ["colour"]).status_code == 422
    assert _unknown(c, inc, e, []).status_code == 422
    _unknown(c, inc, e, ["dose_unit"])
    _confirm(c, inc, e, ["field_missing"])
    assert _unknown(c, inc, e, ["dose_unit"]).status_code == 409  # already confirmed


# ---- the UI ------------------------------------------------------------------------------------------------------
def test_the_ui_offers_an_explicit_unknown_and_blocks_confirm_until_resolved():
    root = Path(__file__).resolve().parents[1]
    card = root.joinpath("web/src/components/EntryCard.tsx").read_text()
    assert "Mark unknown" in card and "missing_required" in card
    assert "api.markUnknown" in card
    assert "markUnknown" in root.joinpath("web/src/api.ts").read_text()
    capture = root.joinpath("web/src/screens/Capture.tsx").read_text()
    assert "missing_required" in capture  # the PDF link is replaced by a reason while export is blocked
