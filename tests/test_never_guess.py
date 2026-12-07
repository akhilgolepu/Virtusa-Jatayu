"""Round 21, part C: in a hands-free session a drug that does not match the lexicon is recorded as heard, never as the nearest drug."""
from datetime import datetime

import pytest

from jatayu.extract.rules import RulesExtractor
from test_session_engine import _stream, entries, make, send, start, wav_bytes

T0 = datetime(2026, 12, 7, 10, 0).astimezone()


def read(lexicon, text, **kw):
    (e,) = RulesExtractor(lexicon, **kw).extract(text, T0)
    return e.drug.value, {f.code for f in e.flags} & {"drug_not_in_lexicon", "sound_alike_drug"}


@pytest.mark.parametrize("text, heard", [
    ("Injection, tramadol 50 mg, IV slow.", "tramadol"),  # blind v2, C4: was ketorolac
    ("Furospide 40mg intravenous administered.", "furospide"),  # devb-sc12 (furosemide): was midazolam
    ("Gave dies upon 10 milligrams, IV.", "dies upon"),  # devb-sc14 (diazepam): was aspirin
    ("Gave norexone 0.4 milligrams IM.", "norexone"),  # the cost: this was naloxone, spelling 75 against 82
])
def test_recorded_as_heard(lexicon, text, heard):
    assert read(lexicon, text, never_guess=True) == (heard, {"drug_not_in_lexicon"})


@pytest.mark.parametrize("heard, drug", [("Morphing", "morphine"), ("Metazolam", "midazolam"), ("Ventanile", "fentanyl"), ("subutamol", "salbutamol")])
def test_round_22_a_close_sound_match_is_kept_with_its_warning(lexicon, heard, drug):
    assert read(lexicon, f"Gave {heard} 5 mg IV.", never_guess=True) == (drug, {"sound_alike_drug"})


def test_a_match_above_the_spelling_threshold_is_kept(lexicon):
    assert read(lexicon, "Gave salbutmol 5 mg nebulised.", never_guess=True)[0] == "salbutamol"
    assert read(lexicon, "Gave toradol 30 mg IV.", never_guess=True) == ("ketorolac", set())


def test_the_one_utterance_path_is_unchanged(lexicon):
    assert read(lexicon, "Injection, tramadol 50 mg, IV slow.") == ("ketorolac", {"sound_alike_drug"})


def test_a_session_never_guesses(tmp_path):
    _, c, _ = make(tmp_path, ["Patient one, injection tramadol 50 mg IV given."])
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(1)))
    c.post(f"/api/sessions/{sid}/end")
    (e,) = entries(c.get(f"/api/sessions/{sid}").json())
    assert e["entry"]["drug"]["value"] == "tramadol" and e["attention"] == ["drug_not_in_lexicon"]
