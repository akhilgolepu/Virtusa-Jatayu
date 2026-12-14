"""Vitals, chief complaint, mechanism, injuries, age and sex read from one transcript (round 26).

These are facts for the handover (ATMIST), read from the words as heard. They never make a drug or procedure entry and
never change one: they are kept apart from the clinical entries (`session.findings`), each with the words it was read
from (a [start, end) span into the transcript as heard).

Vitals (part A): heart rate, blood pressure, respiratory rate, SpO2, temperature, blood glucose, GCS and pain score.
A vital is read only after its own word ("pressure", "sats", "sugar", "GCS", "pain" ...) or, for blood pressure, from
"N over M"; the number may be spoken ("one thirty over eighty", "ninety-four", "two point one") or written by the
recogniser ("130/80"). The unit is the one spoken, else the standard unit of that vital. Where the standard unit does not
fit the value, no unit is guessed and the vital carries `unit_not_stated` (temperature: the standard is degrees Celsius;
blood glucose has two standards, mmol/L and mg/dL: the one the value fits is used, and neither when it fits both or
none). A value outside the plausible range of its vital carries `vital_implausible`: it is a warning, the value is never
changed. A plausible value in a critical band (CRITICAL, round 27, each band with its source) carries `vital_critical`:
also a warning, never a correction.

Complaint, mechanism and injuries (part B) are free text (the words as said), not mapped to any code. An injury is an
injury word with a body site in the same clause ("deep cut to the thigh", "leg looks broken", "burns to both forearms",
"wrist fracture")."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from jatayu.normalise.text import NormalisedText, Token, normalise

Span = tuple[int, int]

VITALS = ("hr", "bp", "rr", "spo2", "temp", "glucose", "gcs", "pain")
LABEL = {"hr": "Heart rate", "bp": "Blood pressure", "rr": "Respiratory rate", "spo2": "SpO2", "temp": "Temperature",
         "glucose": "Blood glucose", "gcs": "GCS", "pain": "Pain score"}
STANDARD_UNIT = {"hr": "/min", "bp": "mmHg", "rr": "/min", "spo2": "%", "temp": "°C", "gcs": "/15", "pain": "/10"}
# plausible ranges (inclusive); outside -> vital_implausible (a warning; the value is kept as heard)
RANGE = {"hr": (20, 250), "bp_sys": (50, 260), "bp_dia": (20, 160), "rr": (4, 60), "spo2": (50, 100),
         "°C": (30, 43), "°F": (86, 109.4), "mmol/L": (1.0, 35.0), "mg/dL": (18, 630), "gcs": (3, 15), "pain": (0, 10)}
# round 27: critical bands. A plausible value inside one carries `vital_critical`: a warning to check the number (a misheard
# number can land there) and to act on it; the value is never changed. (low, high): critical if value < low or > high;
# GCS is critical at 8 or less. Sources, per band (the band is the round's; where the source draws the line elsewhere,
# that is said):
#   temp    < 35 °C            NEWS2 (Royal College of Physicians, 2017): temperature <= 35.0 °C scores 3, the highest
#           > 40 °C            hyperthermia of heat stroke: core temperature above 40 °C (Bouchama et al., N Engl J Med 2002)
#   spo2    < 90 %             WHO pulse oximetry training manual (2011): SpO2 below 90 % is hypoxaemia that needs
#                              oxygen; NEWS2 scores <= 91 % as 3
#   bp      systolic < 90      NEWS2: systolic <= 90 mmHg scores 3
#           systolic > 200     the round's band; ACC/AHA 2017 hypertension guideline calls > 180 a severe elevation and
#                              NEWS2 scores >= 220 as 3
#   hr      < 40 or > 140      NEWS2: <= 40 and >= 131 score 3 (the round's upper band is higher)
#   rr      < 8 or > 30        NEWS2: <= 8 and >= 25 score 3 (the round's upper band is higher)
#   gcs     <= 8               ATLS (American College of Surgeons, 10th ed.): GCS 8 or less, secure the airway
#   glucose < 70 mg/dL, < 3.9 mmol/L   ADA Standards of Care: level 1 hypoglycaemia is below 70 mg/dL (3.9 mmol/L)
CRITICAL = {"°C": (35, 40), "°F": (95, 104), "spo2": (90, None), "bp_sys": (90, 200), "hr": (40, 140), "rr": (8, 30),
            "mg/dL": (70, None), "mmol/L": (3.9, None)}

# the word that names a vital; the number follows it (after at most a few filler words)
_KEYWORD = {
    "bp": r"blood\s+pressure|b\.?\s?p\.?|pressure",
    "hr": r"heart\s+rate|pulse\s+rate|pulse|h\.?\s?r\.?",
    "rr": r"resp(?:iratory)?\s*rate|respirate|resps|respirations?|respiration\s+rate|r\.?\s?r\.?|breathing\s+rate|breathing(?:\s+at)?",
    "spo2": r"o2\s+sats?|oxygen\s+sat(?:uration)?s?|sp\s?o2|sats?|saturations?|saturating|pulse\s+ox|sets",
    "temp": r"temperature|temp",
    "glucose": r"blood\s+sugar|blood\s+glucose|sugar|glucose|b\.?\s?m\.?|cbg|grbs|rbs|bsl",
    "gcs": r"g\.?\s?c\.?\s?s\.?|glasgow(?:\s+coma)?(?:\s+scale|\s+score)?",
    "pain": r"pain\s*score|pain|paint",
}
# the recogniser may glue the number to the word ("GCS14", "SATS90", "BP85 over 50"): a digit may follow the keyword
_KEY_RE = {k: re.compile(rf"\b(?:{v})(?![A-Za-z_])", re.I) for k, v in _KEYWORD.items()}
_GLUED = re.compile(r"^([a-z]+)(\d+(?:\.\d+)?)$")
_FILLER = {"is", "was", "of", "at", "about", "around", "roughly", "approximately", "now", "reading", "level", "score",
           "rate", "'s", "s", "currently", "only", "just", "down", "up", "to", "are", "were", "on", "be", "maybe", "still"}
_TIME_WORDS = {"minute", "minutes", "min", "mins", "hour", "hours", "hrs", "day", "days", "second", "seconds", "week",
               "weeks", "year", "years", "ago", "o'clock", "litres", "liters", "litre", "liter", "l"}
_DRUG_UNITS = {"mg", "milligram", "milligrams", "mcg", "microgram", "micrograms", "g", "gram", "grams", "ml", "mil",
               "mils", "millilitre", "millilitres", "milliliter", "milliliters", "units", "unit", "iu"}


@dataclass
class Finding:
    kind: str  # vital | complaint | mechanism | injury | age | sex
    type: str  # vital: one of VITALS; otherwise the kind
    span: Span  # [start, end) in the transcript as heard
    words: str  # the words it was read from
    value: float | None = None  # vital value (systolic for bp); age in years
    value2: float | None = None  # diastolic
    unit: str | None = None
    unit_source: str | None = None  # spoken | standard | None
    text: str | None = None  # free text (complaint, mechanism, injury, sex)
    site: str | None = None  # injury body site, as said
    warnings: list[dict] = field(default_factory=list)  # {code, message}

    def as_dict(self) -> dict:
        d = asdict(self)
        d["span"] = list(self.span)
        return d

    def display(self) -> str:
        if self.kind != "vital":
            return self.text or self.words
        v = lambda x: f"{x:g}"  # noqa: E731
        if self.type == "bp":
            val = f"{v(self.value)}/{v(self.value2)}" if self.value2 is not None else v(self.value)
        else:
            val = v(self.value)
        unit = f" {self.unit}" if self.unit and not self.unit.startswith("/") else (self.unit or "")
        if self.type in ("gcs", "pain"):
            unit = self.unit or ""
        return f"{LABEL[self.type]} {val}{unit}"


def _plain(text: str) -> str:
    """Same length as the text: hyphens between letters become spaces ("ninety-four" -> "ninety four"), so every
    position still points into the transcript as heard."""
    return re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z])", " ", text)


def _warn(code: str, message: str) -> dict:
    return {"code": code, "message": message}


# ---- vitals -------------------------------------------------------------------------------------------------------
def _is_word_number(nt: NormalisedText, t: Token) -> bool:
    return t.kind == "number" and not any(c.isdigit() for c in nt.raw[t.raw_start:t.raw_end])


def _number_at(nt: NormalisedText, i: int) -> tuple[float, int] | None:
    """The value of the number starting at token i and the index after it. "one thirty" (two spoken numbers, the first
    one or two, the second 10-99) is one hundred and thirty, as said for blood pressure and pulse."""
    toks = nt.tokens
    if i >= len(toks) or toks[i].kind != "number":
        return None
    a = toks[i]
    if (i + 1 < len(toks) and toks[i + 1].kind == "number" and _is_word_number(nt, a) and _is_word_number(nt, toks[i + 1])
            and a.value in (1, 2) and 10 <= toks[i + 1].value <= 99 and float(toks[i + 1].value).is_integer()):
        return a.value * 100 + toks[i + 1].value, i + 2
    return a.value, i + 1


def _first_token_from(nt: NormalisedText, pos: int) -> int:
    return next((k for k, t in enumerate(nt.tokens) if t.raw_start >= pos), len(nt.tokens))


def _skip_filler(nt: NormalisedText, k: int, limit: int = 3) -> int:
    n = 0
    while k < len(nt.tokens) and n < limit and (nt.tokens[k].text in _FILLER or nt.tokens[k].text in (":", ",", "-")):
        k += 1
        n += 1
    return k


def _word(nt: NormalisedText, k: int) -> str:
    return nt.tokens[k].text if k < len(nt.tokens) else ""


def _words(nt: NormalisedText, k: int, n: int) -> list[str]:
    return [t.text for t in nt.tokens[k:k + n]]


def _spoken_unit(vital: str, nt: NormalisedText, k: int) -> tuple[str | None, int]:
    """A unit said right after the value; returns (unit, index after it)."""
    w = _words(nt, k, 4)
    if vital == "spo2" and w[:1] in (["percent"], ["%"], ["per"]):
        return "%", k + (2 if w[:2] == ["per", "cent"] else 1)
    if vital == "temp":
        if w[:1] in (["degrees"], ["degree"]):
            if len(w) > 1 and w[1] in ("celsius", "centigrade", "c"):
                return "°C", k + 2
            if len(w) > 1 and w[1] in ("fahrenheit", "f"):
                return "°F", k + 2
            return None, k + 1
        if w[:1] in (["celsius"], ["centigrade"], ["c"]):
            return "°C", k + 1
        if w[:1] in (["fahrenheit"], ["f"]):
            return "°F", k + 1
    if vital == "glucose":
        if w[:1] in (["mmol"], ["millimoles"], ["millimole"], ["mm"]):
            return "mmol/L", k + (3 if w[1:3] in (["per", "litre"], ["per", "liter"]) else 2 if w[1:2] in (["/"], ["l"]) else 1)
        if w[:1] in (["mg"], ["milligrams"], ["milligram"]) and (len(w) > 1 and w[1] in ("per", "/", "dl", "deciliter", "decilitre")):
            return "mg/dL", k + (3 if w[1] in ("per", "/") else 2)
        if w[:1] in (["mg"], ["milligrams"]):
            return "mg/dL", k + 1
    if vital in ("hr", "rr") and (w[:2] in (["a", "minute"], ["per", "minute"], ["/", "min"], ["per", "min"]) or w[:1] in (["bpm"],)):
        return "/min", k + (1 if w[:1] == ["bpm"] else 2)
    if vital == "rr" and w[:3] in (["breaths", "a", "minute"], ["breaths", "per", "minute"]):
        return "/min", k + 3
    if vital == "bp" and w[:1] in (["mmhg"], ["millimetres"], ["millimeters"]):
        return "mmHg", k + (3 if w[1:3] == ["of", "mercury"] else 1)
    if vital == "gcs" and w[:2] in (["out", "of"], ["/", "15"]) and (w[:2] == ["/", "15"] or w[2:3] == ["15"]):
        return "/15", k + (2 if w[:1] == ["/"] else 3)
    if vital == "pain" and (w[:3] == ["out", "of", "10"] or w[:2] == ["/", "10"]):
        return "/10", k + (2 if w[:1] == ["/"] else 3)
    return None, k


def _unit(vital: str, value: float, spoken: str | None) -> tuple[str | None, str | None, list[dict]]:
    if spoken:
        return spoken, "spoken", []
    if vital == "temp":
        lo, hi = RANGE["°C"]
        if lo - 5 <= value <= hi + 2:
            return "°C", "standard", []
        return None, None, [_warn("unit_not_stated", f"Temperature {value:g} with no unit said: it does not fit degrees "
                                                     "Celsius (the standard), so no unit is given. Check the unit.")]
    if vital == "glucose":
        mmol = RANGE["mmol/L"][0] <= value <= 20
        mg = 40 <= value <= RANGE["mg/dL"][1]
        if mmol and not mg:
            return "mmol/L", "standard", []
        if mg and not mmol:
            return "mg/dL", "standard", []
        return None, None, [_warn("unit_not_stated", f"Blood glucose {value:g} with no unit said: it fits "
                                                     f"{'both mmol/L and mg/dL' if mmol and mg else 'neither mmol/L nor mg/dL'}"
                                                     ", so no unit is given. Check the unit.")]
    return STANDARD_UNIT[vital], "standard", []


def _plausible(vital: str, value: float, value2: float | None, unit: str | None) -> list[dict]:
    def out(key, v, name):
        lo, hi = RANGE[key]
        if not lo <= v <= hi:
            return [_warn("vital_implausible", f"{name} {v:g}{(' ' + unit) if unit and not unit.startswith('/') else ''} is "
                                               f"outside the plausible range ({lo:g}-{hi:g}): check it (not changed).")]
        return []
    if vital == "bp":
        w = out("bp_sys", value, "Systolic pressure")
        if value2 is not None:
            w += out("bp_dia", value2, "Diastolic pressure")
            if value2 >= value:
                w.append(_warn("vital_implausible", f"Blood pressure {value:g}/{value2:g}: the second number is not below "
                                                    "the first: check it (not changed)."))
        return w
    if vital == "temp":
        return out(unit, value, "Temperature") if unit in ("°C", "°F") else []
    if vital == "glucose":
        return out(unit, value, "Blood glucose") if unit in ("mmol/L", "mg/dL") else []
    return out(vital, value, LABEL[vital])


def _critical(vital: str, value: float, unit: str | None) -> list[dict]:
    """vital_critical for a value in a critical band (see CRITICAL). Called only for a plausible value."""
    if vital == "gcs":
        bad = value <= 8
        band = "8 or less"
    else:
        key = {"temp": unit, "glucose": unit, "bp": "bp_sys"}.get(vital, vital)
        if key not in CRITICAL:
            return []  # pain; a temperature or glucose with no unit (it already says the unit is not stated)
        lo, hi = CRITICAL[key]
        bad = value < lo or (hi is not None and value > hi)
        band = f"below {lo:g}" + (f" or above {hi:g}" if hi is not None else "")
    if not bad:
        return []
    name = "Systolic pressure" if vital == "bp" else LABEL[vital]
    u = f" {unit}" if unit and not unit.startswith("/") else ""
    return [_warn("vital_critical", f"{name} {value:g}{u} is in the critical band ({band}): check the number, then act on "
                                    "it (not changed).")]


def _vital_after(vital: str, nt: NormalisedText, key: re.Match) -> Finding | None:
    k = _skip_filler(nt, _first_token_from(nt, key.end()))
    got = _number_at(nt, k)
    if got is None:
        return None
    value, j = got
    nxt = _word(nt, j)
    if nxt in _TIME_WORDS or nxt in _DRUG_UNITS:  # "pain for 20 minutes", "glucose 10 grams"
        return None
    if vital in ("glucose",) and nxt in ("percent", "%"):  # glucose 10 % is a drug, not a reading
        return None
    if vital == "spo2" and nxt in ("litres", "liters", "l"):
        return None
    value2 = None
    if vital == "bp":
        if nxt in ("over", "/"):
            got2 = _number_at(nt, j + 1)
            if got2 is None:
                return None
            value2, j = got2
        else:
            return None  # a pressure with one number is not read ("pressure 90" may be systolic or a mean)
    if vital == "gcs" and _word(nt, j) in ("e", "v", "m"):  # "GCS E3 V4 M6": the components are not summed here
        return None
    spoken, end = _spoken_unit(vital, nt, j)
    if vital == "rr" and spoken is None and key.group(0).lower().startswith("breathing") and _words(nt, j, 2) not in (
            ["a", "minute"], ["per", "minute"]):
        return None  # "breathing 2 litres" or "breathing fine": only "breathing N a minute" is a rate
    word = key.group(0).lower()
    if vital == "pain" and spoken is None and not re.match(r"pain\s*score", word) and value > 10:
        return None  # "pain 20" is not a score out of ten unless it is said to be
    # the recogniser's spellings (round 26 fix 2): "paint 3 out of 10" only with "out of 10"; "sets 94" only for 50-100
    if word == "paint" and spoken != "/10":
        return None
    if word == "sets" and not (50 <= value <= 100 and spoken in (None, "%")):
        return None
    unit, usrc, warns = _unit(vital, value, spoken)
    plaus = _plausible(vital, value, value2, unit)
    warns += plaus or _critical(vital, value, unit)
    last = nt.tokens[end - 1] if end > 0 else nt.tokens[j - 1]
    span = (key.start(), last.raw_end)
    return Finding("vital", vital, span, nt.raw[span[0]:span[1]], value, value2, unit, usrc, warnings=warns)


def _bare_bp(nt: NormalisedText, taken: list[Span]) -> list[Finding]:
    """ "one thirty over eighty" with no word before it: two numbers joined by "over" or "/", the first 60-260 and the
    second 30-160 and lower."""
    out = []
    k = 0
    toks = nt.tokens
    while k < len(toks):
        got = _number_at(nt, k)
        if got and _word(nt, got[1]) in ("over", "/"):
            got2 = _number_at(nt, got[1] + 1)
            if got2:
                a, b = got[0], got2[0]
                span = (toks[k].raw_start, toks[got2[1] - 1].raw_end)
                nxt = _word(nt, got2[1])
                if (60 <= a <= 260 and 30 <= b <= 160 and b < a and nxt not in _TIME_WORDS | _DRUG_UNITS
                        and not any(s[0] < span[1] and span[0] < s[1] for s in taken)):
                    spoken, end = _spoken_unit("bp", nt, got2[1])
                    unit, usrc, warns = _unit("bp", a, spoken)
                    plaus = _plausible("bp", a, b, unit)
                    warns += plaus or _critical("bp", a, unit)
                    span = (span[0], toks[end - 1].raw_end)
                    out.append(Finding("vital", "bp", span, nt.raw[span[0]:span[1]], a, b, unit, usrc, warnings=warns))
                    k = end
                    continue
        k += 1
    return out


def _unglue(nt: NormalisedText) -> NormalisedText:
    """ "gcs14" -> "gcs" + 14, with the positions of each part in the transcript."""
    out = []
    for t in nt.tokens:
        m = _GLUED.match(t.text) if t.kind == "word" else None
        if m:
            cut = t.raw_start + len(m.group(1))
            out += [Token(m.group(1), t.raw_start, cut, "word"), Token(m.group(2), cut, t.raw_end, "number", float(m.group(2)))]
        else:
            out.append(t)
    return NormalisedText(nt.raw, out)


def read_vitals(text: str) -> list[Finding]:
    plain = _plain(text)
    nt = _unglue(NormalisedText(text, normalise(plain).tokens))
    found: list[Finding] = []
    for vital, rx in _KEY_RE.items():
        for m in rx.finditer(plain):
            if any(f.span[0] <= m.start() < f.span[1] for f in found):
                continue
            if vital == "hr" and re.search(r"\bno\s+$", plain[max(0, m.start() - 4):m.start()], re.I):
                continue  # "no pulse" is a finding, not a rate
            f = _vital_after(vital, nt, m)
            if f is not None and not any(g.span[0] < f.span[1] and f.span[0] < g.span[1] for g in found):
                found.append(f)
    found += _bare_bp(nt, [f.span for f in found])
    return sorted(found, key=lambda f: f.span)


# ---- complaint, mechanism, injuries, age, sex -------------------------------------------------------------------
_SIDE = r"(?:(?:left|right|both|his|her|the|their|upper|lower)\s+){0,3}"
_SITE_WORDS = (r"head|scalp|forehead|face|eyes?|jaw|nose|mouth|ears?|neck|chest|ribs?|abdomen|stomach|belly|back|spine|"
               r"pelvis|hips?|groin|buttocks?|shoulders?|collarbone|clavicle|arms?|forearms?|elbows?|wrists?|hands?|"
               r"fingers?|thumbs?|legs?|thighs?|femur|knees?|shins?|calf|calves|ankles?|feet|foot|toes?|heels?")
_SITE = rf"{_SIDE}(?:{_SITE_WORDS})\b"
_INJ = (r"(?:deep\s+|bad\s+|large\s+|small\s+|open\s+|minor\s+|severe\s+|nasty\s+|superficial\s+|partial\s+|full\s+)?"
        r"(?:cuts?|lacerations?|wounds?|gash(?:es)?|fractures?|breaks?|burns?|bruis(?:e|es|ing)|abrasions?|grazes?|"
        r"swelling|deformity|dislocation|puncture(?:\s+wound)?|stab\s+wound|crush\s+injury|injury|injuries|"
        r"bleeding|bleed|amputation)")
_INJURY_RES = [
    re.compile(rf"\b{_INJ}\s+(?:to|on|over|of|in|across)\s+(?P<site>{_SITE})", re.I),  # deep cut to the thigh
    re.compile(rf"\b(?P<site>{_SITE})\s+(?:looks?|looked|is|seems|appears)\s+(?:\w+\s+)?(?:broken|fractured|deformed|"
               r"swollen|dislocated|burnt|burned|crushed|cut)\b", re.I),  # leg looks broken
    re.compile(rf"\b(?:broken|fractured|deformed|swollen|dislocated|burnt|burned|crushed|injured|bleeding)\s+(?P<site>{_SITE})",
               re.I),  # broken wrist
    re.compile(rf"\b(?P<site>{_SITE})\s+{_INJ}\b", re.I),  # wrist fracture, head wound, scalp laceration
    re.compile(rf"\bbleeding\s+from\s+(?:the\s+|his\s+|her\s+)?(?P<site>{_SITE})", re.I),
]
_COMPLAINTS = re.compile(
    r"\b(?:complaining\s+of\s+[\w\s]+?(?=[.,;]|$)|c/o\s+[\w\s]+?(?=[.,;]|$)|"
    rf"(?:central\s+|severe\s+|crushing\s+)?(?:{_SITE_WORDS}|abdominal|back|tummy)\s+pain|headache|"
    r"short(?:ness)?\s+of\s+breath|breathing\s+fast|difficulty\s+breathing|struggling\s+to\s+breathe|not\s+breathing|"
    r"wheez(?:y|ing)|throat\s+feels\s+tight|unresponsive|not\s+responding|unconscious|no\s+pulse|cardiac\s+arrest|"
    r"seizures?|fitting|post[- ]ictal|collapsed|vomiting|dizzy|confused|sweating|pinpoint\s+pupils|"
    r"(?:in\s+)?a\s+lot\s+of\s+pain|severe\s+pain|(?:severe\s+)?allergic\s+reaction|chest\s+tightness|palpitations|snoring\s+breathing)\b", re.I)
_MECHANISMS = re.compile(
    r"\b(?:fell\s+(?:from|off|down)\s+(?:a|the|his|her)?\s*[\w]+|fall\s+from\s+(?:a|the)?\s*\w+|(?:after\s+)?a\s+fall(?:\s+(?:from|off|down)\s+(?:a|the)\s+\w+)?|"
    r"road\s+(?:traffic\s+)?(?:accident|collision|crash)|rta|car\s+(?:crash|accident)|(?:motor)?bike\s+(?:crash|accident)|"
    r"hit\s+by\s+(?:a|the)\s+\w+|collision|head[- ]on|rolled\s+over|wasp\s+sting|bee\s+sting|stung|house\s+fire|fire|"
    r"stabbed|stab\s+wound|assault(?:ed)?|punched|beaten|gunshot|overdose|took\s+an\s+overdose|hanging|drowning|"
    r"electrocuted|electric\s+shock|dog\s+bite|crushed|trapped)\b", re.I)
_SEX = re.compile(r"\b(male|female|man|woman|boy|girl|lady|gentleman|gent)\b", re.I)
_SEX_OF = {"male": "male", "man": "male", "boy": "male", "gentleman": "male", "gent": "male",
           "female": "female", "woman": "female", "girl": "female", "lady": "female"}
_DECADES = {"twenties": 20, "thirties": 30, "forties": 40, "fifties": 50, "sixties": 60, "seventies": 70,
            "eighties": 80, "nineties": 90}
_AGE_DECADE = re.compile(r"\b(?:in\s+(?:his|her|their)\s+)?(?:early\s+|mid\s+|late\s+)?(twenties|thirties|forties|fifties|sixties|"
                         r"seventies|eighties|nineties)\b", re.I)
_AGE_YEARS = re.compile(r"(?P<num>[\w\s-]{1,30}?)\s*[- ]?\s*years?[- ]old|aged\s+(?P<aged>[\w\s-]{1,20}?)(?=[.,;]|$|\s+(?:with|and|who))",
                        re.I)


def _num_before(text: str, plain: str, start: int, end: int) -> tuple[float, int] | None:
    """The last number said in plain[start:end] and its position."""
    nt = normalise(plain[start:end])
    nums = [t for t in nt.tokens if t.kind == "number"]
    if not nums:
        return None
    return nums[-1].value, start + nums[-1].raw_start


def read_people(text: str) -> list[Finding]:
    """Age and sex said about a patient ("a girl, about twelve", "Male, thirties", "a sixty year old")."""
    plain = _plain(text)
    out: list[Finding] = []
    for m in _SEX.finditer(plain):
        out.append(Finding("sex", "sex", (m.start(), m.end()), text[m.start():m.end()], text=_SEX_OF[m.group(1).lower()]))
    for m in _AGE_YEARS.finditer(plain):
        grp = "num" if m.group("num") is not None else "aged"
        got = _num_before(text, plain, m.start(grp), m.end(grp))
        if got and 0 < got[0] < 120:
            span = (got[1], m.end())
            out.append(Finding("age", "age", span, text[span[0]:span[1]], value=got[0], text=f"{got[0]:g} years"))
    for m in _AGE_DECADE.finditer(plain):
        span = (m.start(), m.end())
        out.append(Finding("age", "age", span, text[span[0]:span[1]], value=None, text=text[span[0]:span[1]]))
    # "Male, fifty-five" / "a girl, about twelve" / "a man of about forty": a number said right after the sex word
    for s in [f for f in out if f.kind == "sex"]:
        tail = re.match(r"\s*,?\s*(?:of\s+)?(?:about|around|roughly|approximately|aged)?\s*(?P<n>[\w\s-]{1,25}?)(?=[.,;]|$|\s+(?:with|and|who|wasp|after))",
                        plain[s.span[1]:])
        if tail and not any(f.kind == "age" for f in out if abs(f.span[0] - s.span[1]) < 30):
            st = s.span[1] + tail.start("n")
            got = _num_before(text, plain, st, s.span[1] + tail.end("n"))
            if got and 1 <= got[0] < 110 and normalise(plain[st:s.span[1] + tail.end("n")]).tokens[0].kind == "number":
                span = (got[1], s.span[1] + tail.end("n"))
                out.append(Finding("age", "age", span, text[span[0]:span[1]], value=got[0], text=f"{got[0]:g} years"))
    return out


def read_injuries(text: str) -> list[Finding]:
    plain = _plain(text)
    out: list[Finding] = []
    for rx in _INJURY_RES:
        for m in rx.finditer(plain):
            lead = re.match(r"(?:the|his|her|their)\s+", plain[m.start():m.end()], re.I)
            span = (m.start() + (lead.end() if lead else 0), m.end())
            if any(f.span[0] < span[1] and span[0] < f.span[1] for f in out):
                continue
            site = re.sub(r"^(?:the|his|her|their)\s+", "", text[m.start("site"):m.end("site")], flags=re.I)
            out.append(Finding("injury", "injury", span, text[span[0]:span[1]], text=text[span[0]:span[1]], site=site))
    return out


def read_complaints(text: str, injuries: list[Finding]) -> list[Finding]:
    plain = _plain(text)
    out = []
    for m in _COMPLAINTS.finditer(plain):
        span = (m.start(), m.end())
        if any(f.span[0] < span[1] and span[0] < f.span[1] for f in injuries + out):
            continue
        out.append(Finding("complaint", "complaint", span, text[span[0]:span[1]], text=text[span[0]:span[1]].strip()))
    return out


def read_mechanisms(text: str, taken: list[Finding]) -> list[Finding]:
    plain = _plain(text)
    out = []
    for m in _MECHANISMS.finditer(plain):
        span = (m.start(), m.end())
        if any(f.span[0] < span[1] and span[0] < f.span[1] for f in taken + out):
            continue
        out.append(Finding("mechanism", "mechanism", span, text[span[0]:span[1]], text=text[span[0]:span[1]].strip()))
    return out


def read(text: str) -> list[Finding]:
    """Every finding in one transcript, in the order said. Vitals first claim their words; an injury or complaint never
    reuses the words of a vital ("pain six out of ten" is a pain score, not a complaint)."""
    if not text or not text.strip():
        return []
    vitals = read_vitals(text)
    injuries = [f for f in read_injuries(text) if not _overlaps(f, vitals)]
    complaints = [f for f in read_complaints(text, injuries) if not _overlaps(f, vitals)]
    mechanisms = [f for f in read_mechanisms(text, injuries + complaints) if not _overlaps(f, vitals)]
    people = [f for f in read_people(text) if not _overlaps(f, vitals)]
    return sorted(vitals + injuries + complaints + mechanisms + people, key=lambda f: f.span)


def _overlaps(f: Finding, others: list[Finding]) -> bool:
    return any(g.span[0] < f.span[1] and f.span[0] < g.span[1] for g in others)
