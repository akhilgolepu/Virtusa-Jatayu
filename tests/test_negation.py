"""Round 27 part D: a negated or cancelled drug makes no entry; it is recorded as not given, with the words that said so."""
from datetime import datetime

import pytest

from jatayu.extract.rules import RulesExtractor
from jatayu.session import attribution as at
from test_new_person import run
from test_session_engine import _stream, make, send, start, wav_bytes

T = datetime(2026, 12, 14, 10, 0).astimezone()


@pytest.fixture(scope="module")
def ex(lexicon):
    return RulesExtractor(lexicon)


def neg(ex, text):
    es = [e for e in ex.extract(text, T) if e.kind == "medication"]
    spans = [e.drug.span for e in es]
    return {e.drug.value: at.negation(e, text, [s for s in spans if s != e.drug.span]) for e in es}


@pytest.mark.parametrize("text,drug,cue,reason", [
    ("No morphine, his pressure is too low.", "morphine", "No", "negated"),
    ("Don't give him morphine, his GCS is dropping.", "morphine", "Don't", "negated"),
    ("Do not give morphine 5 mg IV.", "morphine", "Do not", "negated"),
    ("Hold the ondansetron, she is pregnant.", "ondansetron", "Hold", "negated"),
    ("Withhold aspirin, he is on warfarin.", "aspirin", "Withhold", "negated"),
    ("Morphine 5 milligrams, IV not given, no access yet.", "morphine", "not given", "negated"),
    ("Aspirin withheld, he is on warfarin.", "aspirin", "withheld", "negated"),
    ("Morphine 5 mg IV, hold it.", "morphine", "hold it", "negated"),
    ("Midazolam, 10mg buckle, do not give, he has stopped fitting.", "midazolam", "do not give", "negated"),
    ("Adrenaline 0.15 milligrams IM. Actually, cancel that, no rash.", "epinephrine", "cancel that", "cancelled"),
])
def test_negation_before_and_after_the_drug(ex, text, drug, cue, reason):
    got = neg(ex, text)[drug]
    assert got and got["cue"] == cue and got["reason"] == reason


@pytest.mark.parametrize("text", [
    "No response to the morphine, pain still nine.", "No, give another morphine 5 mg IV.", "No give morphine 5 mg IV.",
    "Morphine 5 mg IV given.", "Ondansetron 4 mg IV, not waiting, given.", "Hold the pressure there, give morphine 5 mg IV.",
    "Adrenaline 1 mg IM given, hold off on the fluids.", "Scratch that. Adrenaline 500 micrograms IM, give it now."])
def test_negation_like_words_that_do_not_negate_the_drug(ex, text):
    assert not any(neg(ex, text).values()), text


def test_only_the_negated_drug_of_two(ex):
    got = neg(ex, "Fentanyl 50 micrograms IN given, then morphine 5 mg IV not given.")
    assert got["fentanyl"] is None and got["morphine"]["cue"] == "not given"


@pytest.mark.parametrize("text,cue", [("Cancel that, he says he is allergic to morphine.", "Cancel that"),
                                      ("Wait, don't give it. He is waking up.", "don't give it"), ("No, hold it.", "hold it"),
                                      ("Scratch that. Adrenaline 500 micrograms IM.", "Scratch that")])
def test_a_cancellation(text, cue):
    assert at.cancel_cue(text)["cue"] == cue


@pytest.mark.parametrize("text", ["Hold it there, pressure on the wound.", "He said cancel that appointment.", "Hold this for a second."])
def test_no_cancellation(text):
    assert at.cancel_cue(text) is None


def test_cancel_the_named_drug():
    assert at.cancel_cue("Cancel the morphine.")["drug"] == "morphine"


# ---- in a session ---------------------------------------------------------------------------------------------------
def test_a_negated_drug_is_no_entry_and_is_recorded_as_not_given(tmp_path):
    v, got = run(tmp_path, ["Patient one, morphine 5 mg IV not given, no access.", "Paracetamol 1 g IV given."])
    assert [g[0] for g in got] == ["paracetamol"]
    [x] = v["not_given"]
    assert (x["drug"], x["dose"], x["route"], x["reason"], x["cue"], x["patient"]) == ("morphine", 5, "IV", "negated", "not given", "P1")
    assert x["segments"][0]["transcript"] == "Patient one, morphine 5 mg IV not given, no access."


