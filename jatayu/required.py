"""Required-field confirm gate (evaluator round 13, authorised in round 15).

An entry cannot be confirmed, and an incident cannot be exported (JSON bundle or PDF), while a required field of a
standing entry is missing ("not stated") unless the responder has explicitly marked that field "unknown". Marking is
its own audit event (`mark_unknown`), so the choice is in the hash chain. A tick on a field_missing flag is no longer
enough on its own.

Required fields: a medication needs drug, dose, unit, route and time; a procedure needs its name and time. Time is
filled from the capture clock when not spoken, so it is missing only if someone blanks it. A procedure's detail is
optional."""
from __future__ import annotations

from jatayu.models import Entry

REQUIRED: dict[str, tuple[str, ...]] = {
    "medication": ("drug", "dose_value", "dose_unit", "route", "time"),
    "procedure": ("procedure", "time"),
}
# Can be marked "unknown". A procedure with no name, or an entry with no time, is edited or rejected instead: a time is
# never left blank (the capture clock is the fallback), and "an unknown procedure" records nothing.
MARKABLE: dict[str, tuple[str, ...]] = {"medication": ("drug", "dose_value", "dose_unit", "route"), "procedure": ()}
LABELS = {"drug": "drug", "dose_value": "dose", "dose_unit": "unit", "route": "route", "time": "time",
          "procedure": "procedure"}


def empty_required(entry: Entry) -> list[str]:
    """Required fields with no value, in display order."""
    out = []
    for name in REQUIRED[entry.kind]:
        f = getattr(entry, name, None)
        v = None if f is None else f.value
        if v is None or (isinstance(v, str) and not v.strip()):
            out.append(name)
    return out


def unresolved(entry: Entry, unknown: list[str] | set[str]) -> list[str]:
    """Required fields that are empty and not explicitly marked unknown: these block confirm and export."""
    return [n for n in empty_required(entry) if n not in set(unknown)]


def describe(fields: list[str]) -> str:
    return ", ".join(LABELS.get(f, f) for f in fields)
