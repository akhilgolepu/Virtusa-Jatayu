"""Round 20, part C2: one confirm for every carried-over entry, only when the session has exactly one patient."""
import json

import pytest

from jatayu.session import policy
from test_session_engine import _confirm, _stream, entries, make, send, start, wav_bytes

ONE = ["patient one, adrenaline 0.5 mg IM given", "gave aspirin 300 mg PO", "gave ondansetron 4 mg IV", "x", "y"]


def _session(tmp_path, texts, end=True):
    app, c, _ = make(tmp_path, texts)
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(3)))
    if end:
        c.post(f"/api/sessions/{sid}/end")
    return app, c, sid


def _view(c, sid):
    return c.get(f"/api/sessions/{sid}").json()


@pytest.mark.parametrize("texts,who", [
    (["patient one fell", "give aspirin", "back to patient 1", None], "P1"),
    (["Patient two, chest pain", "his wife says he was fine this morning"], "P2"),
    (["Patient one is a girl, about six."], "P1"),  # "one" is the tag's own number
    (["give aspirin"], None),  # nobody was named
    (["patient one fell", "patient two is breathing"], None),
    (["patient one fell", "Patient treat, sulfate"], None),  # a tag that could not be read
    (["patient one fell", "patient to aspirin"], None),
    (["patient one, driver, neck pain", "The passenger is bleeding from the scalp."], None),  # blind v2, C1
    (["patient one fell", "for the boy, fentanyl"], None),
    (["patient one fell", "one woman with a head wound"], None),
    (["patient one fell", "now the other one"], None),
    (["patient one fell", "Her husband has collapsed."], None),  # round 21
    (["patient one fell", "two patients here"], None),
    (["patient one fell", "three walking wounded"], None)])
def test_only_patient(texts, who):
    assert policy.only_patient(texts) == who


def test_one_confirm_settles_the_patient_of_every_carried_over_entry_and_is_in_the_audit_chain(tmp_path):
    app, c, sid = _session(tmp_path, ONE)
    v = _view(c, sid)
    carried = [e for e in entries(v) if e["basis"] == "carry_over"]
    assert len(carried) == 2 and v["one_patient"]["patient"] == "P1" and set(v["one_patient"]["entry_ids"]) == {e["entry"]["id"] for e in carried}
    assert _confirm(c, sid, carried[0]).status_code == 409  # nothing is confirmed by the offer itself
    r = c.post(f"/api/sessions/{sid}/one_patient", json=v["one_patient"])
    assert r.status_code == 200 and len(r.json()["seqs"]) == 2
    v = _view(c, sid)
    assert v["one_patient"] is None and {e["basis"] for e in entries(v)} == {"explicit", "reviewer"} and {e["patient"] for e in entries(v)} == {"P1"}
    assert all(e["status"] not in ("confirmed", "rejected") for e in entries(v))  # the patient is settled, the entries are still to be confirmed
    audit = app.state.session_engine.audit
    rows = [json.loads(x.payload_json) for x in audit.rows(sid)]
    assert [x["one_confirm_for"] for x in rows if x.get("type") == "assign_patient"] == [2, 2] and audit.verify().ok
    e = next(x for x in entries(v) if x["entry"]["drug"]["value"] == "aspirin")
    assert _confirm(c, sid, e, [f["code"] for f in e["flags"] if f["severity"] == "high"]).status_code == 200


@pytest.mark.parametrize("second", ["patient two, aspirin 300 mg PO given", "the passenger, gave aspirin 300 mg PO", "Patient treat, aspirin 300 mg PO given"])
def test_two_or_more_patients_keep_the_confirm_per_entry(tmp_path, second):
    _, c, sid = _session(tmp_path, [ONE[0], second, ONE[2], "x", "y"])
    v = _view(c, sid)
    assert v["one_patient"] is None
    ids = [e["entry"]["id"] for e in entries(v)]
    assert c.post(f"/api/sessions/{sid}/one_patient", json={"patient": "P1", "entry_ids": ids}).status_code == 409
    assert all(e["basis"] != "reviewer" for e in entries(_view(c, sid)))


def test_it_is_not_offered_before_the_session_has_been_read_to_the_end(tmp_path):
    _, c, sid = _session(tmp_path, ONE, end=False)
    assert _view(c, sid)["one_patient"] is None


def test_the_offer_is_gone_when_the_reviewer_puts_an_entry_on_somebody_else_and_a_stale_offer_writes_nothing(tmp_path):
    _, c, sid = _session(tmp_path, ONE)
    offer = _view(c, sid)["one_patient"]
    assert c.post(f"/api/sessions/{sid}/one_patient", json={**offer, "entry_ids": offer["entry_ids"][:1]}).status_code == 409
    assert c.post(f"/api/sessions/{sid}/one_patient", json={**offer, "patient": "P2"}).status_code == 409
    c.post(f"/api/sessions/{sid}/entries/{offer['entry_ids'][0]}/patient", json={"patient": "P2"})
    assert _view(c, sid)["one_patient"] is None
    assert c.post(f"/api/sessions/{sid}/one_patient", json=offer).status_code == 409


def test_an_unassigned_entry_is_not_part_of_it():
    from jatayu.session.view import one_patient

    def e(i, patient, basis):
        return {"entry": {"id": i}, "patient": patient, "basis": basis, "status": "draft"}

    seg = [{"transcript": "patient one fell"}]
    es = [e("a", "P1", "carry_over"), e("b", "P1", "carry_over"), e("c", None, "unassigned"), e("d", "P1", "explicit")]
    assert one_patient(es, seg, True) == {"patient": "P1", "entry_ids": ["a", "b"]}
    assert one_patient(es[1:], seg, True) is None  # one carried-over entry: the per-entry question is the same work
