# Round 18 packet: blind scenes first run, silent-error headline, real-recording path

Written 2026-12-06. Branch `f2r-evidence`. Synthetic voices and the evaluator's scenes only. **No change was made to the extractor, lexicon, validators, thresholds, ASR settings, carry-over window or flagging rules in this round** (`git diff 66dab77 HEAD -- jatayu` is empty). No remote collection, no tunnel, no merge to main. No headline numbers.

| Part | Where |
|---|---|
| A. Blind v1 first-run report | `first_run_report.md`, per scene: `first_run_tables.md`, `per_scene.csv` |
| B. Silent dangerous errors, flag precision/recall, burden | `part_b_tables.md` (summary below) |
| C. Long-recording importer | below, `results/r18-real/` |
| D. Housekeeping | below |

## A. Blind scenes, first run (headline-free)

Evaluator file placed unchanged at `eval/scenes_blind_v1.yaml`, SHA-256 `76293c23f6cb90a9317c8758aeac81920129352681ca83a9e8bf0832a6ba8513` (matches). 9 scenes, 3 voices each, one Indian-accented voice in every scene, noise as stated. Current committed build `22616f6`, rules mode, run once; raw outputs committed (`0d5d6f8`) before the report (`5f6165e`).

| Truth | Found | Correct (strict) | Wrong | Missed | False (headline) | Known-gap false | Wrong patient fl/silent | Wrong drug | Wrong dose | Wrong unit | Wrong route | Merged | False merges |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 32 | 28 | 23 | 2 | 4 | 9 | 0 | 1 / 0 | 2 fl / 0 | 1 fl / 0 | 0 | 0 | 13 of 17 | 0 |

`known_gap_negation` and `known_gap_vitals` lines made no entry. Two scorer amendments were made after the run and are disclosed in the report; the as-first-scored files are in `results/r18-blind/as_first_scored/`. The set became a dev set at the report commit (`results/r18-blind/STATUS.md`).

**Step 5 (fixes against failures):** the round's checkpoint says "No tuning", so no fix was made. The failures are listed with a candidate fix each at the end of `first_run_report.md`, to be done on dev data in a later round.

## B. Silent dangerous errors

Definition as asked: an entry with a wrong patient, drug, dose, unit or route and no flag.

| | DEV-A | DEV-B | BLIND v1 |
|---|---|---|---|
| Entries predicted | 188 | 170 | 37 |
| Dangerous errors (flagged or not) | 40 | 28 | 4 |
| **Silent dangerous errors** | **0** | **1** | **0** |
| Flag recall | 100% | 96.4% | 100% |
| Flag precision | 26.3% | 21.3% | 13.3% |
| Flagged entries per 10 | 9.15 | 8.94 | 10.0 |
| Wrong route flagged / unflagged | 1 / 0 | 0 / 0 | 0 / 0 |

The one silent case: **devb-sc09, G7 hydrocortisone, wrong dose** (said 200 mg IV, read 100 mg IV, patient right, no flag). Every dangerous error on the other sets, with its flags, is listed in `part_b_tables.md`.

What the numbers mean: almost every entry is flagged (9 of 10, and 10 of 10 on blind), mostly by `intent_unclear` and `patient_assumed`. So flag recall is high because flags are everywhere, and flag precision is low (13-26%): a reviewer is asked to look at nearly everything. Zero silent errors is therefore weaker evidence than it looks. A wrong route, in the sense of a wrong code, is rare (1 case across dev-A, none on dev-B or blind); most of the missing "route accuracy" is routes the system did not read (54 and 40 missing values on dev-A and dev-B). The dev-A and dev-B figures come from re-scoring with the cached recogniser output (`results/r18-silent/`), and they equal the round-17 results (recall, precision and wrong-patient counts identical).

## C. Real-recording import path

`python -m eval.import_recording --audio <file> --truth <yaml> --split dev [--offset-s N]` decodes one long recording to 16 kHz mono, validates the evaluator-format YAML (lines `[n, t, role, text]`, `truth`, `no_entry`, line numbers, times inside the recording, clock format), refuses split=test and refuses to overwrite an id, and writes `<id>.wav` and `<id>.json` under `data/scenes/real_dev/`. `python -m eval.blind_scenes run --root data/scenes/real_dev --out <dir>` then runs and scores it by the same rules as the blind scenes. A real recording has no per-line audio, so line ends are estimated from word count and the scene is marked `estimated_ends`.

**No team-made long recording exists** (only the S04/S05 single-sentence test clips, which are sealed), so I tested the importer on a **106 s synthetic file** with its own YAML (`results/r18-real/synthetic_2min/`): imported, run and scored end to end (3 of 3 truth entries found and correct, 0 false entries, every entry flagged). A repeat import and a split=test import were refused. This tests the path only; it says nothing about real speech. No tuning.

## D. Housekeeping

1. **Handoff:** `docs/TEAM_HANDOFF.md` is a tracked copy (updated for rounds 15-18). I searched it for tokens, secrets, passwords, invite links and tunnel addresses and found none; it contains the public repository's clone URL and `http://localhost:8000`, and names Akhil. The invite links and Akhil's audit database are not in it.
2. **Tests:** the full suite gave **643 passed, 12 xfailed** on the final run. The first full run today gave 642 passed, 1 failed (`tests/test_readback.py::test_synthesize_entry_says_the_drug_slower`); it passes on its own and on the second full run, and nothing it exercises changed. I had a second pytest process running at the same time then, so I believe it was a timing flake from load, but I have not proved that. New tests this round: `tests/test_blind_scorer.py` (16), `tests/test_import_recording.py` (5). The 12 xfails are the same `test_offtemplate_rules` extractor gaps listed in `results/packets/round17/README.md`.
3. **Round-15 real-speech baseline:** **no dev recordings.** `data/real/` holds the test split only (S04, S05). Nothing was run.
4. **mic_checklist.md:** **nothing was run on a real microphone.** The checklist is unfilled. What was observed earlier was headless Chromium with a fake capture device (`results/r17-mic/`), with refusals simulated. Edge was not run.

## Changed files (`66dab77..HEAD`)

- Evaluation: `eval/blind_scenes.py` (new: builder, runner, scorer for the blind scenes), `eval/silent.py` (new), `eval/import_recording.py` (new), `eval/r18_report.py` (new), `eval/scenes.py` (records for the silent metric, `t0` argument), `eval/scenes_blind_v1.yaml` (the evaluator's file, unchanged).
- Tests: `tests/test_blind_scorer.py`, `tests/test_import_recording.py`.
- Docs: `docs/TEAM_HANDOFF.md`.
- Results: `results/r18-blind/`, `results/r18-silent/`, `results/r18-real/`, `results/packets/round18/`.
- **Not changed:** anything under `jatayu/` or `web/`.

**A mistake I made and fixed:** I first wrote the new scorer to `eval/blind.py`, overwriting the existing round-7 off-template blind runner (used by `eval/ner_baseline.py`). I noticed it from the diff, restored the original from `66dab77` byte for byte (zero diff) and moved my code to `eval/blind_scenes.py`. Re-scoring the saved blind outputs afterwards gave identical metrics. The commits `22616f6` to `7f68d44` still contain the overwritten version; the run log rows for the first run show runner `eval.blind`.

## Limits

9 scenes and 32 truth entries: one entry moves a rate by 3 points. Synthetic Piper voices only. The silent-error metric treats any flag as a flag, and nearly every entry has one. dev-A and dev-B label in their metrics files carries `-dirty` (an unrelated log file was modified). Real-speech, real-microphone and Edge results do not exist.
