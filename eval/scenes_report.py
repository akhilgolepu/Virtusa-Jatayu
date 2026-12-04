"""results/r16-scenes/report.md from the metric files (python -m eval.scenes report). Aggregates and scene ids only."""
from __future__ import annotations

import csv
import json
from pathlib import Path

LABEL = "DEV (synthetic scenes)"


def _pct(x) -> str:
    return "—" if x is None else f"{100 * x:.1f}%"


def _table(head: list[str], rows: list[list]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head),
            *["| " + " | ".join(str(c) for c in r) + " |" for r in rows], ""]


def _load(path: Path) -> dict | None:
    return json.loads(path.read_text()) if path.exists() else None


def _headline(t: dict) -> list[str]:
    return [_pct(t["recall"]), _pct(t["precision"]), str(t["wrong_patient"]), str(t["wrong_patient_unflagged"]),
            f"{t['false_entries_per_chatter_minute']:.2f}", _pct(t["merge_accuracy"]), _pct(t["intent_accuracy"])]


def write_report(out: Path) -> None:
    m = _load(out / "metrics.json")
    first = _load(out / "metrics_first_run.json")
    t, c = m["total"], m["total"]["counts"]
    n = lambda k: c.get(k, 0)  # noqa: E731
    L = [f"# Hands-free mode on dev scenes: **{LABEL}**, not a headline", "",
         f"{m['scenes']} scripted scenes ({m['audio_minutes']} min), Piper voices, ESC-50 fold 4 siren and engine noise "
         f"at 20/10/5 dB, seed 16. ASR faster-whisper small.en on {m['device']}, rules extractor, no setting changed. "
         f"Commit `{m['commit']}`.", "",
         "## Entries", ""]
    unmerged = n("false_unmerged_repeat")
    L += _table(["Measure", "Value"], [
        ["Gold entries / predicted / matched", f"{n('gold')} / {n('pred')} / {n('matched')}"],
        ["Recall", _pct(t["recall"])],
        ["Precision (an unmerged repeat counts as false)", _pct(t["precision"])],
        ["Precision with unmerged repeats set aside", _pct(n("matched") / (n("pred") - unmerged))],
        ["Dose / unit / route correct (matched medications)",
         f"{_pct(t['dose_accuracy'])} / {_pct(t['unit_accuracy'])} / {_pct(t['route_accuracy'])}"]])
    L += ["Extra entries, by what was being said. “Confirmable as they stand” means no missing field, patient, intent "
          "or high flag stands between the entry and Confirm:", ""]
    L += _table(["Source", "Entries", "Confirmable as they stand"], [
        [label, n(f"false_{k}"), n(f"false_{k}_confirmable")] for k, label in
        (("unmerged_repeat", "a repeat that did not merge"), ("distractor", "a drug named but not given"),
         ("misread_clinical", "a clinical line misread"), ("chatter", "other chatter"))])
    L += [f"False entries per minute of chatter (chatter and distractor lines, {t['chatter_minutes']} min): "
          f"**{t['false_entries_per_chatter_minute']:.2f}**.", "", "## Attribution", ""]
    L += _table(["Basis the system used", "Right patient", "Wrong patient", "Left unassigned"], [
        [b.replace("_", "-"), n(f"attr_{b}_correct"), n(f"attr_{b}_wrong"), n(f"attr_{b}_unassigned")]
        for b in ("explicit", "carry_over", "unassigned")])
    cues = [("explicit", "patient named before the order"), ("explicit_after", "named after (“for patient two”)"),
            ("carry", "not named, same patient as last named"), ("silent_switch", "crew switched patient without saying"),
            ("stale", "nothing named for over 60 s"), ("precedence_first", "precedence case, first dose"),
            ("precedence_second_dose", "precedence case, second dose")]
    L += _table(["What the script did", "Gold", "Right", "Wrong", "Unassigned", "Not read"], [
        [label, n(f"gold_cue_{k}"), n(f"attr_cue_{k}_correct"), n(f"attr_cue_{k}_wrong"), n(f"attr_cue_{k}_unassigned"),
         n(f"missed_cue_{k}")] for k, label in cues])
    L += [f"**Wrong-patient records (dangerous): {t['wrong_patient']}**, of which {t['wrong_patient_unflagged']} carried "
          "no flag. This counts matched entries and extra copies of a real dose. An unflagged one shows only its basis "
          "(“carried over”) to the reviewer.", "", "## Time, repeats and intent", ""]
    te = t["time_error_all"], t["time_error_recording_clock"], t["time_error_spoken"]
    L += _table(["Time error", "n", "median s", "p95 s"], [
        [label, x["n"], x.get("median_s", "—"), x.get("p95_s", "—")] for label, x in
        zip(("all matched", "gold had no spoken time", "gold had a spoken time (“five minutes ago”)"), te)])
    L += ["Reading the tail: the matched entry of an unmerged repeat is the order, while the ground-truth time is the "
          "“given” line a few seconds later. A spoken “five minutes ago” that was not read leaves the recording clock, "
          "an error of 300 s; those entries carry only v1's low `time_not_stated` flag.", ""]
    why = sorted(((k.removeprefix("unmerged_why_"), v) for k, v in c.items() if k.startswith("unmerged_why_")),
                 key=lambda kv: -kv[1])
    L += [f"Closed-loop repeats: {n('repeat_merged_correctly')} of {n('repeated_matched')} became one entry "
          f"(**{_pct(t['merge_accuracy'])}**); false merges: {t['false_merges']}. Where a second entry stayed, it differed "
          "from the first in: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in why) + ".", ""]
    L += _table(["Gold intent → predicted", "n"], [
        [k.removeprefix("intent_gold_").replace("_pred_", " → "), v] for k, v in sorted(c.items())
        if k.startswith("intent_gold_")])
    L += [f"Intent accuracy {_pct(t['intent_accuracy'])}; unclear (flagged) {n('intent_unclear')}, wrong "
          f"{n('intent_wrong')}.", "", "## 20 s merge against 60 s carry-over", "",
          "Same drug and dose twice within 20 s with another patient named in between, as read by the system:", ""]
    L += _table(["Case", "Kept and flagged", "Kept, not flagged", "Merged", "Second line not read"], [
        [label, *[t["precedence"].get(f"{k}_{o}", 0) for o in ("kept_flagged", "kept_unflagged", "merged", "not_read")]]
        for k, label in (("second_dose", "really a second dose"), ("repeat", "really a repeat of the first"))])
    L += ["None was merged across patients. The rule itself is tested on its own in `tests/test_session_rules.py`.", "",
          "## By condition", "",
          "Groups are small and mix scenes and voices, so differences between them are not evidence of an effect.", ""]
    L += _table(["Group", "Scenes", "Gold", "Recall", "Precision", "Wrong patient", "False/chatter min"], [
        [k.replace("_", " "), v["scenes"], v["gold"], _pct(v["recall"]), _pct(v["precision"]), v["wrong_patient"],
         f"{v['false_entries_per_chatter_minute']:.2f}"] for k, v in m["by_group"].items()])

    L += ["## 60-minute session: speed, backlog, memory", "",
          "Chunks fed as fast as processed; lag is what live capture would have seen, from each chunk's measured time.", ""]
    rows = []
    for path in (out / "long.json", out / "cpu" / "long.json"):
        x = _load(path)
        if x:
            rows.append([x["device"], x["rtf"], f"{x['rtf_first_half']} / {x['rtf_second_half']}", x["max_lag_s"],
                         x["chunk_process_p95_s"], x["beam_switches"], f"{x['rss_mb_start']} → {x['rss_mb_end']} "
                         f"(peak {x['peak_rss_mb']})",
                         x["gpu_mb_max"] if x["device"] == "cuda" else "—", x["segments"], x["entries"],
                         x["review_view_s"], "ok" if x["chain_ok"] else "BROKEN"])
    L += _table(["Device", "RTF", "RTF 1st/2nd half", "Max lag s", "Chunk p95 s", "Beam switches", "RSS MB",
                 "GPU MB (whole card)", "Segments", "Entries", "Review view s", "Chain"], rows)

    rec = _load(out / "recovery.json")
    if rec:
        L += ["## Crash recovery (SIGKILL), scene " + rec["scene"], "",
              f"Control, two uninterrupted runs: {rec['uninterrupted_vs_uninterrupted']}.", ""]
        L += _table(["Killed", "Audio identical", "Segment bounds identical", "Transcripts differing", "Entries",
                     "Duplicate segment", "Chain"], [
            [f"after segment {r['at']}" if r["kill"] == "segment" else f"chunk {r['at']} written, not yet logged",
             "yes" if r["all_audio_identical"] else "NO", "yes" if r["segment_bounds_identical"] else "NO",
             r["transcripts_differing"], r["entries"], "yes" if r["duplicate_segment_index"] else "no",
             "ok" if r["chain_ok"] else "BROKEN"] for r in rec["runs"]])

    if first:
        L += ["## What changed after the first scoring run", "",
              "The first run led to two flag-only rules (an unreadable patient number stops carry-over; a same-drug "
              "near-repeat that cannot merge is flagged `possible_duplicate`) and one segmentation fix for recovery. "
              "No extractor, lexicon, validator, threshold or ASR setting changed. The scenes were not changed. These "
              "numbers are therefore tuned on dev and are optimistic for anything unseen.", ""]
        L += _table(["Run", "Recall", "Precision", "Wrong patient", "…unflagged", "False/chatter min", "Merge", "Intent"],
                    [[f"first (`{first['commit']}`)", *_headline(first["total"])],
                     [f"final (`{m['commit']}`)", *_headline(t)]])

    per = out / "per_scene.csv"
    if per.exists():
        with open(per, newline="") as fh:
            rows = list(csv.DictReader(fh))
        L += ["## Scenes", ""]
        L += _table(["Scene", "s", "Patients", "Speakers", "Noise", "SNR", "Gold", "Matched", "Predicted", "Wrong patient"],
                    [[r["scene"], r["duration_s"], r["patients"], r["speakers"], r["noise"], r["snr_db"], r["gold"],
                      r["matched"], r["pred"], r["wrong_patient"]] for r in rows])
        L += ["Per-scene wrong-patient counts are matched entries only.", ""]
    (out / "report.md").write_text("\n".join(L), encoding="utf-8")
    print(out / "report.md")
