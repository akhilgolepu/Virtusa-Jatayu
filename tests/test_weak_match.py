"""Round 22, part C: the single-utterance screen still proposes the nearest drug, and says so when the spelling is under the line."""
from datetime import datetime

import pytest

from jatayu.extract.rules import RulesExtractor
from jatayu.incident import apply_user_edit

T0 = datetime(2026, 12, 7, 10, 0).astimezone()


def read(lexicon, text, **kw):
    (e,) = RulesExtractor(lexicon, **kw).extract(text, T0)
    return e, {f.code: f for f in e.flags}


@pytest.mark.parametrize("text, heard, drug", [
    ("Injection, tramadol 50 mg, IV slow.", "tramadol", "ketorolac"),  # 80% like toradol
    ("Gave kettler 50 mg IV.", "kettler", "ketamine"),  # 71% like ketalar: the right drug here, and still warned
])
def test_below_the_line_the_drug_is_kept_with_a_warning_and_the_heard_word(lexicon, text, heard, drug):
    e, flags = read(lexicon, text)
    assert (e.drug.value, e.drug.raw) == (drug, heard)
    assert flags["weak_drug_match"].severity == "medium" and heard in flags["weak_drug_match"].message and drug in flags["weak_drug_match"].message
    assert flags["sound_alike_drug"].severity == "high"  # the tick is the one that was there


@pytest.mark.parametrize("text", ["Gave morphing 5 mg IV.", "Gave morphine 5 mg IV.", "Gave toradol 30 mg IV."])
def test_above_the_line_there_is_no_new_warning(lexicon, text):
    assert "weak_drug_match" not in read(lexicon, text)[1]


def test_a_session_records_the_heard_word_so_it_never_has_the_flag(lexicon):
    assert set(read(lexicon, "Injection, tramadol 50 mg, IV slow.", never_guess=True)[1]) & {"weak_drug_match", "drug_not_in_lexicon"} == {"drug_not_in_lexicon"}


def test_it_goes_when_the_drug_is_corrected_and_stays_when_the_dose_is(lexicon):
    e, _ = read(lexicon, "Injection, tramadol 50 mg, IV slow.")
    drug, dose = e.model_copy(deep=True), e.model_copy(deep=True)
    drug.drug.value, dose.dose_value.value = "morphine", 30.0
    assert "weak_drug_match" not in {f.code for f in apply_user_edit(e, drug).flags}
    assert "weak_drug_match" in {f.code for f in apply_user_edit(e, dose).flags}
