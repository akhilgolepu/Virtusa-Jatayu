"""Hands-free incident mode (round 16): patients, intent, repeats and time, from what the crew said.

Pure functions over transcripts and entries, so every rule is unit-tested on its own. Nothing is guessed silently:
an unclear patient, intent or time is flagged for review and never filled in.

Patients
  P1..Pn are created when the crew says "patient one/two/three" ("patient 2", "patient number two", "second patient";
  aliases "patient A" = P1, "patient B" = P2, capital letters only, so "patient a bit pale" is not a tag).
  A tag whose number was not readable ("patient to", "patient tool") names nobody and stops carry-over.
  An entry is attributed:
    explicit     a tag earlier in the same segment (the latest one before the entry), or right after it with
                 "for/to/on patient X" ("adrenaline 1 mg IM for patient two");
    carry_over   no such tag: the most recent tag before this segment, if it is at most `window_s` old (default 60 s)
                 and no pause longer than `pause_s` (default 30 s: a long silence or a change of scene) has come since.
                 A new tag always replaces the previous one (a tag resets carry-over). Round 17: every carry-over entry
                 carries the flag patient_assumed (with its confidence, which falls with the time since the tag) and
                 cannot be confirmed until the reviewer confirms the patient;
                 Round 21: a newly described person ("the passenger is bleeding", "her husband has collapsed"; see people.py) also
                 ends carry-over, until a patient is named. So does one in the same sentence as the entry, or "for the boy";
    unassigned   otherwise, or "both/all/each patients" in the segment. Never assigned automatically.

Entry creation (round 17)
  A drug alone makes no entry. A medication entry needs the drug plus at least one of a dose, a route, or an action cue
  (give, gave, given, administered, pushed, drawing up, ...). A mention with none of these goes to the mentions list.

Intent
  The cue word nearest to the entry in its sentence: ordered (give, draw up, prepare, push, administer, start) or
  given (given, gave, pushed, administered, started, went in, is in). No cue, or two cues equally near: unclear.

Not given (round 27)
  A drug said with a negation ("no morphine", "don't give the morphine", "morphine not given", "aspirin withheld"), or
  cancelled later in the same utterance ("... Actually, cancel that"), makes no entry: it is recorded as not given with
  the words that said so. A cancellation said on its own ("Cancel that.", "No, hold it.", "Don't give it."), by either
  medic, cancels the latest medication entry not stated as given from at most two utterances and CANCEL_S seconds back
  ("Hold the ondansetron" cancels an earlier ondansetron order). See negation and cancel_cue.

Repeats (closed-loop orders)
  Same patient, drug, dose, unit and route (a procedure: same name, detail, side and body site) said within `merge_s` (default 20 s) are merged into the earlier entry,
  keeping both utterances as evidence; the merged intent is given if either was given. Precedence:
    - the merge key includes the patient;
    - a tag naming a different patient between the two utterances prevents the merge;
    - if nobody was named in the whole session so far, two unassigned copies of the same order merge (round 19); the
      merged entry stays unassigned and is still a warning;
    - otherwise, if the patient is ambiguous (either entry unassigned, or the later one only carried over while the earlier
      belongs to another patient), both entries are kept and the later one is flagged possible_duplicate;
    - round 24: if a patient's name was misheard between the two ("Patient once says ..." after a dose for patient 3), the later one is kept
      and flagged possible_duplicate, unless it names the same patient itself;
    - round 24: nor are they merged if a second dose was spoken of ("another", "again", "second", "repeat", "more") after the first one's
      sentence and up to the end of the later one's: the later one is kept and flagged possible_duplicate;
    - the same drug within the window with a different or unread dose or route is kept and flagged
      possible_duplicate, never merged.

Time
  An entry's time is its segment's recording-clock time unless a time is spoken. A spoken time more than 60 s after
  the segment, or more than 2 h before it, is flagged time_mismatch. A spoken time the extractor does not read
("at 0930", "eight o'clock") is flagged time_unclear."""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal

from jatayu.models import Entry, Flag

Basis = Literal["explicit", "carry_over", "unassigned"]
Intent = Literal["ordered", "given", "unclear"]
WINDOW_S = 60.0
PAUSE_S = 30.0
MERGE_S = 20.0

