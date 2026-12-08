"""Round 22, part B: the nearest lexicon drug is a suggestion on the review card, and the value only when the reviewer takes it."""
import json

import pytest

from jatayu.extract.rules import RulesExtractor
from test_session_engine import _confirm, _stream, entries, make, payloads, send, start, wav_bytes


def session(tmp_path, *texts):
    _, c, _ = make(tmp_path, list(texts))
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(len(texts))))
    c.post(f"/api/sessions/{sid}/end")
    return c, sid


def view(c, sid):
    return c.get(f"/api/sessions/{sid}").json()


def accept(c, sid, e, drug):
    return c.post(f"/api/sessions/{sid}/entries/{e['entry']['id']}/accept_suggestion", json={"drug": drug})


@pytest.mark.parametrize("heard, drug", [("norexone", "naloxone"), ("Furospide", "furosemide"), ("mesosolam", "midazolam"), ("tramadol", "ketorolac"),
                                         ("control", None), ("dies upon", None)])
def test_nearest_by_spelling_or_nothing(lexicon, heard, drug):
    s = RulesExtractor(lexicon).suggest(heard)
    assert (s and s["drug"]) == drug


def test_the_suggestion_is_not_the_value_until_it_is_taken(tmp_path):
    c, sid = session(tmp_path, "Patient one, gave norexone 0.4 mg IM.")
    (e,) = entries(view(c, sid))
    assert e["entry"]["drug"]["value"] == "norexone" and e["attention"] == ["drug_not_in_lexicon"] and e["accepted_suggestion"] is None
    assert e["suggestion"]["drug"] == "naloxone"
    drafts = [p for t, p, _ in payloads(c, sid) if t == "draft"]
    assert all("naloxone" not in json.dumps([p["entries"], p["bundle"]]) for p in drafts)  # not in the stored entry, not in the record
    b = c.get(f"/api/sessions/{sid}/patients/P1/bundle").json()
    assert "naloxone" not in json.dumps(b)


def test_taking_it_is_one_logged_action_and_is_counted_separately(tmp_path):
    c, sid = session(tmp_path, "Patient one, gave norexone 0.4 mg IM.", "Patient one, gave aspirin 300 mg PO.")
    e = next(x for x in entries(view(c, sid)) if x["suggestion"])
    assert accept(c, sid, e, "naloxone").status_code == 200
    v = view(c, sid)
    e = next(x for x in entries(v) if x["accepted_suggestion"])
    assert e["entry"]["drug"] == {"value": "naloxone", "span": None, "confidence": 1.0, "source": "user", "raw": "norexone"}
    assert e["attention"] == [] and e["suggestion"] is None and e["status"] == "edited"  # still to be confirmed
    assert v["counts"] == {"from_recording": 1, "accepted_suggestion": 1, "added_by_reviewer": 0}
    row = payloads(c, sid)[-1][1]
    assert (row["type"], row["heard"], row["drug"]) == ("accept_suggestion", "norexone", "naloxone")
    b = c.get(f"/api/sessions/{sid}/patients/P1/bundle").json()
    tags = {t["code"]: t["display"] for t in b["meta"]["tag"] if t.get("system") == "urn:jatayu:origin"}
    assert tags == {"from-recording": "1", "accepted-suggestion": "1", "added-by-reviewer": "0"}
    for path in ("patients/P1/note.pdf", "timeline.pdf"):
        assert c.get(f"/api/sessions/{sid}/{path}").status_code == 200
    assert _confirm(c, sid, e).status_code == 200 and c.get("/api/audit/verify").json()["ok"]
    assert accept(c, sid, e, "naloxone").status_code == 409  # settled


def test_the_accepted_drug_is_checked_like_any_other(tmp_path):
    c, sid = session(tmp_path, "Patient one, gave norexone 40 mg IM.")
    (e,) = entries(view(c, sid))
    accept(c, sid, e, "naloxone")
    assert entries(view(c, sid))[0]["attention"] == ["dose_out_of_range"]


def test_only_the_suggestion_that_was_shown_can_be_taken(tmp_path):
    c, sid = session(tmp_path, "Patient one, gave norexone 0.4 mg IM.", "Patient one, gave aspirin 300 mg PO.")
    for e in entries(view(c, sid)):
        n = len(payloads(c, sid))
        assert accept(c, sid, e, "morphine").status_code == 409 and len(payloads(c, sid)) == n
    assert accept(c, sid, {"entry": {"id": "nope"}}, "naloxone").status_code == 404


def test_a_dose_edit_keeps_the_mark_and_a_drug_edit_drops_it(tmp_path):
    c, sid = session(tmp_path, "Patient one, gave norexone 0.4 mg IM.")
    (e,) = entries(view(c, sid))
    accept(c, sid, e, "naloxone")
    for field, value, marked in (("dose_value", 0.8, True), ("drug", "aspirin", False)):
        x = entries(view(c, sid))[0]["entry"]
        x[field]["value"] = value
        assert c.post(f"/api/incidents/{sid}/entries/{x['id']}/edit", json={"entry": x}).status_code == 200
        assert bool(entries(view(c, sid))[0]["accepted_suggestion"]) is marked


def test_the_card_shows_the_heard_word_and_the_lexicon_drug_only_as_a_chip():
    """Round 23: wording only. The chip is the one control that takes the suggestion."""
    from pathlib import Path

    web = Path(__file__).resolve().parents[1] / "web/src"
    card, review = (web / "components/EntryCard.tsx").read_text(), (web / "screens/Review.tsx").read_text()
    assert "soundsLike?.heard ?? e.drug.value" in card and 'class="chip" onClick={soundsLike.use}' in card and "sounds like {soundsLike.drug}" in card
    assert review.count("acceptSuggestion(") == 1 and "Did you mean" not in review
