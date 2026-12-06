"""Round 19, part C: "two hundred" is heard as "to 100" with a high word probability, so the words themselves are the warning."""
from datetime import datetime

import pytest

from jatayu.extract.rules import RulesExtractor

T0 = datetime.fromisoformat("2026-12-06T10:00:00+05:30")


def _codes(lexicon, text):
    (e,) = RulesExtractor(lexicon).extract(text, T0)
    return {f.code for f in e.flags}


@pytest.mark.parametrize("text", ["Patient 3 gave hydrocortisone to 100 milligrams IV.", "give fentanyl too 50 micrograms IV"])
def test_to_before_the_dose_is_flagged(lexicon, text):
    assert "possible_misheard_number" in _codes(lexicon, text)


@pytest.mark.parametrize("text", ["gave hydrocortisone 200 milligrams IV", "morphine up to 10 mg IV", "ketamine increased to 50 mg IV",
                                  "morphine 5 to 10 mg IV", "gave morphine 5 mg IV to patient 2"])
def test_an_ordinary_to_is_not(lexicon, text):
    assert "possible_misheard_number" not in _codes(lexicon, text)