_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "first": 1, "second": 2, "third": 3,
        **{str(i): i for i in range(1, 10)}}
_TAG = re.compile(r"\bpatient\s+(?:number\s+|no\.?\s*)?(one|two|three|four|five|six|[1-9])\b", re.I)
_TAG_ALIAS = re.compile(r"\b[Pp]atient\s+([AB])\b")
_TAG_ROMAN = re.compile(r"\b[Pp]atient\s+(II|III)\b")  # the recogniser writes "patient three" as "patient III"
_TAG_ORD = re.compile(r"\b(first|second|third)\s+patient\b", re.I)
# "patient" followed by a sound-alike of a number: someone was named but not readably. Never guessed ("to" is not read
# as "two"): the entry is unassigned and carry-over stops. "the/this patient to ..." is ordinary speech, not a tag.
_TAG_UNREAD = re.compile(r"(?<!the )(?<!this )(?<!our )(?<!that )(?<!a )\bpatient\s+(?:to|too|tu|tool|tube|won|wan|tree|free)\b",
                         re.I)
UNREAD = "?"
EPOCH = datetime(2026, 1, 1)  # for callers that need only the positions of the tags, not their times
_MANY = re.compile(r"\b(both|all|each|every)\s+(?:of\s+the\s+|the\s+)?patients\b", re.I)
_FOR = re.compile(r"\b(for|to|on|into)\s*$", re.I)
_GIVEN = re.compile(r"\b(given|gave|pushed|administered|started|went in|is in|has been given|injected)\b", re.I)
_ORDER = re.compile(r"\b(give|draw\s+up|drawing\s+up|prepare|push|administer|start|let'?s\s+give)\b", re.I)
_SENT = re.compile(r"[.?!;]")
# spoken clock times the extractor does not read: flagged, never silently replaced by the recording clock
_UNREAD_TIME = re.compile(
    r"\bat\s+(?:[01]\d|2[0-3])[0-5]\d\b(?!\s*(?:mg|mcg|ml|micrograms?|milligrams?|units?))"
    r"|\b(?:[01]\d|2[0-3])[0-5]\d\s+hours\b"
    r"|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d{1,2})\s+o'?\s?clock\b"
    r"|\b(?:half|quarter)\s+(?:past|to)\s+\w+\b", re.I)


@dataclass(frozen=True)
class NewPerson:
    """Somebody described and not numbered (found by people.People)."""
    words: str  # as heard: "The passenger"
    pos: int
    end: int
    n: int = 0  # the how-manieth description of the session: entries with the same n rest on the same words
    earlier: str = ""  # round 22: words is a pronoun ("She") that may mean somebody described before the last tag: "The passenger"


@dataclass(frozen=True)
class Mention:
    patient: str  # "P1"
    seg: int  # segment index
    pos: int  # character position in that segment's transcript
    end: int
    time: datetime


def find_mentions(text: str, seg: int, seg_time: datetime, words: list[dict] | None = None) -> list[Mention]:
    """Patient tags in one segment's transcript, in order. The time comes from the word timing when known."""
    found = []
    for rx, key in ((_TAG, lambda m: _NUM[m.group(1).lower()]), (_TAG_ORD, lambda m: _NUM[m.group(1).lower()]),
                    (_TAG_ALIAS, lambda m: {"A": 1, "B": 2}[m.group(1)]), (_TAG_ROMAN, lambda m: {"II": 2, "III": 3}[m.group(1)])):
        for m in rx.finditer(text):
            found.append((m.start(), m.end(), f"P{key(m)}"))
    found += [(m.start(), m.end(), UNREAD) for m in _TAG_UNREAD.finditer(text)]
    out = []
    for start, end, p in sorted(set(found)):
        w = next((w for w in words or [] if w.get("start_char", -1) <= start < w.get("end_char", -1) + 1), None)
        t = seg_time + timedelta(seconds=w["start_s"]) if w and "start_s" in w else seg_time
        out.append(Mention(p, seg, start, end, t))
    return out


