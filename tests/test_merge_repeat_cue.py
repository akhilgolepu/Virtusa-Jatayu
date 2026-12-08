"""Round 24: "another", "again", "second", "repeat" or "more" between two equal doses: two doses, never joined."""
import pytest

from test_merge_garbled_name import dup
from test_new_person import run
from test_session_engine import _stream, entries, make, send, start, wav_bytes

FIRST = "Patient one, adrenaline 1 mg IV given."


@pytest.mark.parametrize("again", [
    "Another adrenaline 1 mg IV given.", "Adrenaline 1 mg IV given again.", "Second dose of adrenaline 1 mg IV given.", "Repeat adrenaline 1 mg IV.",
    "One more adrenaline 1 mg IV given.", "Patient one, second adrenaline 1 mg IV given.", "Repeated adrenaline 1 mg IV."])
def test_a_second_dose_is_kept_and_flagged(tmp_path, again):
    v, got = run(tmp_path, [FIRST, again])
    assert [x[0] for x in got] == ["epinephrine", "epinephrine"] and len(dup(v)) == 1


def test_the_cue_may_stand_in_a_sentence_between(tmp_path):
    v, got = run(tmp_path, [FIRST, "Still no pulse, he needs another dose.", "Adrenaline 1 mg IV given."])
    assert len(got) == 2 and len(dup(v)) == 1


def test_both_doses_in_one_segment(tmp_path):
    for i, text in enumerate([f"{FIRST} Another adrenaline 1 mg IV given.", "Patient one, adrenaline 1 mg IV given, then another adrenaline 1 mg IV given."]):
        v, got = run(tmp_path / str(i), [text])
        assert len(got) == 2 and len(dup(v)) == 1, text


def test_the_confirmation_of_the_second_dose_joins_the_second_dose(tmp_path):
    v, got = run(tmp_path, [FIRST, "Give another adrenaline 1 mg IV.", "Adrenaline 1 mg IV given."])
    assert len(got) == 2 and {e["segment"]["transcript"]: len(e["evidence"]) for e in entries(v)} == {FIRST: 0, "Give another adrenaline 1 mg IV.": 1}


def test_nobody_named(tmp_path):
    v, got = run(tmp_path, ["Adrenaline 1 mg IV given.", "Another adrenaline 1 mg IV given."])
    assert len(got) == 2 and len(dup(v)) == 1


@pytest.mark.parametrize("between", ["Patient one again.", "Say again?", "Hold this for a second.", "The address is wrong."])
def test_words_that_are_no_second_dose(tmp_path, between):
    v, got = run(tmp_path, ["Patient one, give adrenaline 1 mg IV.", between, "Adrenaline 1 mg IV given."])
    assert len(got) == 1 and dup(v) == []


def test_a_restart_between_the_two(tmp_path):
    """The words in between are read back from the record after a crash."""
    texts = [FIRST, "He needs another dose.", "Adrenaline 1 mg IV given."]
    x = _stream(3)
    cut = len(x) * 2 // 3 + 16000
    _, c, _ = make(tmp_path, texts)
    sid = start(c)
    send(c, sid, 0, wav_bytes(x[:cut]))
    _, c, _ = make(tmp_path, texts)
    send(c, sid, 1, wav_bytes(x[cut:]))
    c.post(f"/api/sessions/{sid}/end")
    v = c.get(f"/api/sessions/{sid}").json()
    assert len(entries(v)) == 2 and len(dup(v)) == 1
