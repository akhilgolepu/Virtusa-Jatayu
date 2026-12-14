"""Round 26, part A and B: vitals, complaint, mechanism and injuries read from the words, with the words they came from."""
import pytest

from jatayu.extract.findings import read, read_vitals


def one(text, vital):
    got = [f for f in read_vitals(text) if f.type == vital]
    assert len(got) == 1, (text, [f.display() for f in read_vitals(text)])
    return got[0]


@pytest.mark.parametrize("text,vital,value,value2,unit", [
    ("Back to patient one, pressure one thirty over eighty.", "bp", 130, 80, "mmHg"),
    ("BP 130/80", "bp", 130, 80, "mmHg"),
    ("blood pressure is one hundred and five over seventy", "bp", 105, 70, "mmHg"),
    ("one forty over ninety", "bp", 140, 90, "mmHg"),
    ("sats ninety-four", "spo2", 94, None, "%"),
    ("Sats 94% on air", "spo2", 94, None, "%"),
    ("sugar two point one", "glucose", 2.1, None, "mmol/L"),
    ("blood sugar 180", "glucose", 180, None, "mg/dL"),
    ("GCS thirteen", "gcs", 13, None, "/15"),
    ("pain six out of ten", "pain", 6, None, "/10"),
    ("pulse one twenty", "hr", 120, None, "/min"),
    ("heart rate 88", "hr", 88, None, "/min"),
    ("breathing four a minute", "rr", 4, None, "/min"),
    ("resp rate twenty-two", "rr", 22, None, "/min"),
    ("temp thirty-eight point five", "temp", 38.5, None, "°C"),
    ("Temperature ninety-nine degrees Fahrenheit.", "temp", 99, None, "°F"),
])
def test_spoken_and_written_forms(text, vital, value, value2, unit):
    f = one(text, vital)
    assert (f.value, f.value2, f.unit) == (value, value2, unit)
    assert text[f.span[0]:f.span[1]] == f.words  # the words point into the transcript as heard


def test_unit_is_never_guessed_against_the_value():
    t = one("temperature 101", "temp")
    assert t.unit is None and [w["code"] for w in t.warnings] == ["unit_not_stated"]
    g = one("glucose 25", "glucose")  # fits both mmol/L and mg/dL: no unit
    assert g.unit is None and "unit_not_stated" in [w["code"] for w in g.warnings]


def test_a_spoken_unit_is_kept_even_when_the_value_does_not_fit_it():
    t = one("temp thirty-eight degrees Fahrenheit", "temp")
    assert (t.value, t.unit, t.unit_source) == (38, "°F", "spoken") and "vital_implausible" in [w["code"] for w in t.warnings]


@pytest.mark.parametrize("text,vital", [("sats 140", "spo2"), ("heart rate 300", "hr"), ("pressure 80 over 120", "bp"), ("GCS 2", "gcs")])
def test_implausible_values_are_warned_never_corrected(text, vital):
    f = one(text, vital)
    assert "vital_implausible" in [w["code"] for w in f.warnings]
    assert str(int(f.value)) in text  # the value as heard


@pytest.mark.parametrize("text", ["Patient one, tranexamic acid one gram IV over ten minutes.", "pressure is dropping", "Pressure dressing on the scalp.",
                                  "Glucose check, then dextrose ten percent, two hundred fifty mil IV.", "Patient one, no pulse, CPR started at fourteen fifty-two.",
                                  "chest pain for 20 minutes", "oxygen fifteen litres", "breathing fine"])
def test_no_vital_where_none_was_said(text):
    assert read_vitals(text) == []


def test_injuries_with_body_site_and_complaint():
    got = {(f.kind, f.text, f.site) for f in read("Patient two is the rider, leg looks broken, he is in a lot of pain.")}
    assert ("injury", "leg looks broken", "leg") in got
    got = {(f.kind, f.text, f.site) for f in read("Patient one, burns to both forearms, alert.")}
    assert ("injury", "burns to both forearms", "both forearms") in got
    got = {(f.kind, f.text) for f in read("Over here, patient two fell from a ladder. Deep cut to the thigh.")}
    assert ("mechanism", "fell from a ladder") in got and ("injury", "Deep cut to the thigh") in got


