"""What the review screen shows about an entry (round 19, part A): an info label on every entry, a warning only on some.

INFO LABEL (always there, never hidden, not a warning): how the patient was found (named, carried over and how many
seconds after the patient was named, unassigned, set by the reviewer), the intent, and the required values not stated.

WARNING (the entry needs a look): every high or medium flag and every code in ALWAYS, except
  intent_unclear    on most entries, so it says nothing about which one is wrong. It is in the info label;
  field_missing     an empty field is visible on the card, and confirm is blocked until it is filled or marked unknown.
                    But a number with no unit is a warning (dose_without_unit): the words after the number were misheard
                    ("25-minute rinse", "0.3 nitrams"), so the number, the drug and the patient beside them may be too;
  patient_assumed   a carried-over patient is a warning only if more than one patient may be present in the session: two
                    patients were named, or a tag was heard whose number could not be read. With one patient named and no
                    unread tag there is nobody else to confuse them with, and the info label says it was carried over;
  patient_unassigned, patient_unclear   (round 20) no patient was recorded, so none is wrong. The entry stands in the
                    Unassigned section, and it cannot be confirmed until the reviewer has assigned it;
  low_asr_confidence, route_uncertain   (round 20) the words were unsure. On the four scene sets these pointed at wrong
                    entries less often than an entry picked at random would (25% and 24% against 30%).
The last four are shown on the card as information, with their message. In all four sets none of them was the only warning
on a dangerous error, alone or together (eval/r20_policy.py). possible_duplicate, sound_alike_drug and dose_out_of_range meet
the same test and stay warnings: see KEPT in that file.
The confirm gate does not depend on this: a carried-over patient, an unassigned one and an unclear intent are still
settled by the reviewer before the entry can be confirmed.

The choice about carry-over was made on dev-A, dev-B and blind v1 by the sweep in eval/r19_policy.py. Warning only on "signs of a switch"
(an old tag, a switch phrase, a high-alert drug) let wrong-patient entries through: crews switch patients with no cue."""
from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import datetime

from jatayu.session import attribution as at
from jatayu.session.people import People

ALWAYS = {"possible_duplicate", "patient_assumed", "time_mismatch", "time_unclear"}
INFO_ONLY = {"intent_unclear", "field_missing", "patient_unassigned", "patient_unclear", "low_asr_confidence", "route_uncertain"}

# "patient" (or what the recogniser writes for it) followed by a word that is no number: "patient treat", "Haitian tube".
# "the patient ..." is ordinary speech, and so is a verb after it.
_TAGLIKE = re.compile(r"(?<!the )(?<!this )(?<!our )(?<!that )(?<!a )(?<!your )\b(?:patients?|patience|haitian)[\s,-]+(\w+)", re.I)
# "patient once" is a garbled "patient one": no evidence of a SECOND patient
_NOT_ANOTHER = {"on", "once", "ones", "one", "when", "won", "wan", "1", "is", "was", "has", "had", "in", "with", "and", "again", "now", "a",
                "number", "no"}
_T = datetime(2026, 1, 1)  # find_mentions needs a time; only the positions are used here


def unread_tag(text: str) -> bool:
    """A patient was named whose number could not be read, and it is not just a garbled "patient one"."""
    found = at.find_mentions(text, 0, _T)
    if any(m.patient == at.UNREAD for m in found):
        return True
    return any(m.group(1).lower() not in _NOT_ANOTHER and not any(f.pos <= m.start() < f.end for f in found)
               for m in _TAGLIKE.finditer(text))


# round 24. How "patient one" is misheard, and what follows "patient" in ordinary speech.
_LIKE_ONE = {"on", "once", "ones", "one", "when", "won", "wan", "1"}
_ORDINARY = (_NOT_ANOTHER - _LIKE_ONE) | {
    "looks", "looking", "says", "said", "reports", "states", "denies", "feels", "seems", "needs", "still", "also", "not", "complains", "complaining", "stable",
    "conscious", "unconscious", "awake", "alert", "breathing", "responding", "the", "to", "will", "can", "does", "did", "just", "getting", "became", "are"}


def may_name_another(text: str, patient: str | None) -> bool:
    """A patient's name that was not read and may be somebody else's than `patient`. "Patient once" is a misheard "patient one": somebody else
    unless the patient is P1."""
    found = at.find_mentions(text, 0, _T)
    return any(w not in _ORDINARY and not (w in _LIKE_ONE and patient == "P1") and not any(f.pos <= m.start() < f.end for f in found)
               for m in _TAGLIKE.finditer(text) for w in [m.group(1).lower()])


