"""Round 24: the form of a drug ("GTN spray 400 micrograms") is not a drug of its own."""
from datetime import datetime

import pytest

from jatayu.extract.rules import RulesExtractor

NOW = datetime(2026, 12, 8, 10, 0).astimezone()


@pytest.fixture
def rules(lexicon):
    return RulesExtractor(lexicon)


def read(rules, text):
    return [(e.drug.value, e.dose_value.value, e.dose_unit.value, e.route.value) for e in rules.extract(text, NOW)]


@pytest.mark.parametrize("text, want", [
    ("GTN spray 400 micrograms under the tongue.", ("nitroglycerin", 400.0, "mcg", "SL")),  # recorded as a drug called "spray"
    ("GTN spray, 400 micrograms, under the tongue.", ("nitroglycerin", 400.0, "mcg", "SL")),
    ("Aspirin tablet 300 mg orally.", ("aspirin", 300.0, "mg", "PO")), ("Aspirin tablets 300 mg orally.", ("aspirin", 300.0, "mg", "PO")),
    ("Naloxone spray 4 mg intranasal.", ("naloxone", 4.0, "mg", "IN")), ("Adrenaline autoinjector 0.3 mg IM.", ("epinephrine", 0.3, "mg", "IM"))])
def test_the_dose_goes_to_the_drug_before_the_form(rules, text, want):
    assert read(rules, text) == [want]


def test_without_a_known_drug_before_it_something_is_still_recorded(rules):
    assert [x[0] for x in read(rules, "Union spray 400 micrograms under the tongue.")] == ["spray"]  # as before, with a warning


def test_an_unknown_drug_right_after_a_known_one_stays_a_drug(rules):
    assert [x[0] for x in read(rules, "Adrenaline diclofenac 75 mg IM.")] == ["epinephrine", "diclofenac"]
