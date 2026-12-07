"""Round 21, part B: a newly described person stops carry-over until a patient is named."""
import pytest

from jatayu.session.people import People
from test_session_engine import _stream, entries, make, send, start, wav_bytes


def cues(*segments: str) -> list[list[str]]:
    people = People()
    return [[p.words for p in people.read(s)] for s in segments]


TAG = "Patient one, driver, neck pain."


@pytest.mark.parametrize("said, who", [
    ("The passenger is bleeding from the scalp.", "The passenger"), ("The other one has a broken leg.", "The other one"),
    ("Her husband has collapsed.", "Her husband"), ("The child is wheezing badly.", "The child"), ("There is an old man on the pavement.", "an old man"),
    ("Another driver is unconscious.", "Another driver"), ("The other driver is unconscious.", "The other driver"),
    ("Passengers unconscious, not responding.", "Passengers"), ("Passenger has a broken leg.", "Passenger"),
    ("The front seat passenger is drowsy.", "The front seat passenger"), ("The other patient needs morphine.", "The other patient"),
    ("The passenger's pressure is dropping.", "The passenger"), ("Back to the boy.", "the boy"), ("The one with the head wound is drowsy.", "The one with")])
def test_somebody_new(said, who):
    assert cues(TAG, said)[1] == [who]


@pytest.mark.parametrize("said", [
    "She is bleeding from the scalp.", "The patient is drowsy.", "The driver is in a lot of pain.", "His wife says he was fine this morning.",
    "His mother told us he has no allergies.", "Tell the driver to wait.", "Cut the passenger door.", "There was no other passenger.",
    "Morphine five milligrams IV given.", "Patient two, her sister, panicking.", "He is the driver.", "Hand me the other one."])
def test_nobody_new(said):
    assert cues(TAG, said)[1] == []


def test_words_that_can_mean_the_same_person():
    assert cues("Patient one is a girl, about twelve.", "The child is getting worse.") == [[], []]
    assert cues("Patient one is a girl, about twelve.", "The boy is getting worse.")[1] == ["The boy"]
    assert cues("Patient one. Driver, neck pain.", "The driver is in pain.") == [[], []]
    assert cues("Patient one. The passenger is bleeding.") == [["The passenger"]]
    assert cues("Patient one, chest pain.", "He is the driver.", "The driver is in pain.") == [[], [], []]


def test_nobody_named_yet_is_no_switch():
    """Without a numbered patient there is nothing to carry over, and repeats of the same order must still merge."""
    assert cues("The boy, about ten, leg crushed.") == [[]]


def run(tmp_path, texts):
    app, c, _ = make(tmp_path, texts)
    sid = start(c)
    send(c, sid, 0, wav_bytes(_stream(len(texts))))
    c.post(f"/api/sessions/{sid}/end")
    v = c.get(f"/api/sessions/{sid}").json()
    return v, [((e["entry"].get("drug") or e["entry"].get("procedure"))["value"], e["patient"], e["basis"]) for e in
               sorted(entries(v), key=lambda e: e["segment"]["start_sample"])]


def test_the_round_20_reproduction_is_unassigned_and_says_why(tmp_path):
    v, got = run(tmp_path, [TAG, "The passenger is bleeding from the scalp.", "Ondansetron 4 mg IV given."])
    assert got == [("ondansetron", None, "unassigned")] and [p["patient"] for p in v["patients"]] == ["P1"]  # nobody was created
    flag = next(f for f in entries(v)[0]["flags"] if f["code"] == "patient_unclear")
    assert "The passenger" in flag["message"] and "patient 1" in flag["message"]
    assert v["one_patient"] is None


def test_it_lasts_until_a_patient_is_named(tmp_path):
    _, got = run(tmp_path, ["Patient one, cyclist. Gave aspirin 300 mg PO.", "An old man has chest pain, gave morphine 5 mg IV.",
                            "Gave salbutamol 5 mg nebulised.", "Patient one, gave fentanyl 50 mcg IV.", "Gave ondansetron 4 mg IV."])
    assert got == [("aspirin", "P1", "explicit"), ("morphine", None, "unassigned"), ("salbutamol", None, "unassigned"),
                   ("fentanyl", "P1", "explicit"), ("ondansetron", "P1", "carry_over")]


@pytest.mark.parametrize("text, want", [
    ("Gave ketamine 25 mg IV for the boy.", None), ("If ketamine 25mg, I beat a woman in the backseat.", None),  # as heard in N7
    ("The passenger is fine. Gave ketamine 25 mg IV to patient one.", "P1"), ("Patient one is stable. Gave ketamine 25 mg IV to the passenger.", None),
    ("Patient one. The passenger is bleeding. Gave ketamine 25 mg IV.", None), ("The passenger is fine. Patient one, gave ketamine 25 mg IV.", "P1"),
    ("Gave ketamine 25 mg IV. The passenger is bleeding.", "P1"), ("His wife says he is in pain, gave ketamine 25 mg IV.", "P1")])
def test_within_one_segment(tmp_path, text, want):
    _, got = run(tmp_path, [TAG, text])
    assert [(d, p) for d, p, _ in got] == [("ketamine", want)]


def test_a_restart_remembers_the_person(tmp_path):
    """The state is rebuilt from the audit chain: a restart between the description and the drug must not lose the cue."""
    texts = [TAG, "The passenger is bleeding from the scalp.", "Ondansetron 4 mg IV given."]
    x = _stream(3)
    cut = len(x) * 2 // 3 + 16000
    _, c, _ = make(tmp_path, texts)
    sid = start(c)
    send(c, sid, 0, wav_bytes(x[:cut]))
    _, c, engine = make(tmp_path, texts)
    send(c, sid, 1, wav_bytes(x[cut:]))
    c.post(f"/api/sessions/{sid}/end")
    assert [(e["patient"], e["basis"]) for e in entries(c.get(f"/api/sessions/{sid}").json())] == [(None, "unassigned")]
