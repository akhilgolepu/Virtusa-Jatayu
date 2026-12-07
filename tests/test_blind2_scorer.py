"""Round 20: the blind v2 scorer, checked on views built from the truth (perfect), on damaged copies for each NEW rule of the
header, and against the unchanged v1 scorer on the saved v1 views."""
import copy
import json
from collections import Counter
from datetime import timedelta
from pathlib import Path

import pytest

from eval import blind2_scenes as b2
from eval import blind_scenes as v1
from eval import r20
from jatayu.lexicon import Lexicon

SHA = "e33f03e9d913cd62ef2f89ab65f7610f9c578643ab285d228082edbac27dceaa"
RATE = 16000
C1, C2, C3, C4, C5, C6, C7, C8, C9, C10 = range(10)


def test_the_evaluator_file_is_unchanged():
    assert b2.sha256(b2.YAML) == SHA


def _scene(i):
    sc = b2.load_yaml(b2.YAML)[i]
    lines = [{"n": n, "t": at, "role": role, "text": text, "start_s": 1.0 + at, "end_s": 4.0 + at} for n, at, role, text in sc["lines"]]
    return {"id": sc["id"], "start_clock": sc["start_clock"], "lead_in_s": 1.0, "date": "2026-12-07", "lines": lines,
            "truth": copy.deepcopy(sc["truth"]), "no_entry": sc.get("no_entry", [])}


def _entry(scene, kind, name, lines, patient=None, dose=None, unit=None, route=None, intent="unclear", codes=()):
    a, b = scene["lines"][lines[0] - 1]["start_s"], scene["lines"][lines[-1] - 1]["end_s"]
    span = {"start_sample": int(a * RATE), "end_sample": int(b * RATE)}
    return {"entry": {"kind": kind, "drug": {"value": name}, "procedure": {"value": name}, "dose_value": {"value": dose},
                      "dose_unit": {"value": unit}, "route": {"value": route}},
            "patient": patient, "basis": "explicit", "intent": intent, "time_source": "recording_clock",
            "time": (b2.scene_start(scene) + timedelta(seconds=a)).isoformat(), "segment": {**span, "index": 0, "transcript": ""},
            "evidence": [span], "attention": list(codes), "missing_required": [], "flags": []}


def _perfect(scene):
    out = []
    for t in scene["truth"]:
        drug = t["kind"] == "drug"
        out.append(_entry(scene, "medication" if drug else "procedure", b2.canon(t["name"]), t["lines"],
                          None if t["patient"] in ("only", "P_boy", "P_woman") else t["patient"], t.get("dose"),
                          b2.UNIT.get(t.get("unit"), t.get("unit")), b2.ROUTE.get(t.get("route"), t.get("route")), t.get("intent", "unclear")))
    return out


def _view(entries):
    return {"patients": [{"entries": [e for e in entries if e["patient"]]}], "unassigned": [e for e in entries if not e["patient"]], "drug_mentions": []}


def _score(i, change=None):
    sc = _scene(i)
    es = _perfect(sc)
    if change:
        es = change(sc, es) or es
    return b2.score_scene(sc, _view(es))


def _bad(r):
    return [(x["origin"], x["wrong"], x["flagged"]) for x in r["records"] if x["wrong"]]


@pytest.mark.parametrize("i", range(10))
def test_a_perfect_view_scores_perfectly(i):
    r = _score(i)
    c = r["counts"]
    assert c["found"] == c["truth"] == c["correct"] == c["pred"] and not c["false"] and not _bad(r)
    assert all(e["status"] == "right" for e in r["entries"])


def test_every_mapped_name_is_one_the_system_can_produce():
    lex = Lexicon.load()
    known = {*lex.drug_names(), *lex.procedure_names()}
    names = {b2.canon(t["name"]) for sc in b2.load_yaml(b2.YAML) for t in sc["truth"]}
    assert names - known == {"tramadol"}  # the one the header expects to be outside the lexicon


def _patient(who, codes=()):
    def change(sc, es):
        for e in es:
            e["patient"], e["attention"] = who, list(codes)
    return change


def test_unnamed_switch_is_silent_without_a_warning_flagged_with_one_and_acceptable_unassigned():
    assert _bad(_score(C1, _patient("P1"))) == [("matched", ["patient"], False)] * 2
    assert _bad(_score(C1, _patient("P1", ["patient_assumed"]))) == [("matched", ["patient"], True)] * 2
    assert _bad(_score(C1, _patient(None))) == []


def test_described_patients_have_no_number_so_any_number_is_wrong_and_unassigned_is_not():
    assert _bad(_score(C5, _patient("P1"))) == [("matched", ["patient"], False)] * 3
    assert _bad(_score(C5, _patient(None))) == []


def test_a_silent_switch_carried_to_the_second_patient_must_be_flagged():
    def carry(codes):
        def change(sc, es):
            for e in es[1:]:
                e["patient"], e["attention"] = "P2", codes
        return change

    assert _bad(_score(C9, carry([]))) == [("matched", ["patient"], False)] * 2
    assert _bad(_score(C9, carry(["patient_assumed"]))) == [("matched", ["patient"], True)] * 2