def hide_tag_numbers(text: str) -> str:
    """The text with the number of every "patient one / patient 2" blanked (same length): a patient's number is never a dose.
    "Patient 1, ondansetron for milligrams" (said: four milligrams) was read as a dose of 1."""
    out = list(text)
    for m in _TAG.finditer(text):
        out[m.start(1):m.end(1)] = " " * (m.end(1) - m.start(1))
    return "".join(out)


@dataclass
class Attribution:
    patient: str | None
    basis: Basis
    mention: Mention | None = None
    flags: list[Flag] = field(default_factory=list)
    person: int | None = None  # NewPerson.n, if the entry is Unassigned because of that description


def entry_region(entry: Entry) -> tuple[int, int] | None:
    """The span covering every field of the entry that the transcript supports."""
    spans = [f.span for f in (getattr(entry, n, None) for n in ("drug", "procedure", "dose_value", "dose_unit", "route",
                                                                 "time", "detail")) if f is not None and f.span]
    return (min(s[0] for s in spans), max(s[1] for s in spans)) if spans else None


def anchor(entry: Entry) -> int:
    f = entry.drug if entry.kind == "medication" else entry.procedure
    if f.span:
        return f.span[0]
    region = entry_region(entry)
    return region[0] if region else 0


def attribute(entry: Entry, text: str, seg_mentions: list[Mention], prior: list[Mention], seg_time: datetime,
              window_s: float = WINDOW_S, last_pause: datetime | None = None, described: Sequence[NewPerson] = (),
              standing: NewPerson | None = None) -> Attribution:
    """described: the people newly described in this segment. standing: one described in an earlier segment, with no patient
    named since (people.People)."""
    return attribute_at(anchor(entry), entry_region(entry), text, seg_mentions, prior, seg_time, window_s, last_pause,
                        described, standing)


def attribute_at(pos: int, region: tuple[int, int] | None, text: str, seg_mentions: list[Mention], prior: list[Mention],
                 seg_time: datetime, window_s: float = WINDOW_S, last_pause: datetime | None = None,
                 described: Sequence[NewPerson] = (), standing: NewPerson | None = None) -> Attribution:
    """The same rules for anything read at a position of the transcript (round 26: vitals and injuries use them too)."""
    if _MANY.search(text):
        return Attribution(None, "unassigned", None, [Flag(
            code="patient_unclear", field=None, severity="medium",
            message="Said for more than one patient: assign it in review.")])
    region = region or (pos, pos)
    person = next((p for p in described if p.pos >= region[1] and _FOR.search(text[region[1]:p.pos]) and p.pos - region[1] <= 25), None)
    if person:  # "ketamine 25 mg IV for the boy"
        return Attribution(None, "unassigned", None, [_described_flag(person, prior + seg_mentions)], person.n)
    before = [m for m in seg_mentions if m.end <= pos]
    person = next((p for p in reversed(described) if p.end <= pos), None)
    if person and before and before[-1].pos < person.pos:  # named, then somebody else was described, then the entry
        before = []
    elif before:
        person = None
    if before and before[-1].patient == UNREAD:
        return Attribution(None, "unassigned", None, [_unreadable_flag()])
    if before:
        return Attribution(before[-1].patient, "explicit", before[-1])
    after = [m for m in seg_mentions if m.pos >= region[1] and _FOR.search(text[region[1]:m.pos])
             and m.pos - region[1] <= 25]
    if after and after[0].patient == UNREAD:
        return Attribution(None, "unassigned", None, [_unreadable_flag()])
    if after:
        return Attribution(after[0].patient, "explicit", after[0])
    person = person or _in_sentence(text, region, described) or standing
    if person:
        return Attribution(None, "unassigned", None, [_described_flag(person, prior + seg_mentions)], person.n)
    if prior:
        last = prior[-1]
        if last.patient == UNREAD:
            return Attribution(None, "unassigned", None, [_unreadable_flag()])
        gap = (seg_time - last.time).total_seconds()
        if last_pause is not None and last.time < last_pause:  # a long silence or change of scene since the tag
            return Attribution(None, "unassigned", None, [Flag(
                code="patient_unassigned", field=None, severity="medium",
                message="A long pause since a patient was last named (a change of scene?): assign it in review "
                        "(never assigned automatically).")])
        if gap <= window_s:
            return Attribution(last.patient, "carry_over", last, [assumed_flag(last.patient, gap, window_s)])
    return Attribution(None, "unassigned", None, [Flag(
        code="patient_unassigned", field=None, severity="medium",
        message=f"No patient named in the last {window_s:g} s: assign it in review (never assigned automatically).")])


