"""Round 22, part D1: orders for somebody who was described and never numbered."""
import pytest

from test_new_person import TAG, cues, run
from test_session_engine import _stream, entries, make, send, start, wav_bytes

PASSENGER, AGAIN = "The passenger is bleeding from the scalp.", "Patient one is stable."
ORDER, DONE = "Give morphine five milligrams IV.", "Morphine five milligrams IV given."


def test_an_order_and_its_confirmation_for_the_same_described_person_are_one_entry(tmp_path):
    v, got = run(tmp_path, [TAG, PASSENGER, ORDER, DONE])
    assert got == [("morphine", None, "unassigned")]  # still nobody's until the reviewer says whose
    (e,) = entries(v)
    assert e["intent"] == "given" and "possible_duplicate" not in {f["code"] for f in e["flags"]}


@pytest.mark.parametrize("between", ["The other driver is unconscious.", "Patient one is stable.", "Patient two is stable."])
def test_not_if_somebody_else_came_in_between(tmp_path, between):
    v, got = run(tmp_path, [TAG, PASSENGER, ORDER, between, DONE])
    assert len(got) == 2 and "possible_duplicate" in {f["code"] for e in entries(v) for f in e["flags"]}


def test_not_if_the_dose_differs(tmp_path):
    v, got = run(tmp_path, [TAG, PASSENGER, ORDER, "Morphine ten milligrams IV given."])
    assert len(got) == 2 and "possible_duplicate" in {f["code"] for e in entries(v) for f in e["flags"]}


def test_a_restart_between_the_two_still_merges(tmp_path):
    texts = [TAG, PASSENGER, ORDER, DONE]
    x = _stream(4)
    cut = len(x) * 3 // 4 + 16000
    _, c, _ = make(tmp_path, texts)
    sid = start(c)
    send(c, sid, 0, wav_bytes(x[:cut]))
    _, c, _ = make(tmp_path, texts)
    send(c, sid, 1, wav_bytes(x[cut:]))
    c.post(f"/api/sessions/{sid}/end")
    assert len(entries(c.get(f"/api/sessions/{sid}").json())) == 1


@pytest.mark.parametrize("said, who", [("She needs morphine, five milligrams IV.", "She"), ("Give her five of morphine.", "her"), ("Pressure is low on him.", "him")])
def test_a_pronoun_may_be_the_person_described_before(said, who):
    assert cues(TAG, PASSENGER, AGAIN, said)[3] == [who]
    assert cues(TAG, PASSENGER, f"{AGAIN} {said}")[2] == [who]  # in the same segment as the tag


def test_where_a_pronoun_is_no_cue():
    assert cues(TAG, AGAIN, "She needs morphine.")[2] == []  # nobody else was described
    assert cues(TAG, PASSENGER, "Patient one, she is stable.")[2] == []  # the tag's own sentence says who
    assert cues(TAG, PASSENGER, "Patient two, the passenger.", "She needs morphine.")[3] == []  # the passenger has a number now
    assert cues(TAG, PASSENGER, AGAIN, DONE)[3] == []  # the known limit: R2


def test_the_return_is_not_carried_over_and_the_reviewer_is_told_why(tmp_path):
    v, got = run(tmp_path, [TAG, PASSENGER, AGAIN, "She needs morphine, five milligrams IV.", DONE])
    assert got == [("morphine", None, "unassigned")]
    (f,) = [f for f in entries(v)[0]["flags"] if f["code"] == "patient_unclear"]
    assert '"She" may be patient 1' in f["message"] and "The passenger" in f["message"]
