"""Round 24: a patient's name that was misheard between two equal doses is a reason not to join them (devb-sc03)."""
import pytest

from jatayu.session import policy
from test_new_person import run
from test_session_engine import entries

P3, DONE = "Patient 3, ketamine 50 mg IM given.", "Ketamine 50 mg IM administered."


def dup(v):
    return [e for e in entries(v) if "possible_duplicate" in e["attention"]]


@pytest.mark.parametrize("between", ["Patient once says his chest hurts.", "Patient when says his chest hurts.", "Patient treatise complaining of left pain."])
def test_a_misheard_name_between_keeps_both_doses(tmp_path, between):
    v, got = run(tmp_path, [P3, between, DONE])
    assert [x[0] for x in got] == ["ketamine", "ketamine"] and len(dup(v)) == 1


def test_also_when_it_opens_the_second_sentence_itself(tmp_path):
    v, got = run(tmp_path, [P3, f"Patient once, {DONE.lower()}"])
    assert len(got) == 2 and len(dup(v)) == 1


@pytest.mark.parametrize("texts", [
    ["Patient 1, ketamine 50 mg IM.", "Patient once says his chest hurts.", DONE],  # a misheard "patient one" after patient one: nobody else
    [P3, "The patient is in pain.", DONE], [P3, "Patient is stable.", DONE], [P3, "Patient looks pale.", DONE],
    [P3, "Patient once says his chest hurts.", "Patient 3, ketamine 50 mg IM given."]])  # named again: certain
def test_what_still_merges(tmp_path, texts):
    v, got = run(tmp_path, texts)
    assert len(got) == 1 and dup(v) == []


@pytest.mark.parametrize("text, patient, other", [
    ("Patient once says his chest hurts.", "P3", True), ("Patient once says his chest hurts.", "P1", False), ("Patient treat.", "P1", True),
    ("Patient one is awake.", "P3", False), ("patient needs more light", "P3", False), ("", "P3", False)])  # a name that was read is the mentions' work
def test_may_name_another(text, patient, other):
    assert policy.may_name_another(text, patient) is other