def _in_sentence(text: str, region: tuple[int, int], described: Sequence[NewPerson]) -> NewPerson | None:
    s0 = max([0] + [m.end() for m in _SENT.finditer(text) if m.end() <= region[0]])
    s1 = min([m.start() for m in _SENT.finditer(text) if m.start() >= region[1]], default=len(text))
    return next((p for p in described if s0 <= p.pos < s1), None)


def _described_flag(person: NewPerson, mentions: list[Mention]) -> Flag:
    last = next((m.patient for m in reversed(mentions) if m.patient != UNREAD), None)
    if person.earlier:
        return Flag(code="patient_unclear", field=None, severity="medium",
                    message=f"\"{person.words}\" may be patient {last[1:] if last else '?'} or the person described earlier (\"{person.earlier}\"): "
                            "assign it in review (never assigned automatically).")
    return Flag(code="patient_unclear", field=None, severity="medium",
                message=f"Somebody new was described (\"{person.words}\"){f' after patient {last[1:]} was named' if last else ''}: "
                        "this may be for them. Assign it in review (never assigned automatically).")


def carry_confidence(gap_s: float, window_s: float = WINDOW_S) -> float:
    """1.0 just after the patient was named, falling in a straight line to 0 at the end of the carry-over window."""
    return round(max(0.0, 1.0 - gap_s / window_s), 2)


def assumed_flag(patient: str, gap_s: float, window_s: float = WINDOW_S) -> Flag:
    return Flag(code="patient_assumed", field=None, severity="medium",
                message=f"Patient assumed: patient {patient[1:]} was named {gap_s:.0f} s earlier and nobody was named for "
                        f"this entry (confidence {carry_confidence(gap_s, window_s):.0%}). Confirm the patient.")


def _unreadable_flag() -> Flag:
    return Flag(code="patient_unclear", field=None, severity="medium",
                message="A patient was named but the number could not be read: assign it in review.")


# what makes a drug mention an order or a record: someone gave, gives or is drawing it up
_ACTION = re.compile(r"\b(give|gives|giving|gave|given|administer(?:s|ed|ing)?|push(?:es|ed|ing)?|draw(?:s|ing)?\s+up|drew\s+up"
                     r"|inject(?:s|ed|ing)?|prepare|prepared|start(?:s|ed|ing)?|infus(?:e|ed|ing)|let'?s\s+give)\b", re.I)
_REACH_BEFORE, _REACH_AFTER = 45, 40


def has_action_cue(entry: Entry, text: str) -> bool:
    """An action word in the same sentence, close to the drug: before it ("give adrenaline") or after it ("adrenaline given")."""
    f = entry.drug if entry.kind == "medication" else entry.procedure
    if not f.span:
        return False
    a, b = f.span
    s0 = max([0] + [m.end() for m in _SENT.finditer(text) if m.end() <= a])
    ends = [m.start() for m in _SENT.finditer(text) if m.start() >= b]
    s1 = ends[0] if ends else len(text)
    return any(max(s0, a - _REACH_BEFORE) <= m.start() and m.end() <= min(s1, b + _REACH_AFTER) for m in _ACTION.finditer(text, s0, s1))


def creates_entry(entry: Entry, text: str) -> bool:
    """A medication needs a dose, a route, or an action cue; a procedure always stands (round 17: drugs only)."""
    if entry.kind != "medication":
        return True
    return entry.dose_value.value is not None or entry.route.value is not None or has_action_cue(entry, text)


