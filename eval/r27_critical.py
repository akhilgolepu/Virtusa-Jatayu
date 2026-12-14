"""Round 27 part C: the critical-value warning (vital_critical), before and after, on every set.

    python -m eval.r27_critical --after-step <r22 step> --r26 <r26_vitals out> --bv-speech <out> --bv-typed <out> --out <dir>

Before is the last committed run of each set: r22 step r26-fix3 (dev-A, dev-B, blind v1, blind v2, new person, out of range,
return R), results/r26-vitals-fix3 (round 26 vitals scenes V01-V10) and results/r27-blindvitals-speech / -typed (blind vitals v1,
now dev). After is the same sets run again on the build with the warning (same recogniser caches, so the same words).

Counted per set:
- drug and procedure entries, and those with a warning (r22: `predicted`, `warned` of eval.r20; vitals sets: blind v2's
  per-scene row, unchanged);
- every vital read (patients and Unassigned), those with a value warning of their own (`warnings`), those with any warning
  (own or a patient warning in `attention`), and those with `vital_critical`;
- warnings per 10: entries, vitals, and both together, as in eval.blind_vitals.
- the silent wrong vitals of round 26 (results/r26-vitals-fix3) and of blind vitals v1: which now carry a warning.
Nothing here changes a scorer; it only reads the saved views and scores."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval.r26_vitals import all_findings
from jatayu import config

R = config.ROOT / "results"
DRUG_SETS = {"devA": "dev-A", "devB": "dev-B", "blind": "blind v1", "blind2": "blind v2", "newperson": "new person",
             "outofrange": "out of range", "returning": "return (R)"}
BEFORE = {"r22": "r26-fix3", "r26": R / "r26-vitals-fix3", "bv-speech": R / "r27-blindvitals-speech", "bv-typed": R / "r27-blindvitals-typed"}


def vitals_of(views: list[dict]) -> dict:
    vs = [f for v in views for f in all_findings(v) if f["kind"] == "vital"]
    return {"vitals": len(vs), "own_warning": sum(bool(f["warnings"]) for f in vs),
            "any_warning": sum(bool(f["warnings"] or f.get("attention")) for f in vs),
            "critical": sum(any(w["code"] == "vital_critical" for w in f["warnings"]) for f in vs),
            "critical_list": [f"{f['display']} (“{f['words']}”)" for f in vs if any(w["code"] == "vital_critical" for w in f["warnings"])]}


def r22_set(step: str, s: str) -> dict:
    cols = json.loads((R / "r22" / step / "metrics.json").read_text())["columns"][DRUG_SETS[s]]
    views = [v for _, v in json.loads((config.DATA_DIR / "r22" / step / f"{s}.json").read_text())]
    return {"entries": cols["predicted"], "entries_warned": cols["warned"]} | vitals_of(views)


def out_set(out: Path) -> dict:
    sc = json.loads((out / "scores.json").read_text())
    views = [json.loads(p.read_text()) for p in sorted((out / "raw").glob("*.view.json"))]
    return {"entries": sum(r["predicted"] for r in sc["drugs"]), "entries_warned": sum(r["entries_warned"] for r in sc["drugs"])} | vitals_of(views)


def per10(n: int, d: int) -> float | None:
    return round(10 * n / d, 2) if d else None


def rates(x: dict) -> dict:
    return {"entries": per10(x["entries_warned"], x["entries"]), "vitals": per10(x["any_warning"], x["vitals"]),
            "together": per10(x["entries_warned"] + x["any_warning"], x["entries"] + x["vitals"])}


def silent_wrong(before: Path, after: Path, key: str) -> list[dict]:
    """Round 26's silent wrong values (found, value wrong, no own warning) and blind vitals' silent_wrong_vital, before and after."""
    b, a = (json.loads((p / "scores.json").read_text())["vitals_rows"] for p in (before, after))
    k = lambda r: (r["scene"], str(r.get("line", r.get("lines"))), r["type"])  # noqa: E731
    after_by = {k(r): r for r in a}
    out = []
    for r in b:
        silent = r.get("silent_wrong_vital") if key == "bv" else (r["found"] and not r["value_ok"] and not r["warnings"])
        if silent:
            x = after_by.get(k(r), {})
            out.append({"set": str(before.name), "scene": r["scene"], "type": r["type"], "truth": r["truth"], "read": r["got"],
                        "warnings_after": x.get("warnings", []), "caught": bool(x.get("warnings"))})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--after-step", required=True)
    for a in ("--r26", "--bv-speech", "--bv-typed", "--out"):
        ap.add_argument(a, type=Path, required=True)
    a = ap.parse_args(argv)
    after = {"r22": a.after_step, "r26": a.r26, "bv-speech": a.bv_speech, "bv-typed": a.bv_typed}
    rows = {}
    for s, name in DRUG_SETS.items():
        rows[name] = {"before": r22_set(BEFORE["r22"], s), "after": r22_set(after["r22"], s)}
    for k, name in (("r26", "round 26 vitals V01-V10"), ("bv-speech", "blind vitals v1 speech (dev)"), ("bv-typed", "blind vitals v1 typed (dev)")):
        rows[name] = {"before": out_set(BEFORE[k]), "after": out_set(after[k])}
    sw = silent_wrong(BEFORE["r26"], after["r26"], "r26") + silent_wrong(BEFORE["bv-speech"], after["bv-speech"], "bv") \
        + silent_wrong(BEFORE["bv-typed"], after["bv-typed"], "bv")
    a.out.mkdir(parents=True, exist_ok=True)
    res = {"sets": {n: {**x, "per_10": {"before": rates(x["before"]), "after": rates(x["after"])}} for n, x in rows.items()}, "silent_wrong": sw}
    (a.out / "critical.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    L = ["| set | entries (warned) before | after | vitals read | own warning before | after | vital_critical after "
         "| warnings per 10 entries before / after | per 10 vitals before / after | per 10 together before / after |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for n, x in res["sets"].items():
        b, f, pb, pa = x["before"], x["after"], x["per_10"]["before"], x["per_10"]["after"]
        L.append(f"| {n} | {b['entries']} ({b['entries_warned']}) | {f['entries']} ({f['entries_warned']}) | {b['vitals']} -> {f['vitals']} "
                 f"| {b['own_warning']} | {f['own_warning']} | {f['critical']} | {pb['entries']} / {pa['entries']} "
                 f"| {pb['vitals']} / {pa['vitals']} | {pb['together']} / {pa['together']} |")
    L += ["", "Silent wrong vitals before (found, wrong value, no warning of its own) and their warnings after:", "",
          "| run | scene | vital | truth | read | warnings after | caught |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['set']} | {r['scene']} | {r['type']} | {r['truth']} | {r['read']} | {', '.join(r['warnings_after']) or '—'} "
          f"| {'yes' if r['caught'] else 'no'} |" for r in sw]
    L += ["", "vital_critical after, every one:", ""]
    L += [f"- {n}: " + ("; ".join(x["after"]["critical_list"]) or "none") for n, x in res["sets"].items()]
    (a.out / "critical.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
