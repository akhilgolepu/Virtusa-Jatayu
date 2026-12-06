from datetime import datetime

import pytest

from jatayu.extract.rules import RulesExtractor

T0 = datetime.fromisoformat("2026-12-06T10:00:00+05:30")


def test_alias_and_brand_lookup(lexicon):
    assert lexicon.lookup_drug("Adrenaline") == "epinephrine"
    assert lexicon.lookup_drug("emeset") == "ondansetron"
    assert lexicon.lookup_drug("D50") == "dextrose"
    assert lexicon.lookup_drug("banana") is None


def test_fuzzy_catches_asr_misspelling(lexicon):
    name, score = lexicon.fuzzy_drug("ondansatron", threshold=85)
    assert name == "ondansetron" and 0.85 <= score <= 1


def test_units_and_routes(lexicon):
    assert lexicon.canonical_unit("micrograms") == "mcg"
    assert lexicon.canonical_unit("cc") == "ml"
    assert lexicon.canonical_route("intramuscular") == "IM"
    assert lexicon.canonical_route("under the tongue") == "SL"
    assert lexicon.canonical_route("pushed") is None


def test_lexicon_sizes_and_integrity(lexicon):
    assert 25 <= len(lexicon.drug_names()) <= 40
    assert len(lexicon.procedure_names()) >= 40  # round 19: the procedure family (was 10 to 15)
    assert all((lexicon.procedure(p).source or '').startswith('NASEMSO') for p in lexicon.procedure_names())
    for d in lexicon.drug_names():
        info = lexicon.drug(d)
        assert info.routes and info.units and info.atc
        assert set(info.routes) <= set(lexicon.route_codes())
        assert set(info.units) <= set(lexicon.unit_codes())


def test_no_alias_maps_to_two_things(lexicon):
    seen = {}
    for phrase, kind, canon in lexicon.phrases():
        assert seen.setdefault(phrase, (kind, canon)) == (kind, canon), phrase


def test_phrases_longest_first(lexicon):
    lens = [len(p[0]) for p in lexicon.phrases()]
    assert lens == sorted(lens, reverse=True)


def test_synonym_accessors(lexicon):
    assert "micrograms" in lexicon.unit_synonyms("mcg")
    assert "by mouth" in lexicon.route_synonyms("PO")


@pytest.mark.parametrize("text,name", [
    ("cannula in, left arm", "iv cannulation"), ("IV access left arm", "iv cannulation"), ("line is in", "iv cannulation"),
    ("recovery position", "recovery position"), ("left lateral position", "recovery position"), ("defib", "defibrillation"),
    ("shock delivered", "defibrillation"), ("gave a shock", "defibrillation"), ("tourniquet on the left leg", "tourniquet"),
    ("splint on the right arm", "splinting"), ("start CPR", "cpr"), ("mechanical CPR running", "mechanical cpr"), ("jaw thrust", "manual airway opening"),
    ("pelvic binder on", "pelvic binder"), ("wound packed", "wound packing"), ("chest seal on the right", "chest seal"), ("OPA in", "oropharyngeal airway")])
def test_spoken_procedures_are_read(lexicon, text, name):
    got = RulesExtractor(lexicon).extract(text, T0)
    assert [e.procedure.value for e in got if e.kind == "procedure"] == [name]


@pytest.mark.parametrize("text", ["oxygen by nasal cannula", "restrained driver", "he packed his bag", "blood pressure is 120 over 80",
                                  "back of the line", "pain on his left side"])
def test_ordinary_words_are_not_procedures(lexicon, text):
    assert not [e for e in RulesExtractor(lexicon).extract(text, T0) if e.kind == "procedure"]


@pytest.mark.parametrize("text,name", [("Shock-delivered, resume compressions", "defibrillation"), ("Splint-applied to the right arm", "splinting"),
                                       ("c-collar on", "spinal motion restriction")])
def test_words_joined_by_a_hyphen(lexicon, text, name):
    assert RulesExtractor(lexicon).extract(text, T0)[0].procedure.value == name


def test_a_hyphenated_word_that_only_contains_a_procedure_is_not_one(lexicon):
    assert RulesExtractor(lexicon).extract("a shock-absorber and a pre-splint check", T0) == []
