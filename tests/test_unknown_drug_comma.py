"""Round 23: an unknown drug followed by a comma and its dose was dropped without an entry."""
from datetime import datetime

import pytest

from jatayu.extract.rules import RulesExtractor

T0 = datetime(2026, 12, 8, 10, 0).astimezone()


def meds(lexicon, text, **kw):
    return [(e.drug.value, e.dose_value.value, e.dose_unit.value, e.route.value, "drug_not_in_lexicon" in {f.code for f in e.flags})
            for e in RulesExtractor(lexicon, **kw).extract(text, T0) if e.kind == "medication"]


@pytest.mark.parametrize("never_guess", [True, False])
@pytest.mark.parametrize("text, want", [
    ("We gave diclofenac, 75 mg, IM.", ("diclofenac", 75.0, "mg", "IM", True)),
    ("Patient 1, nitrostat, 400 micrograms under the tongue given.", ("nitrostat", 400.0, "mcg", "SL", True)),
    ("We gave diclofenac 75 mg IM.", ("diclofenac", 75.0, "mg", "IM", True))])  # as before
def test_it_is_kept_as_heard(lexicon, text, want, never_guess):
    assert meds(lexicon, text, never_guess=never_guess) == [want]


@pytest.mark.parametrize("text", ["Driver, 40 years old, chest pain.", "Dispatch, unit 12 on scene.", "Nitrostat, 2, under the tongue.", "Spring, 300 mg."])
def test_a_comma_needs_the_full_dose_after_it(lexicon, text):
    assert meds(lexicon, text) == []


def test_a_word_between_a_known_drug_and_its_dose_is_not_a_drug(lexicon):
    assert [m[:3] for m in meds(lexicon, "Midazolam buccal, 2.5 milligrams.")] == [("midazolam", 2.5, "mg")]  # blind v2, C8
