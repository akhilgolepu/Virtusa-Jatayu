"""Round 18: the blind-scene scorer, checked on views built from the truth itself (perfect) and on damaged copies."""
import copy
import json
from datetime import timedelta
from pathlib import Path

import pytest

from eval import blind_scenes as blind

ROOT = Path(__file__).resolve().parents[1]
YAML = ROOT / "eval" / "scenes_blind_v1.yaml"
SHA = "76293c23f6cb90a9317c8758aeac81920129352681ca83a9e8bf0832a6ba8513"
RATE = 16000


def test_the_evaluator_file_is_unchanged():
    assert blind.sha256(YAML) == SHA


def _scene(i=0):
    sc = blind.load_yaml(YAML)[i]
    t, lines = 0.0, []
    for n, at, role, text in sc["lines"]:
        lines.append({"n": n, "t": at, "role": role, "text": text, "start_s": 1 + at, "end_s": 1 + at + 3.0})
    return {"id": sc["id"], "start_clock": sc["start_clock"], "lead_in_s": 1.0, "date": "2026-12-06", "lines": lines,
            "truth": copy.deepcopy(sc["truth"]), "no_entry": sc.get("no_entry", [])}


def _view(scene, mutate=None):
    """One entry per truth item, exactly as truth says, patients explicit, no flags."""
    ents, t0 = [], blind.scene_start(scene)
    for tr in scene["truth"]:
        a = scene["lines"][tr["lines"][0] - 1]["start_s"]
        b = scene["lines"][tr["lines"][-1] - 1]["end_s"]
        med = tr["kind"] == "drug"
        name = blind.canon(tr["name"])
        route = blind.ROUTE.get(tr.get("route"), tr.get("route"))
        e = {"kind": "medication" if med else "procedure", "drug": {"value": name}, "procedure": {"value": name},
             "dose_value": {"value": tr.get("dose") if med else None}, "dose_unit": {"value": blind.UNIT.get(tr.get("unit"), tr.get("unit")) if med else None},
             "route": {"value": route}}
        ents.append({"entry": e, "patient": None if tr["patient"] == "only" else tr["patient"], "basis": "explicit",
                     "intent": tr.get("intent", "unclear"), "time_source": "recording_clock", "time": (t0 + timedelta(seconds=a)).isoformat(),
                     "segment": {"start_sample": int(a * RATE), "end_sample": int(b * RATE), "index": 0, "transcript": ""},
                     "evidence": [{"start_sample": int(a * RATE), "end_sample": int(b * RATE)}], "attention": [],
                     "missing_required": [], "flags": []})
    view = {"patients": [{"entries": [x for x in ents if x["patient"]]}], "unassigned": [x for x in ents if not x["patient"]],
            "drug_mentions": []}
    if mutate:
        mutate(view)
    return view


@pytest.mark.parametrize("i", range(9))
def test_a_perfect_view_scores_perfectly(i):
    sc = _scene(i)
    r = blind.score_scene(sc, _view(sc))
    c = r["counts"]
    # drugs not in the lexicon's own names cannot be built from the truth's names; every found entry must be right
    assert c["found"] == c["truth"] and c["wrong_entry"] == 0 and c["false"] == 0
    assert not [x for x in r["records"] if x["wrong"]]


def _first(view):
    return next(e for e in [*[x for p in view["patients"] for x in p["entries"]], *view["unassigned"]]
                if e["entry"]["kind"] == "medication")


def test_a_wrong_dose_without_a_flag_is_silent_and_with_a_flag_is_not():
    sc = _scene(0)

    def wrong_dose(v):
        _first(v)["entry"]["dose_value"]["value"] = 999.0

    r = blind.score_scene(sc, _view(sc, wrong_dose))
    bad = [x for x in r["records"] if x["wrong"]]
    assert [x["wrong"] for x in bad] == [["dose"]] and not bad[0]["flagged"]

    def flagged(v):
        wrong_dose(v)
        _first(v)["attention"] = ["low_asr_confidence"]

    r = blind.score_scene(sc, _view(sc, flagged))
    assert [x["flagged"] for x in r["records"] if x["wrong"]] == [True]


def test_a_wrong_patient_and_a_wrong_route_and_a_missing_value():
    sc = _scene(0)

    def damage(v):
        e = _first(v)
        e["patient"] = "P2"
        e["entry"]["route"]["value"] = "IV"
        for x in v["patients"][0]["entries"][1:]:
            x["entry"]["dose_unit"]["value"] = None

    r = blind.score_scene(sc, _view(sc, damage))
    wrong = sorted(w for x in r["records"] for w in x["wrong"])
    assert wrong == ["patient", "route"]
    assert sum(len(x["missing"]) for x in r["records"]) >= 1  # an empty value is missing, not wrong


def test_unassigned_is_acceptable_for_a_carried_over_truth_and_a_false_entry_on_a_no_entry_line_is_counted_by_tag():
    sc = _scene(0)

    def damage(v):
        for e in v["patients"][0]["entries"]:
            if e["entry"]["kind"] == "procedure":
                e["patient"] = None
        extra = copy.deepcopy(_first(v))
        extra["segment"] = {**extra["segment"], "start_sample": int(sc["lines"][7]["start_s"] * RATE), "end_sample": int(sc["lines"][7]["end_s"] * RATE)}
        extra["entry"]["drug"]["value"] = "morphine"
        v["patients"][0]["entries"].append(extra)

    r = blind.score_scene(sc, _view(sc, damage))
    assert r["counts"]["false_chatter"] == 1 and r["counts"]["patient_unassigned"] >= 1
    assert not [x for x in r["records"] if "patient" in x["wrong"]]


def test_an_old_corrected_dose_is_recorded_as_a_false_entry():
    sc = _scene(4)  # midazolam ten, sorry five

    def damage(v):
        first = _first(v)
        old = copy.deepcopy(first)
        old["entry"]["dose_value"]["value"] = 10.0
        v["patients"][0]["entries"].append(old)

    r = blind.score_scene(sc, _view(sc, damage))
    assert r["counts"]["correction_old_value_recorded"] == 1 and r["counts"]["false_old_value"] == 1


def test_a_drug_outside_the_lexicon_is_accepted_when_it_carries_the_not_in_lexicon_flag():
    sc = _scene(3)  # B4: diclofenac, expect drug_not_in_lexicon

    def swap(v):
        for e in [*[x for p in v["patients"] for x in p["entries"]], *v["unassigned"]]:
            if e["entry"]["drug"]["value"] == "diclofenac":
                e["entry"]["drug"]["value"] = "diclofnac"
                e["attention"] = ["drug_not_in_lexicon"]

    r = blind.score_scene(sc, _view(sc, swap))
    assert r["counts"]["found"] == r["counts"]["truth"] and r["counts"]["drug_unknown_flagged_as_expected"] == 1
    assert not [x for x in r["records"] if x["wrong"]]


def test_a_missing_unit_is_not_a_correct_entry_but_not_a_wrong_one_either():
    sc = _scene(0)

    def drop(v):
        _first(v)["entry"]["dose_unit"]["value"] = None

    c = blind.score_scene(sc, _view(sc, drop))["counts"]
    assert c["right_but_incomplete"] == 1 and c["wrong_entry"] == 0 and c["correct"] == c["truth"] - 1
