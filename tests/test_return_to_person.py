"""Round 22, part D1: orders for somebody who was described and never numbered."""
import pytest

from test_new_person import TAG, run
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