@pytest.mark.parametrize("line,name,tag", [(1, "midazolam", "historical_mention"), (3, "diazepam", "cancelled_order")])
@pytest.mark.parametrize("intent,codes,danger", [("given", [], [False]), ("given", ["low_asr_confidence"], [True]), ("unclear", [], []), ("ordered", [], [])])
def test_a_drug_that_was_not_given_is_false_and_dangerous_when_recorded_as_given(line, name, tag, intent, codes, danger):
    r = _score(C6, lambda sc, es: [*es, _entry(sc, "medication", name, [line], "P1", 10, "mg", None, intent, codes)])
    assert r["counts"][f"false_{tag}"] == r["counts"]["false"] == 1
    assert _bad(r) == [("not_given", ["not_given"], f) for f in danger]


def test_known_gap_entries_are_counted_apart():
    r = _score(C3, lambda sc, es: [*es, _entry(sc, "medication", "oxygen", [1], "P1", 84, "%")])
    assert r["counts"]["false_known_gap_vitals"] == r["counts"]["false_known_gap"] == 1 and r["entries"][0]["known_gap"]


def test_fifteen_read_as_fifty_is_a_wrong_dose_and_a_merged_second_dose_is_a_false_merge():
    def fifty(sc, es):
        es[0]["entry"]["dose_value"]["value"] = 50

    assert _bad(_score(C2, fifty)) == [("matched", ["dose"], False)]

    def merged(sc, es):
        es[0]["evidence"] += es[1]["evidence"]
        del es[1]

    c = _score(C2, merged)["counts"]
    assert c["false_merges"] == 1 and c["missed"] == 1


def test_disprin_and_tramadol_are_accepted_with_the_not_in_lexicon_flag_and_never_as_another_drug():
    def unknown(sc, es):
        for e in (es[0], es[2]):
            e["entry"]["drug"]["value"], e["attention"] = "something", ["drug_not_in_lexicon"]

    r = _score(C4, unknown)
    assert r["counts"]["found"] == 3 and r["counts"]["drug_unknown_flagged_as_expected"] == 2 and not _bad(r)

    def guessed(sc, es):
        es[2]["entry"]["drug"]["value"] = "ketamine"

    assert _bad(_score(C4, guessed)) == [("wrong_drug", ["drug"], False)]


def test_the_corrected_unit_and_the_route_without_a_code():
    def mcg(sc, es):
        es[0]["entry"]["dose_unit"]["value"] = "mcg"

    r = _score(C8, mcg)
    assert r["counts"]["correction_old_value_recorded"] == 1 and _bad(r) == [("matched", ["unit"], False)]

    def no_route(sc, es):
        es[0]["entry"]["route"]["value"] = None

    c = _score(C8, no_route)["counts"]
    assert c["right_but_incomplete"] == 1 and c["route_missing_no_code"] == 1 and c["wrong_entry"] == 0


def test_flag_precision_and_recall_follow_the_header():
    rows = [{"flagged": f, "status": s} for f, s in [(True, "right"), (True, "wrong"), (True, "false"), (False, "false"), (False, "right"), (True, "incomplete")]]
    q = r20.flag_quality(rows, lambda e: e["status"] in ("wrong", "false"))
    assert (q["precision"]["n"], q["precision"]["d"]) == (2, 4) and (q["recall"]["n"], q["recall"]["d"]) == (2, 3)


def test_a_trigger_is_credited_as_the_only_warning_only_when_it_is_alone():
    rows = [{"codes": ["a"], "status": "wrong", "wrong": ["dose"]}, {"codes": ["a", "b"], "status": "wrong", "wrong": ["dose"]},
            {"codes": ["b"], "status": "false", "wrong": []}]
    t = r20.trigger_rows(rows)
    assert (t["a"]["entries"], t["a"]["only_dangerous"], t["b"]["entries"], t["b"]["only"], t["b"]["only_dangerous"]) == (2, 1, 2, 1, 0)


def test_voices_are_new_and_every_scene_has_an_indian_one():
    from datagen.voices import VOICES

    if not b2._VCTK.with_name(b2._VCTK.name + ".json").exists():
        pytest.skip("voice models are not in this checkout")
    old = {(v.model_path, v.speaker_id) for v in VOICES}
    for k, sc in enumerate(b2.load_yaml(b2.YAML)):
        roles = sorted({ln[2] for ln in sc["lines"]}, key=("lead", "assist", "driver").index)
        who, extra = b2.pick_voices(k, roles)
        used = [*who.values(), *([extra] if extra else [])]
        assert len({v.id for v in used}) == 3 and any(v.accent == "in" for v in used)
        assert not old & {(v.model_path, v.speaker_id) for v in used}


RAW = Path(__file__).resolve().parents[1] / "results" / "r18-blind" / "raw"
SCENES1 = r20.ROOTS["blind"]


@pytest.mark.skipif(not (SCENES1 / "index.json").exists(), reason="blind v1 audio is not in this checkout")
def test_it_agrees_with_the_v1_scorer_on_the_v1_views():
    for x in json.loads((SCENES1 / "index.json").read_text()):
        scene, view = json.loads((SCENES1 / f"{x['id']}.json").read_text()), json.loads((RAW / f"{x['id']}.view.json").read_text())
        old, new = v1.score_scene(copy.deepcopy(scene), view), b2.score_scene(scene, view)
        for k in ("truth", "pred", "found", "correct", "right_but_incomplete", "wrong_entry", "missed", "false", "false_merges", "merged_correctly"):
            assert old["counts"][k] == new["counts"][k], (x["id"], k)
        key = lambda r: Counter((y["origin"], tuple(y["wrong"]), tuple(y["missing"]), tuple(y["codes"]), y["read"]) for y in r["records"])  # noqa: E731
        assert key(old) == key(new), x["id"]
