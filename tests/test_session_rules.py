"""Round 16: patient attribution, intent, closed-loop merge precedence and time flags (pure functions)."""
from datetime import datetime, timedelta

import pytest

from jatayu.extract.rules import RulesExtractor
from jatayu.session import attribution as at

T0 = datetime(2026, 12, 4, 10, 0).astimezone()


@pytest.fixture(scope="module")
def rules(lexicon):
    return RulesExtractor(lexicon)


def _one(rules, text, t=T0):
    entries = rules.extract(text, t)
    assert entries, text
    return entries[0]


def _attr(rules, text, prior=(), t=T0, seg=0, window=60):
    e = _one(rules, text, t)
    return at.attribute(e, text, at.find_mentions(text, seg, t), list(prior), t, window)


# ---- patients -------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("text,patient", [
    ("patient one, adrenaline 1 mg IM", "P1"), ("patient 2 aspirin 300 mg PO", "P2"),
    ("patient number three gets aspirin 300 mg PO", "P3"), ("second patient aspirin 300 mg PO", "P2"),
    ("patient A aspirin 300 mg PO", "P1"), ("patient B aspirin 300 mg PO", "P2"),
])
def test_explicit_tag_before_entry(rules, text, patient):
    a = _attr(rules, text)
    assert (a.patient, a.basis) == (patient, "explicit")


def test_tag_after_entry_with_for(rules):
    a = _attr(rules, "aspirin 300 mg PO for patient two")
    assert (a.patient, a.basis) == ("P2", "explicit")


def test_tag_far_after_entry_is_not_used(rules):
    a = _attr(rules, "aspirin 300 mg PO and then later we will talk about patient two")
    assert a.patient is None and a.basis == "unassigned"


def test_lowercase_a_is_not_an_alias(rules):
    assert at.find_mentions("the patient a bit pale", 0, T0) == []
    assert [m.patient for m in at.find_mentions("patient A is pale", 0, T0)] == ["P1"]


def test_latest_tag_before_entry_wins(rules):
    a = _attr(rules, "patient one is stable. patient two aspirin 300 mg PO")
    assert a.patient == "P2"


def test_carry_over_within_window(rules):
    prior = [at.Mention("P1", 0, 0, 11, T0 - timedelta(seconds=59))]
    a = _attr(rules, "aspirin 300 mg PO", prior, seg=1)
    assert (a.patient, a.basis) == ("P1", "carry_over")


def test_carry_over_expires_to_unassigned_never_guessed(rules):
    prior = [at.Mention("P1", 0, 0, 11, T0 - timedelta(seconds=61))]
    a = _attr(rules, "aspirin 300 mg PO", prior, seg=1)
    assert (a.patient, a.basis) == (None, "unassigned")
    assert [f.code for f in a.flags] == ["patient_unassigned"]


def test_a_new_tag_resets_carry_over(rules):
    prior = [at.Mention("P1", 0, 0, 11, T0 - timedelta(seconds=30)), at.Mention("P2", 1, 0, 11, T0 - timedelta(seconds=5))]
    assert _attr(rules, "aspirin 300 mg PO", prior, seg=2).patient == "P2"


def test_both_patients_is_unassigned(rules):
    prior = [at.Mention("P1", 0, 0, 11, T0 - timedelta(seconds=5))]
    a = _attr(rules, "both patients get aspirin 300 mg PO", prior, seg=1)
    assert a.patient is None and [f.code for f in a.flags] == ["patient_unclear"]


def test_no_patient_ever_named_is_unassigned(rules):
    assert _attr(rules, "aspirin 300 mg PO").basis == "unassigned"


def test_custom_window(rules):
    prior = [at.Mention("P1", 0, 0, 11, T0 - timedelta(seconds=30))]
    assert _attr(rules, "aspirin 300 mg PO", prior, seg=1, window=20).patient is None