def intent(entry: Entry, text: str) -> tuple[Intent, list[Flag]]:
    region = entry_region(entry)
    if region is None:
        return "unclear", [_intent_flag()]
    starts = [0] + [m.end() for m in _SENT.finditer(text) if m.end() <= region[0]]
    ends = [m.start() for m in _SENT.finditer(text) if m.start() >= region[1]]
    s0, s1 = starts[-1], (ends[0] if ends else len(text))
    best: list[tuple[int, str]] = []
    for rx, kind in ((_GIVEN, "given"), (_ORDER, "ordered")):
        for m in rx.finditer(text, s0, s1):
            if region[0] <= m.start() < region[1]:
                d = 0
            else:
                d = region[0] - m.end() if m.end() <= region[0] else m.start() - region[1]
            best.append((max(d, 0), kind))
    if not best:
        return "unclear", [_intent_flag()]
    best.sort()
    if len(best) > 1 and best[0][0] == best[1][0] and best[0][1] != best[1][1]:
        return "unclear", [_intent_flag()]
    return best[0][1], []  # type: ignore[return-value]


def _intent_flag() -> Flag:
    return Flag(code="intent_unclear", field=None, severity="medium",
                message="Not clear whether this was ordered or given: set it in review.")


def time_flags(entry: Entry, seg_time: datetime, text: str = "") -> list[Flag]:
    t = entry.time
    if t is None or t.span is None or t.value is None:
        if _UNREAD_TIME.search(text):
            return [Flag(code="time_unclear", field="time", severity="medium",
                         message="A time seems to have been said but was not read: the recording clock is shown, check it.")]
        return []
    d = (t.value - seg_time).total_seconds()
    if d > 60 or d < -7200:
        return [Flag(code="time_mismatch", field="time", severity="medium",
                     message=f"Spoken time differs from the recording clock by {abs(d) / 60:.0f} min: check it.")]
    return []


@dataclass
class Prior:
    """An earlier standing entry, as the merge rule sees it."""
    entry_id: str
    patient: str | None
    basis: Basis
    key: tuple  # (drug, dose value, unit, route)
    time: datetime  # its segment's recording-clock time
    seg: int
    pos: int
    person: int | None = None  # as in Attribution


_SITE = re.compile(r"\b(left|right|arm|leg|chest|neck|thigh|groin|wrist|ankle|hand|foot|head|hip)\b", re.I)


def merge_key(entry: Entry, text: str = "") -> tuple | None:
    if entry.kind == "procedure":
        if entry.procedure.value is None:
            return None
        region = entry_region(entry) or (0, len(text))
        starts = [0] + [m.end() for m in _SENT.finditer(text) if m.end() <= region[0]]
        ends = [m.start() for m in _SENT.finditer(text) if m.start() >= region[1]] + [len(text)]
        sites = sorted({w.lower() for w in _SITE.findall(text[starts[-1]:ends[0]])})
        detail = entry.detail.value if entry.detail is not None else None
        # the side and body site said in the sentence: a left-leg and a right-leg tourniquet are never merged
        return ("procedure", entry.procedure.value, detail, " ".join(sites))
    if entry.drug.value is None:
        return None
    return (entry.drug.value, entry.dose_value.value, entry.dose_unit.value, entry.route.value)


def same_order(a: tuple, b: tuple) -> bool:
    """Two medication keys that say the same order. A field one of them did not read (None) does not contradict the other,
    but the two must agree on something positive besides the drug: the dose or the route. A conflicting field, or only
    the drug in common, is not the same order (the caller keeps both and flags it). Procedures: exact match only."""
    if a == b:
        return True
    if a[0] == "procedure" or b[0] == "procedure" or len(a) != 4 or len(b) != 4 or a[0] != b[0]:
        return False
    if any(x is not None and y is not None and x != y for x, y in zip(a[1:], b[1:])):
        return False
    return (a[1] is not None and a[1] == b[1]) or (a[3] is not None and a[3] == b[3])


_STOP = re.compile(r"[.?!;](?!\d)")  # the end of a sentence, not the point in "0.5 mg"


def said_between(p: Prior, seg: int, pos: int, texts: Mapping[int, str]) -> str:
    """Everything said after the earlier entry's sentence, up to the end of the new entry's. In one sentence: from the earlier entry on."""
    def stop(s: int, at: int) -> int:
        m = _STOP.search(texts[s], at)
        return m.end() if m else len(texts[s])
    start, end = stop(p.seg, p.pos), stop(seg, pos)
    if p.seg == seg:
        return texts[seg][start if start <= pos else p.pos:end]
    return " . ".join([texts[p.seg][start:], *(texts.get(i, "") for i in range(p.seg + 1, seg)), texts[seg][:end]])


