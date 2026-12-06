"""Round 18 (metrics only): the headline "silent dangerous errors".

A silent dangerous error is an entry with a wrong patient, drug, dose, unit or route and NO flag. "No flag" is read as
the reviewer-facing attention list being empty. Because intent_unclear and time flags appear on most entries and say
nothing about those five fields, a second count excludes them: "no flag that bears on a value or the patient".
A value the system left empty is not a wrong value; it is counted separately as missing (and is blocked at confirm)."""
from __future__ import annotations

NOT_ABOUT_VALUES = {"intent_unclear", "time_mismatch", "time_unclear"}


def record(scene: str, what: str, p: dict, wrong: list[str], missing: list[str], origin: str, said: str = "") -> dict:
    codes = list(p["codes"])
    return {"scene": scene, "entry": what, "origin": origin, "wrong": wrong, "missing": missing, "codes": codes,
            "flagged": bool(codes), "flagged_about_values": bool(set(codes) - NOT_ABOUT_VALUES),
            "basis": p.get("basis"), "route": p.get("route"), "patient": p.get("patient"),
            "said": said, "read": f"{p.get('name')} {p.get('dose')} {p.get('unit') or ''} {p.get('route') or ''} patient {p.get('patient')}".strip()}


def rate(n: int, d: int):
    return None if not d else round(n / d, 4)


def summarise(records: list[dict], predicted: int, predicted_flagged: int) -> dict:
    bad = [r for r in records if r["wrong"]]
    silent = [r for r in bad if not r["flagged"]]
    silent_v = [r for r in bad if not r["flagged_about_values"]]
    flagged_ok = [r for r in records if r["flagged"] and not r["wrong"]]
    routes = [r for r in records if "route" in r["wrong"]]
    by_kind = {k: sum(k in r["wrong"] for r in bad) for k in ("patient", "drug", "dose", "unit", "route")}
    return {
        "entries_predicted": predicted, "entries_flagged": predicted_flagged,
        "dangerous_errors": len(bad), "dangerous_errors_by_field": by_kind,
        "silent_dangerous_errors": len(silent), "silent_by_field": {k: sum(k in r["wrong"] for r in silent) for k in by_kind},
        "silent_dangerous_errors_no_flag_about_values": len(silent_v),
        "flag_recall": rate(len(bad) - len(silent), len(bad)),
        "flag_recall_about_values": rate(len(bad) - len(silent_v), len(bad)),
        "flag_precision": rate(len(bad) - len(silent), len(bad) - len(silent) + len(flagged_ok)),
        "flagged_entries_per_10": None if not predicted else round(10 * predicted_flagged / predicted, 2),
        "wrong_route": len(routes), "wrong_route_flagged": sum(r["flagged"] for r in routes),
        "wrong_route_unflagged": sum(not r["flagged"] for r in routes),
        "missing_values": sum(len(r["missing"]) for r in records),
        "silent_cases": [{k: r[k] for k in ("scene", "entry", "origin", "wrong", "basis", "codes", "said", "read")} for r in silent],
        "all_dangerous": [{k: r[k] for k in ("scene", "entry", "origin", "wrong", "flagged", "codes", "said", "read")} for r in bad],
    }
