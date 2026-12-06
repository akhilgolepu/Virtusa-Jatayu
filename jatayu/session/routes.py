"""Spoken variants and recogniser spellings of routes, for hands-free segments (round 17, item 3).

The recogniser hears the letters of a route as words: "IM" as "I am" or "I'm", "IV" as "ivy", "by V" or "high V", and it
writes "I V" or "eye vee" for what was said. The rules extractor reads "IV", "i.v." and "intravenous" but not these. This
adapter rewrites them to the canonical code BEFORE the extractor sees the segment, without changing the extractor or the
lexicon, so rules mode and v1 dictation are untouched.

  - The rewrite keeps the text the same length (the code, padded with spaces), so every span, word offset and transcript
    position stays valid. The route field is then given the span and the words of what was actually said.
  - Words that are also ordinary English ("I am", "I'm", "am", "ivy", "a V") are read as a route only straight after a
    dose unit ("5 milligrams I am given"). Letter spellings with a gap ("I V", "eye vee", "p o") are read anywhere.
  - route_uncertain (medium) is raised when the route was read from a sound-alike word ("I am", "ivy", "by V": a guess from
    the sound), or is IM or IN (one sound apart: the recogniser writes either for the other). The reviewer sees what was
    heard next to what was read. Plain letter spellings of the other routes ("I V", "eye vee") are not flagged.
  - Nothing is guessed: no route is ever taken from the drug, and a word that could be English without a dose unit
    before it ("already", "am" elsewhere) is left alone."""
from __future__ import annotations

import re
from dataclasses import dataclass

from jatayu.models import Entry, Flag

_UNIT = (r"(?:mg|mcg|ug|g|ml|mls|units?|milligrams?|micrograms?|grams?|millilitres?|milliliters?|puffs?|drops?)")
_SEP = r"[\s\-]+"


def _letters(a: str, b: str, code: str) -> list[tuple[str, str]]:
    """'i v', 'i-v', 'eye vee'... written with a gap; the dotted forms are left to the lexicon."""
    return [(rf"\b{a}{_SEP}{b}\b", code)]


# letter spellings with a gap: read anywhere
_LETTERS: list[tuple[str, str]] = [
    *_letters("i", "v", "IV"), *_letters("eye", "(?:vee|v)", "IV"), *_letters("i", "vee", "IV"),
    *_letters("i", "m", "IM"), *_letters("eye", "(?:em|m)", "IM"), *_letters("i", "em", "IM"),
    *_letters("i", "o", "IO"), *_letters("eye", "(?:oh|o)", "IO"), *_letters("i", "oh", "IO"),
    *_letters("i", "n", "IN"), *_letters("eye", "(?:en|n)", "IN"), *_letters("i", "en", "IN"),
    *_letters("p", "o", "PO"), *_letters("pee", "(?:oh|o)", "PO"),
    *_letters("s", "l", "SL"), *_letters("ess", "(?:el|ell|l)", "SL"),
    *_letters("e", "t", "ET"), *_letters("ee", "(?:tee|tea|t)", "ET"),
    *_letters("s", "c", "SC"), (r"\bsub[\s\-]?q\b", "SC"), (r"\bsub[\s\-]cut\b", "SC"),
]
# words that are also English: only straight after a dose unit
_SOUNDS: list[tuple[str, str]] = [
    (r"i\s+am\b", "IM"), (r"i'm\b", "IM"), (r"am\b", "IM"),
    (r"ivy\b", "IV"), (r"by[\s\-]+v\b", "IV"), (r"high[\s\-]+v\b", "IV"), (r"hi[\s\-]+v\b", "IV"), (r"a[\s\-]+v\b", "IV"),
    (r"ay[\s\-]+v\b", "IV"), (r"aye[\s\-]+v\b", "IV"),
]
# whole words and written forms the lexicon lacks (not flagged: they are unambiguous)
_WORDS: list[tuple[str, str]] = [
    (r"\bintra[\s\-]venous(?:ly)?\b", "IV"), (r"\bintra[\s\-]muscular(?:ly)?\b", "IM"),
    (r"\bintra[\s\-]osseous(?:ly)?\b", "IO"), (r"\bintra[\s\-]nasal(?:ly)?\b", "IN"),
    (r"\bnebuli[sz]e\b", "NEB"), (r"\bnebuli[sz]ing\b", "NEB"),
]
_RX_LETTERS = [(re.compile(p, re.I), c) for p, c in _LETTERS]
_RX_SOUNDS = [(re.compile(rf"(?<![A-Za-z]){_UNIT}[\s,.]{{1,3}}(" + p + ")", re.I), c) for p, c in _SOUNDS]
_RX_WORDS = [(re.compile(p, re.I), c) for p, c in _WORDS]


@dataclass(frozen=True)
class Variant:
    start: int
    end: int
    code: str
    kind: str  # letters | sound | word


def normalise(text: str) -> tuple[str, list[Variant]]:
    """The segment with route variants rewritten to their code, same length; and what was rewritten."""
    found: list[Variant] = []

    def free(a: int, b: int) -> bool:
        return not any(a < v.end and v.start < b for v in found)

    for rx, code in _RX_SOUNDS:  # context-bound ones first: "I am" must not be read as the letters "I" and "am"
        for m in rx.finditer(text):
            a, b = m.start(1), m.end(1)
            if free(a, b):
                found.append(Variant(a, b, code, "sound"))
    for kind, rxs in (("word", _RX_WORDS), ("letters", _RX_LETTERS)):
        for rx, code in rxs:
            for m in rx.finditer(text):
                a, b = m.start(), m.end()
                if free(a, b):
                    found.append(Variant(a, b, code, kind))
    out = list(text)
    for v in found:
        out[v.start:v.end] = (v.code + " " * (v.end - v.start))[:v.end - v.start]
    return "".join(out), sorted(found, key=lambda v: v.start)


def apply(entry: Entry, variants: list[Variant], text: str) -> Entry:
    """Give the route field the words that were said; flag a route read from a variant or from IM / IN."""
    if entry.kind != "medication" or entry.route.value is None or entry.route.span is None:
        return entry
    f = entry.route
    hit = next((v for v in variants if v.start <= f.span[0] < v.end), None)
    flags = list(entry.flags)
    if hit is not None:
        f = f.model_copy(update={"span": (hit.start, hit.end), "raw": text[hit.start:hit.end]})
        if hit.kind == "sound" or (hit.kind == "letters" and f.value in ("IM", "IN")):
            flags.append(_flag(f.value, f.raw, variant=True))
    elif f.value == "IN" and (f.raw or "").strip(". ").lower().replace(" ", "") in ("in", "i.n"):  # M and N sound alike
        flags.append(_flag(f.value, f.raw or f.value, variant=False))
    return entry.model_copy(update={"route": f, "flags": flags})


def _flag(code: str, said: str, *, variant: bool) -> Flag:
    other = {"IM": "IN", "IN": "IM", "IV": "IB or IO", "IO": "IV"}.get(code, "another route")
    why = f"heard “{said}” and read as {code}" if variant else f"IM and IN sound alike ({said} read as {code})"
    return Flag(code="route_uncertain", field="route", severity="medium",
                message=f"Route uncertain: {why}; it could be {other}. Check the route against the audio.")