def test_a_pain_score_is_a_vital_not_a_complaint():
    got = [(f.kind, f.type) for f in read("Patient two, wrist fracture, pain six out of ten.")]
    assert ("vital", "pain") in got and ("complaint", "complaint") not in got and ("injury", "injury") in got


def test_age_and_sex():
    got = {(f.kind, f.text) for f in read("Patient one is a girl, about twelve, wasp sting, wheezing.")}
    assert {("sex", "female"), ("age", "12 years"), ("mechanism", "wasp sting"), ("complaint", "wheezing")} <= got
    got = {(f.kind, f.text) for f in read("Male, thirties, unresponsive.")}
    assert {("sex", "male"), ("age", "thirties")} <= got


@pytest.mark.parametrize("text,vital,value,value2", [("GCS14.", "gcs", 14, None), ("SATS90, pulse 120, BP85 over 50.", "spo2", 90, None),
                                                    ("SATS90, pulse 120, BP85 over 50.", "bp", 85, 50), ("Sat89, heart rate 140.", "spo2", 89, None)])
def test_a_number_glued_to_its_word(text, vital, value, value2):
    """Round 26 fix 1 (V02, V05, V10 as heard): the recogniser writes the number onto the word."""
    f = one(text, vital)
    assert (f.value, f.value2) == (value, value2) and text[f.span[0]:f.span[1]] == f.words


def test_a_glued_word_that_is_no_vital():
    assert read_vitals("Covid19 test was negative.") == [] and read_vitals("He took 2 mp3 players.") == []


@pytest.mark.parametrize("text,vital,value", [("Patient 2, Respirate 28.", "rr", 28), ("PainScore 7.", "pain", 7), ("Temp 37.1 sets 94 percent.", "spo2", 94),
                                              ("Patient 2 sets 99, pulse 90.", "spo2", 99), ("Paint 3 out of 10.", "pain", 3)])
def test_the_recognisers_spelling_of_the_word(text, vital, value):
    """Round 26 fix 2 (V04, V06, V08 as heard)."""
    assert one(text, vital).value == value


@pytest.mark.parametrize("text", ["Two sets of 12 leads done.", "Paint 3 coats.", "sets 3 more"])
def test_those_spellings_alone_are_no_vital(text):
    assert read_vitals(text) == []


# round 27: critical bands, a warning, never a correction
@pytest.mark.parametrize("text,vital,value", [
    ("temp thirty four point two", "temp", 34.2), ("temperature 40.5", "temp", 40.5), ("sats eighty-eight", "spo2", 88),
    ("BP eighty-two over forty-six", "bp", 82), ("pressure 210 over 120", "bp", 210), ("pulse thirty-eight", "hr", 38),
    ("heart rate one hundred and fifty", "hr", 150), ("resps six", "rr", 6), ("resps thirty-two", "rr", 32),
    ("GCS eight", "gcs", 8), ("sugar 2.1 mmol", "glucose", 2.1), ("glucose 54", "glucose", 54),
    ("temperature 94 fahrenheit", "temp", 94)])
def test_a_value_in_a_critical_band_is_warned_and_kept(text, vital, value):
    f = one(text, vital)
    assert f.value == value and [w["code"] for w in f.warnings] == ["vital_critical"]


@pytest.mark.parametrize("text,vital", [
    ("temp thirty-five", "temp"), ("temperature 40", "temp"), ("sats ninety", "spo2"), ("BP ninety over sixty", "bp"),
    ("pressure 200 over 110", "bp"), ("pulse forty", "hr"), ("heart rate one forty", "hr"), ("resps eight", "rr"),
    ("resps thirty", "rr"), ("GCS nine", "gcs"), ("sugar 3.9 mmol", "glucose"), ("glucose 70", "glucose"),
    ("pain ten out of ten", "pain")])
def test_the_edge_of_each_band_is_not_critical(text, vital):
    assert not one(text, vital).warnings


def test_an_implausible_value_has_one_warning_and_no_unit_no_critical_guess():
    assert [w["code"] for w in one("pulse seven", "hr").warnings] == ["vital_implausible"]
    assert [w["code"] for w in one("temperature 60", "temp").warnings] == ["unit_not_stated"]
