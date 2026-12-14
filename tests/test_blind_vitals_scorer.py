"""Round 27: the blind vitals scorer (eval/blind_vitals.py) on a hand-made scene and view (not the blind data)."""
from eval import blind_vitals as bv

R = 16000


def scene():
    return {"id": "X1", "start_clock": "10:00", "date": "2026-12-14", "lead_in_s": 1.0, "no_entry": [{"line": 4, "tag": "historical_vital"}],
            "lines": [{"n": n, "start_s": s, "end_s": s + 3} for n, s in ((1, 1), (2, 10), (3, 20), (4, 30))],
            "truth": [{"patient": "P1", "kind": "vital", "type": "BP", "value": "158/96", "lines": [1]},
                      {"patient": "P1", "kind": "vital", "type": "glucose", "value": 112, "unit": "not stated", "lines": [2]},
                      {"patient": "P_boy", "kind": "vital", "type": "HR", "value": 120, "lines": [3], "via": "described_switch"},
                      {"patient": "P1", "kind": "injury", "site": "hand and forearm", "side": "left", "finding": "burn", "lines": [3]}]}


def vital(i, typ, value, value2=None, unit=None, line_s=1, patient="P1", warnings=(), attention=()):
    return {"id": f"f{i}", "kind": "vital", "type": typ, "value": value, "value2": value2, "unit": unit, "patient": patient,
            "start_sample": int((line_s + 0.5) * R), "end_sample": int((line_s + 2) * R), "display": f"{typ} {value}", "words": "w",
            "warnings": [{"code": c} for c in warnings], "attention": list(attention)}


def view(findings):
    return {"patients": [{"patient": "P1", "entries": [], "findings": [f for f in findings if f["patient"]]}],
            "unassigned": [], "unassigned_findings": [f for f in findings if not f["patient"]], "segments": [], "drug_mentions": []}


def test_values_units_and_patients():
    v = view([vital(1, "bp", 158, 96, "mmHg", 1), vital(2, "glucose", 112, None, "mg/dL", 10), vital(3, "hr", 120, None, "/min", 20, patient="P1"),
              {"id": "i1", "kind": "injury", "type": "injury", "patient": None, "start_sample": 21 * R, "end_sample": 22 * R,
               "words": "burns to the left hand and forearm", "display": "burns to the left hand and forearm", "warnings": [], "attention": []},
              vital(4, "glucose", 3.1, None, "mmol/L", 30)])
    rows, used = bv.score_vitals(scene(), v)
    bp, glu, hr = rows
    assert bp["correct"] and bp["patient"] == "right"
    assert glu["found"] and glu["value_ok"] and not glu["correct"] and glu["silent_wrong_vital"]  # a guessed unit is wrong
    assert hr["correct"] and hr["patient"] == "silent_wrong"  # a described person put on a number, no warning
    inj, used_i, _ = bv.score_injuries(scene(), v)
    assert inj[0]["found"] and inj[0]["correct"]
    false = bv.false_entries(scene(), v, used, used_i, {"entries": []})
    assert [(f["tag"], f["what"]) for f in false] == [("historical_vital", "vital")]


def test_only_an_oxygen_entry_flagged_unclear_is_excused_on_the_oxygen_flow_line():
    sc = {**scene(), "no_entry": [{"line": 4, "tag": "oxygen_flow_in_vitals_line"}]}
    e = lambda read, intent: {"status": "false", "category": "oxygen_flow_in_vitals_line", "read": read, "intent": intent,  # noqa: E731
                              "transcript": "t", "flagged": True}
    drug = {"entries": [e("oxygen 15.0L/min", "unclear"), e("rescrate 18.0", "unclear"), e("oxygen 15.0L/min", "given")]}
    assert [f["read"] for f in bv.false_entries(sc, view([]), set(), set(), drug)] == ["rescrate 18.0", "oxygen 15.0L/min"]


def test_a_wrong_value_with_its_own_warning_is_not_silent():
    rows, _ = bv.score_vitals(scene(), view([vital(1, "bp", 100, 6, "mmHg", 1, warnings=["vital_implausible"])]))
    assert rows[0]["found"] and not rows[0]["correct"] and not rows[0]["silent_wrong_vital"]
