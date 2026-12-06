"""Round 17: assumed patients, staleness and pause, entry creation, route variants, reviewer-added entries."""
from datetime import datetime, timedelta

import pytest

from jatayu.extract.rules import RulesExtractor
from jatayu.session import attribution as at
from jatayu.session import routes
from test_session_engine import RATE, _chunks, _confirm, _stream, entries, make, payloads, send, start

T0 = datetime(2026, 12, 4, 10, 0).astimezone()


@pytest.fixture(scope="module")
def rules(lexicon):
    return RulesExtractor(lexicon)


def _med(rules, text):
    norm, variants = routes.normalise(text)
    e = rules.extract(norm, T0)[0]
    return routes.apply(e, variants, text), variants


# ---- routes ---------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("text,route", [
    ("adrenaline 0.5 milligrams I am given", "IM"), ("adrenaline 0.5mg, I'm given", "IM"),
    ("morphine 5 milligrams eye vee", "IV"), ("morphine 5 milligrams I V given", "IV"),
    ("atropine 1 milligram high-V", "IV"), ("paracetamol 1 gram ivy", "IV"), ("naloxone 0.4 milligrams eye em", "IM"),
    ("morphine 5 milligrams intra venous", "IV"), ("salbutamol 5 milligrams nebulize", "NEB"),
    ("fentanyl 100 micrograms eye en", "IN"),
])
def test_route_variants_are_read(rules, text, route):
    e, variants = _med(rules, text)
    assert e.route.value == route
    assert e.route.raw == text[e.route.span[0]:e.route.span[1]]  # the words that were said, in the original text
    assert len(routes.normalise(text)[0]) == len(text)  # spans stay valid


@pytest.mark.parametrize("text", ["aspirin 300 milligrams already given", "I am giving adrenaline 1 mg", "adrenaline 1 mg in",
                                  "patient am fine, morphine 5 milligrams"])
def test_ordinary_words_are_not_read_as_a_route(rules, text):
    e, _ = _med(rules, text)
    assert e.route.value is None  # never guessed


def test_a_sound_alike_route_is_flagged_uncertain_and_a_plain_one_is_not(rules):
    e, _ = _med(rules, "adrenaline 0.5 milligrams I am given")
    assert [f.code for f in e.flags if f.code == "route_uncertain"] == ["route_uncertain"]
    e, _ = _med(rules, "adrenaline 0.5 milligrams IV given")
    assert not [f for f in e.flags if f.code == "route_uncertain"]
    e, _ = _med(rules, "naloxone 0.4 milligrams IN")  # IM and IN sound alike
    assert [f.code for f in e.flags if f.code == "route_uncertain"]


def test_no_route_is_taken_from_the_drug(rules):
    e, _ = _med(rules, "give morphine 5 milligrams")
    assert e.route.value is None


# ---- entry creation -------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("text,creates", [
    ("do we have more adrenaline in the bag", False), ("remember to restock the morphine", False),
    ("any allergy to paracetamol", False), ("adrenaline 1 mg", True), ("adrenaline IM", True), ("give adrenaline", True),
    ("adrenaline given", True), ("gave the adrenaline", True), ("pushed morphine", True), ("drawing up ketamine", True),
    ("administered aspirin", True),
])
def test_a_drug_alone_makes_no_entry(rules, text, creates):
    e = rules.extract(text, T0)[0]
    assert at.creates_entry(e, text) is creates


def test_the_action_word_must_be_in_the_same_sentence(rules):
    text = "we gave it earlier. is there any adrenaline left"
    assert at.creates_entry(rules.extract(text, T0)[0], text) is False


# ---- carry-over: assumed, confidence, pause -------------------------------------------------------------------------
def _carry(rules, text, gap_s, window=60, last_pause=None):
    prior = [at.Mention("P2", 0, 0, 9, T0 - timedelta(seconds=gap_s))]
    e = rules.extract(text, T0)[0]
    return at.attribute(e, text, [], prior, T0, window, last_pause)


def test_carry_over_is_flagged_assumed_with_a_falling_confidence(rules):
    a = _carry(rules, "aspirin 300 mg PO", 15)
    assert (a.patient, a.basis) == ("P2", "carry_over") and [f.code for f in a.flags] == ["patient_assumed"]
    assert at.carry_confidence(15) == 0.75 and at.carry_confidence(45) == 0.25 and at.carry_confidence(90) == 0.0
    assert "75%" in a.flags[0].message


def test_a_pause_since_the_tag_turns_the_entry_unassigned(rules):
    a = _carry(rules, "aspirin 300 mg PO", 40, last_pause=T0 - timedelta(seconds=10))
    assert a.patient is None and a.basis == "unassigned" and a.flags[0].code == "patient_unassigned"
    again = _carry(rules, "aspirin 300 mg PO", 8, last_pause=T0 - timedelta(seconds=10))  # tagged after the pause
    assert again.patient == "P2"


def test_named_in_the_same_segment_is_not_assumed(rules):
    text = "patient one, aspirin 300 mg PO"
    e = rules.extract(text, T0)[0]
    a = at.attribute(e, text, at.find_mentions(text, 0, T0), [], T0)
    assert a.basis == "explicit" and a.flags == []