def merge_decision(key: tuple | None, patient: str | None, basis: Basis, seg: int, pos: int, seg_time: datetime,
                   priors: list[Prior], mentions: list[Mention], merge_s: float = MERGE_S,
                   nobody_named: bool = False, person: int | None = None,
                   unsure: Callable[[Prior], bool] = lambda p: False) -> tuple[str, str] | None:
    """("merge", prior id) | ("duplicate", prior id) | None, for a new entry against earlier standing entries.

    Only the same order can merge: an identical key, or one where a field was not read in one of the two and nothing
    contradicts (`same_order`). The same drug (or procedure) within the window whose dose, unit or route differs is never
    merged: it is kept and flagged possible_duplicate, unless the two were explicitly for different patients.
    nobody_named: no patient was named, readably or not, in the whole session so far (a one-patient call with no tags).
    person: the description that the new entry is Unassigned for. An order and its confirmation that rest on the same description, with no
    patient named in between, merge like two entries of one patient (round 22); the entry stays Unassigned.
    unsure: something said between the two speaks against joining them (round 24, policy.two_doses): both are kept, the later one flagged."""
    if key is None:
        return None
    recent = [p for p in sorted(priors, key=lambda p: (p.seg, p.pos), reverse=True)
              if p.key is not None and 0 <= (seg_time - p.time).total_seconds() <= merge_s and (p.seg, p.pos) < (seg, pos)]
    if not any(same_order(p.key, key) for p in recent):
        what = 2 if key[0] == "procedure" else 1
        for p in recent:
            if p.key[:what] == key[:what] and (patient is None or p.patient in (None, patient) or basis != "explicit"):
                return ("duplicate", p.entry_id)
    for p in recent:
        if not same_order(p.key, key):
            continue
        between = [m for m in mentions if (p.seg, p.pos) < (m.seg, m.pos) < (seg, pos)]
        if any(m.patient != p.patient for m in between):  # a different (or newly named) patient in between
            return ("duplicate", p.entry_id) if basis != "explicit" else None
        if patient is not None and p.patient is not None:
            if patient == p.patient:
                return ("duplicate" if unsure(p) else "merge", p.entry_id)
            return ("duplicate", p.entry_id) if basis != "explicit" else None
        if patient is None and p.patient is None and person is not None and person == p.person:
            return ("duplicate" if unsure(p) else "merge", p.entry_id)
        if nobody_named and patient is None and p.patient is None:  # no patient to confuse them with; it stays unassigned
            return ("duplicate" if unsure(p) else "merge", p.entry_id)
        return ("duplicate", p.entry_id)  # either one unassigned: ambiguous
    return None


def duplicate_flag(other_id: str, field: str = "drug") -> Flag:
    return Flag(code="possible_duplicate", field=field, severity="high",
                message=f"The same drug or procedure was said within {MERGE_S:g} s (entry {other_id[:8]}) and could not "
                        f"safely be merged: one dose or two?")


def merged_intent(intents: list[Intent]) -> Intent:
    if "given" in intents:
        return "given"
    if "ordered" in intents:
        return "ordered"
    return "unclear"


# ---- round 27 part D: negation and cancellation -------------------------------------------------------------------
# A drug said with a negation makes no entry: "no morphine", "don't give the morphine", "do not give him morphine", "hold the
# morphine", "withhold morphine", "morphine not given", "morphine 5 mg IV, hold it", "morphine is held". Nor does one cancelled
# later in the same utterance ("Morphine five milligrams IV. Actually, cancel that.") or by the next thing said, by anyone
# ("Cancel that.", "No, hold it.", "Scratch that.", "Don't give it."): see cancel_cue. Either is recorded as not given, with
# the words that said so; it is never an entry, so it is never in the treatment list. A comma ends the reach of a negation
# before the drug ("No, give morphine 5 mg" is an order), and only the listed words may stand between them ("no response
# to morphine" is not a negation).
# "skip" is not a cue: dev-B sc16's "Let's give adrenaline" is heard "Let's skip adrenaline" (found by the r22 step).
_NEG_FILL = (r"give|giving|push|pushing|draw|drawing|up|start|starting|administer|administering|the|any|more|him|her|them|"
             r"further|a|an|another|that|this|to|be|given|on|off|it|for|now|yet|IV|IM")