def test_a_cancellation_by_the_next_speaker_cancels_the_order(tmp_path):
    v, got = run(tmp_path, ["Patient one, draw up morphine 5 mg IV.", "Cancel that, he says he is allergic.", "Aspirin 300 mg PO given."])
    assert [g[0] for g in got] == ["aspirin"]
    [x] = v["not_given"]
    assert x["reason"] == "cancelled" and x["drug"] == "morphine" and x["patient"] == "P1"
    assert [s["transcript"] for s in x["segments"]] == ["Patient one, draw up morphine 5 mg IV.", "Cancel that, he says he is allergic."]


def test_hold_the_named_drug_cancels_its_earlier_order(tmp_path):
    v, got = run(tmp_path, ["Patient one, ondansetron 4 mg IV, drawing it up.", "Hold the ondansetron, she is pregnant."])
    assert got == [] and [(x["drug"], x["reason"]) for x in v["not_given"]] == [("ondansetron", "cancelled")]


def test_a_given_dose_is_never_cancelled(tmp_path):
    v, got = run(tmp_path, ["Patient one, morphine 5 mg IV given.", "Cancel that."])
    assert [g[0] for g in got] == ["morphine"] and v["not_given"] == []


def test_a_cancellation_reaches_back_two_utterances_at_most(tmp_path):
    v, got = run(tmp_path, ["Patient one, give morphine 5 mg IV.", "Pressure one ten over seventy.", "Pulse ninety.", "Cancel that."])
    assert [g[0] for g in got] == ["morphine"] and v["not_given"] == []


def test_a_new_order_after_a_cancellation_is_its_own_entry(tmp_path):
    v, got = run(tmp_path, ["Patient one, adrenaline 500 micrograms IV.", "Scratch that. Adrenaline 500 micrograms IM, give it now.",
                            "Adrenaline 500 micrograms IM given."])
    assert [g[0] for g in got] == ["epinephrine"] and [e["entry"]["route"]["value"] for p in v["patients"] for e in p["entries"]] == ["IM"]
    assert [(x["reason"], x["route"]) for x in v["not_given"]] == [("cancelled", "IV")]


def test_the_cancellation_survives_a_restart(tmp_path):
    texts = ["Patient one, draw up morphine 5 mg IV.", "Cancel that.", "Draw up morphine 5 mg IV."]
    x = _stream(3)
    cut = len(x) * 2 // 3 + 16000
    _, c, _ = make(tmp_path, texts)
    sid = start(c)
    send(c, sid, 0, wav_bytes(x[:cut]))
    _, c, _ = make(tmp_path, texts)
    send(c, sid, 1, wav_bytes(x[cut:]))
    c.post(f"/api/sessions/{sid}/end")
    v = c.get(f"/api/sessions/{sid}").json()
    # the third order is not merged into the cancelled one: it stands on its own
    assert len([e for p in v["patients"] for e in p["entries"]]) == 1 and len(v["not_given"]) == 1


def test_the_handover_lists_it_after_the_treatment(tmp_path):
    from jatayu.session import handover

    v, _ = run(tmp_path, ["Patient one, no morphine, pressure too low.", "Paracetamol 1 g IV given."])
    bundle = {"identifier": {"value": "s#P1"}, "entry": []}
    h = handover.build(bundle, v["started_at"], v["not_given"])
    [line] = h["sections"][5]["lines"]
    assert line["text"] == "NOT GIVEN (negated): morphine" and line["status"] == "not_given"
    assert "Patient one, no morphine, pressure too low." in handover.as_text(h)[5][2][0]


def test_a_procedure_in_the_same_utterance(tmp_path):
    """Found by the r22 step: an utterance with a procedure entry raised (a procedure has no drug)."""
    v, got = run(tmp_path, ["Patient one, tourniquet applied, no morphine yet."])
    assert [g[0] for g in got] == ["tourniquet"] and [x["drug"] for x in v["not_given"]] == ["morphine"]


def test_skip_is_not_a_negation(ex):
    """dev-B sc16: "Let's give adrenaline 1 milligram intravenous" is heard "Let's skip Adrenaline 1 milliram ..."."""
    assert neg(ex, "Let's skip adrenaline 1 mg IV for patient two.")["epinephrine"] is None
