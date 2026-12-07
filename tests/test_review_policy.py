"""Round 19, part A: the info label is on every entry; a warning only where the entry needs a look."""
import pytest

from jatayu.session import policy
from test_round17 import _run
from test_session_engine import _confirm, _stream, entries, make, send, start, wav_bytes


def _flag(code, severity="medium"):
    return {"code": code, "severity": severity, "field": None, "message": ""}


@pytest.mark.parametrize("text,unread", [
    ("Patient treat, sulfate", True), ("Haitian tube, paracetamol", True), ("Now patient too.", True),
    ("Patient once been applied to the right arm", False), ("patient one, adrenaline 1 mg", False), ("Back to patient 1.", False),
    ("the patient needs morphine", False), ("this patient has had enough", False), ("patient is breathing", False), ("", False)])
def test_unread_tag(text, unread):
    assert policy.unread_tag(text) is unread


def test_more_than_one_patient():
    assert not policy.more_than_one_patient(["patient one fell", "give aspirin", "patient 1 again", None])
    assert policy.more_than_one_patient(["patient one fell", "patient two is breathing"])
    assert policy.more_than_one_patient(["patient one fell", "Patient treat, sulfate"])  # perhaps patient three


def test_intent_and_missing_values_are_never_warnings_and_safety_flags_always_are():
    assert policy.warnings([_flag("intent_unclear"), _flag("field_missing", "high")], True) == []
    for code, sev in [("dose_out_of_range", "high"), ("drug_not_in_lexicon", "high"), ("sound_alike_drug", "high"), ("possible_duplicate", "medium")]:
        assert policy.warnings([_flag(code, sev)], False) == [code]
    assert policy.warnings([_flag("time_not_stated", "low")], True) == []


@pytest.mark.parametrize("code", ["patient_unassigned", "patient_unclear", "low_asr_confidence", "route_uncertain"])
def test_round_20_information_is_no_warning_and_does_not_hide_one(code):
    assert policy.warnings([_flag(code)], True) == []
    assert policy.warnings([_flag(code), _flag("drug_not_in_lexicon", "high")], True) == ["drug_not_in_lexicon"]


def test_an_unassigned_entry_is_no_warning_but_cannot_be_confirmed(tmp_path):
    _, c, _ = make(tmp_path, ["aspirin 300 mg PO given", "x", "y", "z", "w"])
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(1)))
    c.post(f"/api/sessions/{sid}/end")
    v = c.get(f"/api/sessions/{sid}").json()
    (e,) = v["unassigned"]
    assert e["attention"] == [] and "patient_unassigned" in [f["code"] for f in e["flags"]]  # the message stays on the card
    r = _confirm(c, sid, e)
    assert r.status_code == 409 and [b["code"] for b in r.json()["detail"]["session"]] == ["patient_unassigned"]


def test_a_number_without_a_unit_is_a_warning():
    assert policy.warnings([_flag("field_missing", "high")], False, True) == ["dose_without_unit"]


def test_a_carried_over_patient_warns_only_if_there_may_be_another():
    assert policy.warnings([_flag("patient_assumed")], True) == ["patient_assumed"]
    assert policy.warnings([_flag("patient_assumed")], False) == []


def test_one_patient_session_has_no_carry_over_warning_but_the_label_and_the_confirm_gate_stay(tmp_path):
    _, c, _ = make(tmp_path, ["patient one, adrenaline 0.5 mg IM given", "x", "give aspirin 300 mg PO", "y", "z"])
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(3)))
    c.post(f"/api/sessions/{sid}/end")
    v = c.get(f"/api/sessions/{sid}").json()
    aspirin = next(e for e in entries(v) if e["entry"]["drug"]["value"] == "aspirin")
    assert aspirin["basis"] == "carry_over" and "patient_assumed" not in aspirin["attention"]
    assert aspirin["info"]["basis"] == "carry_over" and aspirin["info"]["named_s_ago"] > 0 and aspirin["info"]["intent"] == "ordered"
    r = _confirm(c, sid, aspirin)
    assert r.status_code == 409 and r.json()["detail"]["session"][0]["code"] == "patient_assumed"


def test_every_entry_has_an_info_label(tmp_path):
    c, sid, _ = _run(tmp_path)
    es = entries(c.get(f"/api/sessions/{sid}").json())
    assert es and all(set(e["info"]) == {"basis", "named_s_ago", "intent", "not_stated"} for e in es)
    assert c.get(f"/api/sessions/{sid}/timeline.pdf").status_code == 200


def test_the_number_of_a_patient_is_never_a_dose(tmp_path):
    _, c, _ = make(tmp_path, ["Patient 1, ondansetron for milligrams that we've given.", "patient two, adrenaline 1 mg IM given", "x", "y", "z"])
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(2)))
    c.post(f"/api/sessions/{sid}/end")
    by = {e["entry"]["drug"]["value"]: e for e in entries(c.get(f"/api/sessions/{sid}").json())}
    assert by["ondansetron"]["entry"]["dose_value"]["value"] is None and by["ondansetron"]["patient"] == "P1"
    assert by["epinephrine"]["entry"]["dose_value"]["value"] == 1.0 and by["epinephrine"]["patient"] == "P2"


def _naloxone(tmp_path, texts):
    _, c, _ = make(tmp_path, [*texts, "x", "y", "z"][:5])
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(3)))
    c.post(f"/api/sessions/{sid}/end")
    return [e for e in entries(c.get(f"/api/sessions/{sid}").json()) if (e["entry"].get("drug") or {}).get("value") == "naloxone"]


def test_a_repeated_order_merges_when_nobody_was_ever_named_and_stays_unassigned(tmp_path):
    (e,) = _naloxone(tmp_path, ["naloxone 2 mg intranasal", "naloxone 2 mg intranasal given"])
    assert e["patient"] is None and len(e["evidence"]) == 1 and e["intent"] == "given"


@pytest.mark.parametrize("first", ["both patients, naloxone 2 mg intranasal", "Patient treat, naloxone 2 mg intranasal",
                                   "naloxone 2 mg intranasal for the other patient"])
def test_it_does_not_merge_when_there_may_be_another_patient(tmp_path, first):
    es = _naloxone(tmp_path, [first, "naloxone 2 mg intranasal given"])
    assert len(es) == 2 and any("possible_duplicate" in e["attention"] for e in es)


def test_a_different_dose_never_merges(tmp_path):
    assert len(_naloxone(tmp_path, ["naloxone 2 mg intranasal", "naloxone 0.4 mg IV given"])) == 2