# ---- intent ---------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("text,intent", [
    ("give aspirin 300 mg PO", "ordered"), ("draw up adrenaline 1 mg IM", "ordered"),
    ("aspirin 300 mg PO given", "given"), ("pushed adrenaline 1 mg IV", "given"),
    ("administered aspirin 300 mg PO", "given"), ("aspirin 300 mg PO", "unclear"),
])
def test_intent_from_cue_words(rules, text, intent):
    got, flags = at.intent(_one(rules, text), text)
    assert got == intent
    assert [f.code for f in flags] == (["intent_unclear"] if intent == "unclear" else [])


def test_cue_in_another_sentence_does_not_count(rules):
    text = "we gave it earlier. aspirin 300 mg PO"
    assert at.intent(_one(rules, text), text)[0] == "unclear"


def test_merged_intent():
    assert at.merged_intent(["ordered", "given"]) == "given"
    assert at.merged_intent(["ordered", "unclear"]) == "ordered"
    assert at.merged_intent(["unclear"]) == "unclear"


# ---- merge precedence -----------------------------------------------------------------------------------------------
KEY = ("aspirin", 300.0, "mg", "PO")


def _prior(patient, t, basis="explicit", seg=0):
    return at.Prior("e1", patient, basis, KEY, t, seg, 10)


def test_same_patient_within_window_merges():
    d = at.merge_decision(KEY, "P1", "explicit", 1, 5, T0 + timedelta(seconds=10), [_prior("P1", T0)], [])
    assert d == ("merge", "e1")


def test_outside_merge_window_is_a_new_entry():
    assert at.merge_decision(KEY, "P1", "explicit", 1, 5, T0 + timedelta(seconds=21), [_prior("P1", T0)], []) is None


def test_different_key_never_merges_but_is_flagged():
    assert at.merge_decision(("aspirin", 150.0, "mg", "PO"), "P1", "explicit", 1, 5, T0 + timedelta(seconds=5),
                             [_prior("P1", T0)], []) == ("duplicate", "e1")


def test_explicit_other_patient_is_a_separate_entry():
    m = [at.Mention("P2", 1, 0, 11, T0 + timedelta(seconds=5))]
    assert at.merge_decision(KEY, "P2", "explicit", 1, 20, T0 + timedelta(seconds=5), [_prior("P1", T0)], m) is None


def test_other_patient_named_between_and_carried_over_is_possible_duplicate():
    """20 s vs 60 s precedence: P2 named between the two; the later one is P2 only by carry-over -> both kept, flagged."""
    m = [at.Mention("P2", 1, 0, 11, T0 + timedelta(seconds=8))]
    d = at.merge_decision(KEY, "P2", "carry_over", 2, 5, T0 + timedelta(seconds=15), [_prior("P1", T0)], m)
    assert d == ("duplicate", "e1")


def test_unassigned_either_side_is_possible_duplicate():
    assert at.merge_decision(KEY, None, "unassigned", 1, 5, T0 + timedelta(seconds=5), [_prior("P1", T0)], []) \
        == ("duplicate", "e1")
    assert at.merge_decision(KEY, "P1", "explicit", 1, 5, T0 + timedelta(seconds=5), [_prior(None, T0, "unassigned")],
                             []) == ("duplicate", "e1")


def test_same_patient_named_again_between_still_merges():
    m = [at.Mention("P1", 1, 0, 11, T0 + timedelta(seconds=5))]
    assert at.merge_decision(KEY, "P1", "explicit", 1, 20, T0 + timedelta(seconds=5), [_prior("P1", T0)], m) \
        == ("merge", "e1")


# ---- time -----------------------------------------------------------------------------------------------------------
def test_spoken_time_far_from_recording_clock_is_flagged(rules):
    e = _one(rules, "aspirin 300 mg PO at 07:00", T0)  # 3 h before the segment
    assert [f.code for f in at.time_flags(e, T0)] == ["time_mismatch"]


def test_no_spoken_time_no_time_flag(rules):
    assert at.time_flags(_one(rules, "aspirin 300 mg PO", T0), T0) == []


@pytest.mark.parametrize("text", ["aspirin 300 mg PO at 0930", "aspirin 300 mg PO at eight o'clock",
                                  "aspirin 300 mg PO 0930 hours", "aspirin 300 mg PO at half past nine"])
