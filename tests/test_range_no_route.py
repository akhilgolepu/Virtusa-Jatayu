"""Round 21, part D: a ten times dose is warned about, also when the route was not heard."""
from datetime import datetime

import pytest

from jatayu.extract.rules import RulesExtractor
from jatayu.validate import validate_all

T0 = datetime(2026, 12, 7, 10, 0).astimezone()


@pytest.mark.parametrize("text, want", [
    ("Adrenaline, 5 milligrams, light and given.", {"dose_out_of_range"}),  # D3 as heard: "IM" was lost
    ("Adrenaline 5 mg IM given.", {"dose_out_of_range"}), ("Adrenaline 5 mg nebulised given.", set()),
    ("Adrenaline 1 mg given.", set()), ("Adrenaline 0.3 mg given.", set()),
    ("Salbutamol 5 mg given.", set()), ("Salbutamol 50 mg given.", {"dose_out_of_range"}),  # inhaled only: its own ranges still count
    ("Naloxone 20 mg given.", {"dose_out_of_range"}), ("Adrenaline 10 mg IV given.", {"possible_mg_mcg_confusion"})])
def test_ten_times(lexicon, text, want):
    (e,) = validate_all(RulesExtractor(lexicon).extract(text, T0), lexicon)
    assert {f.code for f in e.flags} & {"dose_out_of_range", "dose_below_range", "possible_mg_mcg_confusion"} == want
