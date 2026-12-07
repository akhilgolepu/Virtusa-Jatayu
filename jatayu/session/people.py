"""A newly described person (round 21): "the passenger is bleeding", "her husband has collapsed", "the other one".

Crews treat a second person without giving them a number. Until round 21 the next order was then carried over to the last
numbered patient, with no warning. Here a description of somebody new is a switch cue: from that point carry-over stops, and
later entries stay Unassigned until a patient is named. No patient is created and nobody is guessed.

A cue is a person noun with a determiner, a possessive or "another / other / second" ("the driver", "an old man", "her husband"),
"the other one", "the other patient", or a bare noun that opens a sentence about a person ("Passenger has a broken leg").
Not a cue:
  - a pronoun (but see round 22 below), or "the patient";
  - the words that introduce a numbered patient ("Patient one is the driver", "Patient two, her sister", "He is the driver");
  - the current patient described again by the same word or one that can mean the same person (girl, child), unless
    "other", "another" or "second" is said;
  - a bystander who reports or is spoken to ("his wife says ...", "tell the driver ...");
  - a thing ("the driver side", "the passenger door", "no other passenger").
Round 22: a numbered patient named again ends that ("Patient one is stable"), but the person described is still there. So a pronoun said
after it ("She needs morphine") may mean either, and is a cue too, until a new number is given ("Patient two": the person described, or
somebody who makes every carried-over patient a warning). With no pronoun either ("Ondansetron four milligrams") nothing in the words says
who is meant, and the entry is carried over: docs/KNOWN_LIMITS.md.
Broad on purpose: a needless cue costs the reviewer one assignment, a missed one can put a drug on the wrong person."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from jatayu.session import attribution as at
from jatayu.session.attribution import NewPerson

# words that can mean the same person share a group; a word may be in several
_GROUPS = [{"man", "guy", "gentleman", "male"}, {"woman", "lady", "female"}, {"boy", "child", "kid", "baby", "infant", "toddler", "male"},
           {"girl", "child", "kid", "baby", "infant", "toddler", "female"}, {"rider", "biker", "motorcyclist"}, {"pillion", "passenger"},
           {"cyclist", "rider"}, {"mother", "mum", "mom"}, {"father", "dad"}, {"grandmother", "grandma"}, {"grandfather", "grandpa"}]
_IRREGULAR = {"men": "man", "women": "woman", "children": "child", "ladies": "lady", "gentlemen": "gentleman", "babies": "baby",
              "wives": "wife", "casualties": "casualty"}
_NOUNS = ["passenger", "driver", "rider", "pillion", "cyclist", "biker", "motorcyclist", "pedestrian", "boy", "girl", "man", "woman", "lady",
          "gentleman", "guy", "child", "kid", "baby", "infant", "toddler", "teenager", "mother", "father", "mum", "mom", "dad", "sister",
          "brother", "son", "daughter", "husband", "wife", "uncle", "aunt", "aunty", "grandmother", "grandfather", "grandma", "grandpa",
          "cousin", "friend", "colleague", "neighbour", "neighbor", "casualty", "victim", "bystander", "worker", "conductor"]
_N = "|".join([*_IRREGULAR, *(f"{n}s?" for n in _NOUNS)])
_NEW = r"another|other|second|third|next"
_DET = rf"the|an|a|{_NEW}|one|this|that|his|her|their|my|our|two|three|both"
_MID = r"(?:(?!(?:the|an?|his|her|their|is|was|are|has|had|for|to|on|of|in|with|and|by|from|patient)\b)[\w-]+\s+){0,2}"  # "front seat", "older"
_THING = r"(?!['’]?s?\s+(?:side|seat|door|cabin|airbag|window|compartment|licen[cs]e|phone|bag)\b)"
_DESCRIBED = re.compile(rf"\b(?<!patient )(?P<det>{_DET})\s+(?P<mid>{_MID})(?P<noun>{_N})\b{_THING}", re.I)
_BARE = re.compile(rf"(?:^|[.?!;]\s*)(?P<noun>{_N})\s+(?=(?:is|has|was|needs|looks|also|not|isn'?t|trapped|unconscious|bleeding)\b)", re.I)
_ONE = re.compile(r"\b(?:the|an|this|that)\s*(?:other|next|younger|older|smaller|bigger|second|third)\s+(?:one|patient)\b(?!\s+(?:number|no)\b)"
                  r"|\banother\s+patient\b|\bthe\s+one\s+(?:with|who|under|trapped|lying|sitting)\b", re.I)
# said to or by somebody who is there but is not being treated
_REPORTS = re.compile(r"^\s*(?:also\s+|just\s+)?(?:says?|said|saying|tells?|told|reports?|reported|called|calls|thinks?|states?|confirms?|confirmed|"
                      r"mentioned|found|saw|witnessed|gave\s+us|asks?|asked|wants?|is\s+(?:here|coming|following|outside|waiting|asking|telling|"
                      r"saying|on\s+(?:his|her|the)\s+(?:way|phone))|will\s+(?:follow|come|meet|drive))\b", re.I)
_SPOKEN_TO = re.compile(r"\b(?:ask|asked|tell|told|call|phone|ring|inform|informed|update|let|thank|according\s+to|(?:speak|spoke|talk|talking|talked)\s+to|"
                        r"from|lives?\s+with|living\s+with|no|without|pass|hand|grab|fetch)\s+(?:me\s+|us\s+)?$", re.I)
# "he is the driver" describes the patient being talked about, it is nobody new
_HE_IS = re.compile(r"\b(?:he|she|it|this|that|patient)(?:['’]s|\s+is|\s+was)\s+$", re.I)
_PRONOUN = re.compile(r"\b(?:he|she|him|her|his|hers)\b", re.I)
_VERB = re.compile(r"\s*(?:is|has|was|needs|looks|also)\b", re.I)
_SENTENCE = re.compile(r"[.?!;]")


def singular(noun: str) -> str:
    w = noun.lower()
    return _IRREGULAR.get(w, w[:-1] if w.endswith("s") and w[:-1] in _NOUNS else w)


def may_be_same(a: str, b: str) -> bool:
    return a == b or any(a in g and b in g for g in _GROUPS)


@dataclass
class People:
    """What has been said about people so far: whether a patient was named, and the words that describe the last one named."""
    named: bool = False
    nouns: set[str] = field(default_factory=set)
    standing: NewPerson | None = None  # somebody new was described and no patient has been named since
    count: int = 0  # descriptions so far
    numbers: set[str] = field(default_factory=set)
    earlier: str = ""  # somebody described and never numbered, as heard; stays when a known patient is named again

    def read(self, text: str) -> list[NewPerson]:
        """The people newly described in one segment, in order. Call it once per segment, in order."""
        tags = at.find_mentions(text, 0, at.EPOCH)
        out: list[NewPerson] = []
        intro = [(m.pos, _intro_end(text, m, tags)) for m in tags]
        found = sorted([(m.start(), m.end(), m) for rx in (_DESCRIBED, _BARE, _ONE) for m in rx.finditer(text)], key=lambda x: x[:2])
        pronouns = [m for m in _PRONOUN.finditer(text) if not any(a <= m.start() < b for a, b, _ in found)]
        events = sorted([(m.pos, 0, m) for m in tags] + [(a, 1, m) for a, _, m in found] + [(m.start(), 2, m) for m in pronouns], key=lambda x: x[:2])
        last_end = -1
        for pos, kind, m in events:
            if kind == 0:
                a, b = intro[tags.index(m)]
                self.named, self.standing = True, None
                if m.patient != at.UNREAD and m.patient not in self.numbers:
                    self.numbers.add(m.patient)
                    self.earlier = ""
                self.nouns = {singular(w) for w in re.findall(rf"\b(?:{_N}|male|female)\b", text[a:b], re.I)}
                continue
            if kind == 2:
                if self.earlier and self.standing is None and not any(a <= pos < b for a, b in intro):
                    self.count += 1
                    self.standing = NewPerson(m.group(0), pos, m.end(), self.count, self.earlier)
                    out.append(self.standing)
                continue
            noun = singular(m.groupdict().get("noun") or "")
            if pos < last_end or not self.named or any(t.pos < m.end() and pos < t.end for t in tags) or any(a <= pos < b for a, b in intro):
                continue
            said_new = re.search(rf"\b(?:{_NEW})\b", m.group(0), re.I)
            if noun and not said_new and any(may_be_same(noun, n) for n in self.nouns):
                continue
            if noun and not said_new and self.standing is None and _HE_IS.search(text[:pos]):
                self.nouns.add(noun)
                continue
            if _SPOKEN_TO.search(text[:pos]) or _REPORTS.search(text[m.end():]):
                continue
            start = pos + len(m.group(0)) - len(m.group(0).lstrip(" .?!;"))
            self.count += 1
            p = NewPerson(text[start:m.end()].strip(), start, m.end(), self.count)
            out.append(p)
            self.standing, self.earlier, last_end = p, p.words, m.end()
        return out


def _intro_end(text: str, tag: at.Mention, tags: list[at.Mention]) -> int:
    """Where the words that introduce a numbered patient stop: the end of the tag's sentence, or of the next one if the tag stands
    alone ("Patient one. Driver, neck pain."), and never past the next tag."""
    limit = min([t.pos for t in tags if t.pos >= tag.end], default=len(text))
    ends = [m.start() for m in _SENTENCE.finditer(text, tag.end, limit)] + [limit]
    if re.search(r"\w", text[tag.end:ends[0]]) or len(ends) == 1:
        return ends[0]
    nxt = text[ends[0] + 1:ends[1]].lstrip()
    m = _DESCRIBED.match(nxt)
    return ends[0] if m and _VERB.match(nxt[m.end():]) else ends[1]  # "Patient one. The passenger is bleeding.": somebody else