# said about a second dose. Not: "patient one again", "say again", "hold this for a second", "second patient", "no more", "more than"
_REPEAT = re.compile(r"\b(?:(?<!say )again|another|(?<!for a )(?<!in a )(?<!just a )(?<!wait a )(?<!one )second(?!\s+patient)|repeat(?:ed|ing)?"
                     r"|(?<!no )more(?!\s+than))\b", re.I)


def repeat_cue(text: str) -> bool:
    tags = at.find_mentions(text, 0, _T)
    return any(not (m.group(0).lower() == "again" and any(0 <= m.start() - t.end <= 2 for t in tags)) for m in _REPEAT.finditer(text))


def two_doses(p: at.Prior, basis: at.Basis, seg: int, pos: int, texts: Mapping[int, str]) -> bool:
    """Whether what was said between an entry and its repeat speaks against joining them."""
    said = at.said_between(p, seg, pos, texts)
    return repeat_cue(said) or (basis != "explicit" and may_name_another(said, p.patient))


_SOMEBODY = re.compile(r"\b(?:both|all|each|every|two|three|four|several|other|another|next)\s+(?:of\s+the\s+|the\s+)?patients?\b"
                       r"|\bfor\s+the\s+(?:other|next)\s+one\b", re.I)


def names_somebody(text: str) -> bool:
    """A patient tag, a garbled one, or words that say there is more than one patient."""
    return bool(at.find_mentions(text, 0, _T) or _TAGLIKE.search(text) or _SOMEBODY.search(text))


def more_than_one_patient(transcripts: list[str | None]) -> bool:
    """Two patients named in the session, or a tag that may be a second one."""
    texts = [t or "" for t in transcripts]
    named = {m.patient for t in texts for m in at.find_mentions(t, 0, _T)} - {at.UNREAD}
    return len(named) > 1 or any(unread_tag(t) for t in texts)


_PEOPLE = (r"passenger|driver|rider|pillion|cyclist|biker|pedestrian|boy|girl|man|woman|lady|gentleman|guy|child|kid|baby|infant|toddler|"
           r"mother|father|mum|dad|sister|brother|son|daughter|husband|wife|casualty|victim")
# somebody described and not numbered: "the passenger is bleeding", "one woman with a head wound", "back to the boy", "the other one"
_DESCRIBED = re.compile(rf"\b(?:the|another|other|(?<!patient )one|second|third)\s+(?:\w+\s+){{0,2}}(?:{_PEOPLE})\b|\b(?:men|women|boys|girls|children|casualties|victims|wounded)\b"
                        r"|\bthe\s+other\s+one\b", re.I)


def only_patient(transcripts: list[str | None]) -> str | None:
    """The one patient of the session, if exactly one was named and nothing that was said points to another: no tag that could
    not be read, no "other patient", nobody described without a number. Broad on purpose: a needless hit (the driver who is
    patient one) costs the reviewer the shortcut, a miss could put a second person's entries on the first."""
    texts = [t or "" for t in transcripts]
    named = {m.patient for t in texts for m in at.find_mentions(t, 0, _T)}
    if len(named) != 1 or more_than_one_patient(texts) or any(_SOMEBODY.search(t) or _DESCRIBED.search(t) for t in texts):
        return None
    people = People()
    if any([people.read(t) for t in texts]):  # round 21: "her husband has collapsed" is another person too, "his wife says ..." is not
        return None
    return named.pop()


def warnings(flags: list[dict], several: bool, number_without_unit: bool = False) -> list[str]:
    """The codes that make this entry a warning, from the flags that still apply after review."""
    out = [f["code"] for f in flags if f["code"] not in INFO_ONLY and (f["severity"] in ("high", "medium") or f["code"] in ALWAYS)
           and (f["code"] != "patient_assumed" or several)]
    if number_without_unit:
        out.append("dose_without_unit")
    return out


def info_label(basis: str, carry_over: dict | None, intent: str, missing: list[str]) -> dict:
    return {"basis": basis, "named_s_ago": carry_over["gap_s"] if basis == "carry_over" and carry_over else None,
            "intent": intent, "not_stated": missing}