def test_unread_spoken_time_is_flagged_not_silently_replaced(rules, text):
    assert [f.code for f in at.time_flags(_one(rules, text, T0), T0, text)] == ["time_unclear"]


def test_a_dose_after_at_is_not_a_time(rules):
    text = "adrenaline running at 1000 mcg"
    assert at._UNREAD_TIME.search(text) is None


def test_a_repeated_procedure_merges_and_a_different_detail_does_not(rules):
    first, again = _one(rules, "start CPR"), _one(rules, "CPR started")
    assert at.merge_key(first, "start CPR") == at.merge_key(again, "CPR started") == ("procedure", "cpr", None, "")
    a, b = "tourniquet applied to the left leg", "tourniquet applied to the right leg"
    assert at.merge_key(_one(rules, a), a) != at.merge_key(_one(rules, b), b)


@pytest.mark.parametrize("text", ["patient to, aspirin 300 mg PO", "patient tool aspirin 300 mg PO"])
def test_an_unreadable_tag_is_never_guessed_and_stops_carry_over(rules, text):
    prior = [at.Mention("P1", 0, 0, 11, T0 - timedelta(seconds=5))]
    a = _attr(rules, text, prior, seg=1)
    assert a.patient is None and [f.code for f in a.flags] == ["patient_unclear"]
    unread = prior + at.find_mentions(text, 1, T0)
    assert _attr(rules, "aspirin 300 mg PO", unread, seg=2).patient is None


def test_the_patient_to_hospital_is_not_a_tag():
    assert at.find_mentions("take the patient to the hospital", 0, T0) == []


def test_a_repeat_that_did_not_read_the_route_still_merges_when_the_dose_agrees():
    d = at.merge_decision(("aspirin", 300.0, "mg", None), "P1", "carry_over", 1, 5, T0 + timedelta(seconds=5),
                          [_prior("P1", T0)], [])
    assert d == ("merge", "e1")  # round 17: an unread field does not contradict; dose agrees


def test_same_drug_with_only_the_drug_in_common_is_flagged_not_merged():
    d = at.merge_decision(("aspirin", None, None, None), "P1", "carry_over", 1, 5, T0 + timedelta(seconds=5),
                          [_prior("P1", T0)], [])
    assert d == ("duplicate", "e1")


def test_a_conflicting_dose_or_route_is_never_merged():
    for key in (("aspirin", 150.0, "mg", None), ("aspirin", 300.0, "mg", "IV")):
        d = at.merge_decision(key, "P1", "carry_over", 1, 5, T0 + timedelta(seconds=5), [_prior("P1", T0)], [])
        assert d == ("duplicate", "e1")


def test_same_order_rule():
    assert at.same_order(("a", 1.0, "mg", "IV"), ("a", 1.0, "mg", None))
    assert at.same_order(("a", None, None, "IM"), ("a", 5.0, "mg", "IM"))
    assert not at.same_order(("a", 1.0, "mg", "IV"), ("a", 1.0, "mg", "IM"))
    assert not at.same_order(("a", None, None, None), ("a", 1.0, "mg", "IV"))


def test_same_drug_explicitly_for_another_patient_is_not_flagged():
    m = [at.Mention("P2", 1, 0, 11, T0 + timedelta(seconds=5))]
    assert at.merge_decision(("aspirin", 150.0, "mg", "PO"), "P2", "explicit", 1, 20, T0 + timedelta(seconds=5),
                             [_prior("P1", T0)], m) is None


def test_different_drug_is_not_a_duplicate():
    assert at.merge_decision(("morphine", 5.0, "mg", "IV"), "P1", "explicit", 1, 5, T0 + timedelta(seconds=5),
                             [_prior("P1", T0)], []) is None


def test_an_unreadable_tag_after_the_entry_leaves_it_unassigned(rules):
    a = _attr(rules, "aspirin 300 mg PO for patient to", [at.Mention("P1", 0, 0, 11, T0 - timedelta(seconds=5))], seg=1)
    assert a.patient is None and [f.code for f in a.flags] == ["patient_unclear"]