def test_roman_numerals_are_tags():
    assert [m.patient for m in at.find_mentions("Patient III aspirin 300 mg", 0, T0)] == ["P3"]


# ---- engine ---------------------------------------------------------------------------------------------------------
TEXTS = ["patient one, adrenaline 1 mg IM given", "do we have more adrenaline in the bag", "give aspirin 300 mg PO",
         "patient two, morphine 5 mg IV given", "are we out of ketamine"]


def _run(tmp_path, **kw):
    _, c, engine = make(tmp_path, TEXTS)
    sid = start(c, **kw)
    for i, data in enumerate(_chunks(_stream())):
        send(c, sid, i, data)
    c.post(f"/api/sessions/{sid}/end")
    return c, sid, engine


def test_mentions_are_listed_not_recorded_and_carry_over_needs_confirming(tmp_path):
    c, sid, _ = _run(tmp_path)
    v = c.get(f"/api/sessions/{sid}").json()
    assert [m["drug"] for m in v["drug_mentions"]] == ["epinephrine", "ketamine"]
    assert all(m["code"] == "mention_only" and m["start_sample"] < m["end_sample"] for m in v["drug_mentions"])
    aspirin = next(e for e in entries(v) if e["entry"]["drug"]["value"] == "aspirin")
    assert aspirin["basis"] == "carry_over" and aspirin["carry_over"]["confidence"] > 0
    assert "patient_assumed" in aspirin["attention"]
    r = _confirm(c, sid, aspirin)
    assert r.status_code == 409 and r.json()["detail"]["session"][0]["code"] == "patient_assumed"
    c.post(f"/api/sessions/{sid}/entries/{aspirin['entry']['id']}/patient", json={"patient": "P1"})
    after = next(e for e in entries(c.get(f"/api/sessions/{sid}").json()) if e["entry"]["drug"]["value"] == "aspirin")
    assert after["basis"] == "reviewer" and "patient_assumed" not in after["attention"]


def test_reviewer_adds_an_entry_it_is_labelled_logged_and_counted_separately(tmp_path):
    c, sid, engine = _run(tmp_path)
    body = {"patient": "P2", "drug": "ketamine", "dose_value": 25, "dose_unit": "mg", "route": "IV", "intent": "given", "audio_s": 5}
    r = c.post(f"/api/sessions/{sid}/entries", json=body)
    assert r.status_code == 200
    v = c.get(f"/api/sessions/{sid}").json()
    added = [e for e in entries(v) if e["added_by_reviewer"]]
    assert len(added) == 1 and added[0]["patient"] == "P2" and added[0]["basis"] == "reviewer"
    assert added[0]["intent"] == "given" and added[0]["unconfirmed"]
    assert added[0]["entry"]["dose_value"]["source"] == "user" and added[0]["segment"]["start_sample"] == 5 * RATE
    assert v["counts"]["added_by_reviewer"] == 1 and v["counts"]["from_recording"] == len(entries(v)) - 1
    assert any(f["code"] == "added_by_reviewer" for f in added[0]["entry"]["flags"])
    drafts = [p for t, p, _ in payloads(c, sid) if p.get("reviewer_added")]
    assert len(drafts) == 1  # appended to the hash chain as a draft row
    assert c.get("/api/audit/verify").json()["ok"] is True
    assert _confirm(c, sid, added[0]).status_code == 200  # stands like any other entry once reviewed
    b = c.get(f"/api/sessions/{sid}/patients/P2/bundle").json()
    tags = {t["code"]: t["display"] for t in b["meta"]["tag"] if t.get("system") == "urn:jatayu:origin"}
    assert tags["added-by-reviewer"] == "1"
    assert c.get(f"/api/sessions/{sid}/timeline.pdf").status_code == 200


def test_reviewer_add_is_validated(tmp_path):
    c, sid, _ = _run(tmp_path)
    ok = {"patient": "P1", "drug": "ketamine", "intent": "given", "audio_s": 1}
    assert c.post(f"/api/sessions/{sid}/entries", json={**ok, "drug": "notadrug"}).status_code == 422
    assert c.post(f"/api/sessions/{sid}/entries", json={**ok, "audio_s": 99999}).status_code == 422
    assert c.post(f"/api/sessions/{sid}/entries", json={**ok, "intent": "unclear"}).status_code == 422
    assert c.post(f"/api/sessions/{sid}/entries", json={**ok, "patient": "X"}).status_code == 422
    assert c.post(f"/api/sessions/{sid}/entries", json={**ok, "route": "XX"}).status_code == 422
    _, c2, _ = make(tmp_path / "live", TEXTS)
    live = start(c2)
    assert c2.post(f"/api/sessions/{live}/entries", json=ok).status_code == 409  # only after End


def test_pause_setting_is_recorded_and_default(tmp_path):
    _, c, _ = make(tmp_path)
    sid = start(c, pause_s=12)
    assert c.get(f"/api/sessions/{sid}").json()["settings"]["pause_s"] == 12
    assert c.post("/api/sessions", json={"consent": True, "pause_s": 0}).status_code == 422