_NEG_BEFORE = re.compile(rf"\b(no|not|don'?t|do\s+not|never|hold|withhold(?:ing)?|cancel)\b(?:\s+(?:{_NEG_FILL}))*\s*$", re.I)
_NEG_AFTER = re.compile(r"^[\s,]*(?:[\w'-]+\s*,\s*){0,2}(?:(?:is|was|being|been|now|currently|for\s+now|to\s+be)\s+)*"
                        r"(not\s+(?:given|giving|to\s+be\s+given|needed|indicated)|held|withheld|on\s+hold|cancel+ed|"
                        r"hold\s+(?:it|that|off)\b(?!\s+(?:there|here|still|steady|tight|down|in\s+place|on)\b)|scratch\s+that|"
                        r"don'?t\s+give\s+(?:it|that)|do\s+not\s+give(?:\s+(?:it|that))?)\b", re.I)
_CANCEL = re.compile(r"\b(cancel(?:\s+(?:that|it|the\s+[a-z]+))?|scratch\s+that|"
                     r"hold\s+(?:it|that|off)\b(?!\s+(?:there|here|still|steady|tight|down|in\s+place|on)\b)|"
                     r"don'?t\s+give\s+(?:it|that|him\s+that|her\s+that)|do\s+not\s+give\s+(?:it|that)|belay\s+that|forget\s+that)\b", re.I)
_CANCEL_LEAD = re.compile(r"^\W*(?:(?:no|wait|actually|sorry|okay|ok|stop|hang\s+on|hold\s+on|sir|no\s+no)\W+){0,3}$", re.I)
_NO_THEN_ORDER = re.compile(r"no\s+(?:give|giving|push|pushing|draw|drawing|start|starting|administer)\b", re.I)
CANCEL_S = 30.0  # a cancellation said on its own reaches back this far, and at most two utterances


def negation(entry: Entry, text: str, other_drugs: Sequence[tuple[int, int]] = ()) -> dict | None:
    """The words that say this medication is not given, or None. `other_drugs`: the spans of the other drugs in the same
    utterance (a cancellation later in the utterance belongs to the nearest drug before it)."""
    if entry.kind != "medication" or not entry.drug.span:
        return None
    a, b = entry.drug.span
    region = entry_region(entry) or (a, b)
    s0 = max([0] + [m.end() for m in _SENT.finditer(text) if m.end() <= a])
    ends = [m.start() for m in _SENT.finditer(text) if m.start() >= region[1]]
    s1 = ends[0] if ends else len(text)
    m = _NEG_BEFORE.search(text, s0, a)
    if m and not _NO_THEN_ORDER.match(m.group(0)):  # "no give morphine" is "No, give morphine" with the comma lost
        return {"reason": "negated", "cue": m.group(1), "span": [m.start(1), m.end(1)], "where": "before"}
    m = _NEG_AFTER.match(text[region[1]:s1])
    if m:
        return {"reason": "negated", "cue": m.group(1), "span": [region[1] + m.start(1), region[1] + m.end(1)], "where": "after"}
    for m in _CANCEL.finditer(text, region[1]):
        if any(region[1] <= o[0] < m.start() for o in other_drugs):
            return None
        return {"reason": "cancelled", "cue": m.group(1), "span": [m.start(1), m.end(1)], "where": "after"}
    return None


def cancel_cue(text: str) -> dict | None:
    """An utterance that cancels what was just said: the cancel words come first (after at most a few words such as "no",
    "wait", "actually"). "the morphine" in "cancel the morphine" names the drug it is for."""
    m = _CANCEL.search(text)
    if not m or not _CANCEL_LEAD.match(text[:m.start()]):
        return None
    named = re.match(r"cancel\s+the\s+([a-z]+)", m.group(1), re.I)
    return {"cue": m.group(1), "span": [m.start(1), m.end(1)], "drug": named.group(1).lower() if named else None}
