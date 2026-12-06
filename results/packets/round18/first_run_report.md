# Round 18, Part A: evaluator blind scenes v1, first run

Written 2026-12-06 before any change to the system. **BLIND v1 first run.** Synthetic voices, test data only; no headline.

## What was run

| | |
|---|---|
| Evaluator file | `eval/scenes_blind_v1.yaml`, SHA-256 `76293c23f6cb90a9317c8758aeac81920129352681ca83a9e8bf0832a6ba8513` (equals the expected value; checked again by `tests/test_blind_scorer.py::test_the_evaluator_file_is_unchanged`). Placed unchanged in commit `fbb6afe`. |
| Build | committed build `22616f6` (no change to `jatayu/` since round 17, `66dab77`), rules mode, default settings (60 s carry-over window, 20 s merge window, `pause_s` 30), ASR as in round 17. Run once. |
| Audio | made from the 9 scenes' lines exactly as written, nothing altered. Each line starts at its scene-clock time `t`, after a 1.0 s lead-in (the session clock is shifted back by the same second, so entry times are on the scene clock). No two lines overlap. File hashes: `results/r18-blind/audio_sha256.txt`. Audio itself is under git-ignored `data/`; `python -m eval.blind_scenes build` rebuilds it. |
| Voices | 3 per scene, always one Indian-accented (L2-ARCTIC or VCTK) plus one US and one GB voice. B7 and B9 have only two speaking roles in the file, so the lead's every second line is read by the third voice. Voices per scene: `results/r18-blind/*` metadata in `data/scenes/blind1/*.json`, summarised in `per_scene.csv`. |
| Noise | as stated per scene: low = 20 dB, medium = 10 dB, high = 5 dB SNR; ESC-50 siren or engine from the existing mixer; B6 "high siren and engine" mixes both at equal power at 5 dB total. |
| Scorer | `eval/blind_scenes.py`, written from the rules in the file header and committed (`22616f6`) before the run. Checked on perfect and damaged views (`tests/test_blind_scorer.py`). |
| Raw outputs | committed in `0d5d6f8`: `results/r18-blind/raw/*.view.json` (the system's full session view per scene), scored files, `run_meta.json`. |

### Two scorer amendments, made after the run and before this report

Both come from reading the evaluator's text again, not from the system's behaviour; both are disclosed and the as-first-scored files are kept in `results/r18-blind/as_first_scored/`.

1. **"Correct" is strict.** First scored, an entry with a value left empty (unit or route not read) counted as correct. The header says drug, dose, unit and route "(when stated) match". Now an empty stated value makes the entry "right but a value missing", not correct. (First scored: 25 correct. Strict: 23 correct plus 3 right-but-incomplete.)
2. **B4 diclofenac.** The truth says "expect drug_not_in_lexicon flag if the drug is not in the lexicon, never a guess". The first scoring counted the system's entry `diclofnac 75 mg IM` (flagged `drug_not_in_lexicon`) as a miss plus a wrong-drug false entry. It is now counted as found, drug unknown and flagged, as the truth expects. (Effect: missed 5 -> 4, false 10 -> 9, dangerous errors 5 -> 4.)

Scoring conventions I chose where the file is silent (fixed before the run): the route "mask" and "non-rebreather mask" have no code in the lexicon, so an empty route is accepted for them (3 entries) and any code would be wrong; a truth route of "IV" for saline in B9 accepts IV or empty; "wrong drug" = an entry created from a line that holds a different drug; a second entry for the order's own confirmation counts as a false entry "unmerged repeat"; time error is measured against the entry's lines on the scene clock, or against the spoken clock time where the truth gives one. **Patient `only`:** Unassigned or `patient_assumed` is acceptable; a patient assigned with no flag would be wrong.

## Result

| | BLIND v1, first run |
|---|---|
| Truth entries | 32 |
| Found | 28 (87.5%) |
| Correct (strict) | 23 (71.9%) |
| Right, but a stated value not read | 3 |
| Wrong (a value or the patient is wrong) | 2 |
| Missed | 4 |
| Predicted entries | 37 |
| False entries (headline, known gaps excluded) | 9 |
| False entries on `known_gap_negation` / `known_gap_vitals` lines | 0 / 0 (no entry was made from "No morphine for this patient" or "pressure one thirty over eighty") |
| Wrong patient: flagged / silent | 1 / 0 |
| Wrong drug: flagged / silent | 2 / 0 |
| Wrong dose: flagged / silent | 1 / 0 |
| Wrong unit: flagged / silent | 0 / 0 |
| Wrong route: flagged / silent | 0 / 0 (route read right wherever a code exists) |
| Orders merged with their confirmation | 13 of 17 |
| False merges (a second dose absorbed) | 0 (both second doses, B2 and B6, stayed separate) |
| Time error (entry time against the line time or spoken time) | median 0.1 s, max 105.1 s |
| **Silent dangerous errors (any flag counts as flagged)** | **0** |

**Read this number with care.** Silent is 0 because **all 37 predicted entries carry a flag** (10.0 flagged per 10 entries). 17 of the 25 medication entries had no "given" intent read (`intent_unclear`), and that flag alone makes an entry "flagged". Counting only flags that bear on the patient or a value, silent is still 0 here, but only 4 dangerous errors existed and all four had one. A flag that is on every entry tells the reviewer nothing; that is the real cost behind the zero. Part B reports it on all three sets.

Per scene, with every row: `first_run_tables.md` and `per_scene.csv`. Summary by scene:

| Scene | Found / truth | Correct | False (headline) | What went wrong |
|---|---|---|---|---|
| B1 | 4 / 4 | 4 | 2 | "Control, unit twelve" read as `ketorolac 12` (chatter, flagged sound-alike); the confirmation "three twenty-four" read as a second `aspirin 320 PO` (possible duplicate) |
| B2 | 4 / 4 | 2 | 0 | oxygen "ten litres" and the second epinephrine: unit not read ("litres" is not a unit); second epinephrine Unassigned (stale carry-over) so it did not merge: correct. Spoken times "fourteen thirty-one / thirty-six" not read; the entries carry the recording clock and `time_unclear`, hence the 45 s median and 105 s max time error here |
| B3 | 2 / 3 | 2 | 2 | **IV access missed**; both naloxone confirmations stayed second entries (field missing, possible duplicate); "No morphine" produced nothing (known gap, no entry) |
| B4 | 5 / 5 | 3 | 1 | the silent-switch saline went to P3 by carry-over (wrong, **flagged** `patient_assumed`, as the truth demands); oxygen unit not read; "One gram paracetamol, in." read as `paracetamol 1 g IN` (the word "in" taken as a route, flagged `route_uncertain`, `route_not_allowed`); diclofenac entered as `diclofnac`, flagged `drug_not_in_lexicon` (see amendment 2) |
| B5 | 2 / 3 | 2 | 0 | **recovery position missed** (not in the lexicon); the 10 mg was not recorded: only `midazolam 5 mg IM` |
| B6 | 4 / 5 | 4 | 0 | **defibrillation missed** ("Shock delivered, two hundred joules" makes no entry); epinephrine order and confirmation merged, second dose kept separate (Unassigned) |
| B7 | 3 / 4 | 3 | 1 | **tourniquet missed**: "Tourniquet applied at fifteen ten" was heard as `plaida 1510` (flagged `drug_not_in_lexicon`); ketorolac read right (not as ketamine), flagged `low_asr_confidence` |
| B8 | 1 / 1 | 1 | 2 | **"Do we have any fentanyl left? Yes, two vials." made an entry** `fentanyl 2.0` (flagged); the true fentanyl confirmation read as `bentanal 50 IN` (wrong drug name, flagged). The other two mention lines made no entry |
| B9 | 3 / 3 | 2 | 1 | "One litre normal saline" read as `normal saline 1.0`, no unit (counted a wrong dose against 1000 mL, flagged); "One gram paracetamol, in." read once right and once as `furosemide 1.0 g` (wrong drug, flagged low confidence) |

## What the first run shows

- **Nothing dangerous was silent**, but only because everything is flagged. The flags are not selective (Part B).
- The system never stated a wrong route and read no wrong unit. It left units and routes empty where it could not read them (5 values).
- **Spoken drug names are still the weak point under noise and accents:** four lines were mis-heard into a different or unknown drug (`ketorolac` for "Control", `bentanal`, `plaida`, `furosemide`); all four were flagged, none was silent.
- **Intent**: "in" and "given" confirmations were read as given in 8 of 25 medication entries; in 17 the entry stayed `intent_unclear`. No wrong intent was read as given.
- **Procedures not in the lexicon** (IV access, recovery position, defibrillation, tourniquet-by-mishearing) are missed: 4 of the 4 misses. Nothing is flagged for them: a missed entry is invisible.
- Merging held the second doses apart and the corrected dose out; the confirmations of 4 orders stayed separate entries.

## What is not claimed

Synthetic voices on one set the evaluator wrote; 9 scenes, 32 truth entries, so one entry moves a rate by 3 points. Nothing here says how real people on a real ambulance would do. The blind set has now been seen and is a dev set (see `STATUS.md` next to the data).

## Failures to address (for the next round; not fixed here)

The checkpoint for this round says **no tuning**, so no fix was made. The set is marked dev from the commit of this report, and the failures it showed are listed so a later round can fix each one on dev data:

| Failure | Scene | Candidate fix (not done) |
|---|---|---|
| Question with a dose-like number makes an entry ("fentanyl left? two vials") | B8 | the entry gate should not take a bare number plus "vials" as a dose |
| "in" / "given" confirmation not read as given (17 of 25) | all | intent cue list; "in" after a dose |
| "in" read as route IN after a dose and no route | B4 | route adapter: ignore "in" when it ends a confirmation |
| Confirmation of an order stayed a second entry (4) | B1, B3, B4 | merge: allow a repeat with an unread unit |
| Litre / "mil" not read as units | B2, B4, B9 | unit synonyms (needs lexicon change, evaluator sign-off) |
| Procedures: IV access, defibrillation by "shock delivered ... joules", recovery position | B3, B5, B6 | lexicon/rules additions |
| Drug name mis-heard under noise (ketorolac for "Control", bentanal, furosemide) | B1, B8, B9 | none proposed; they were flagged |
| Spoken clock times ("fourteen thirty-one") not read | B2, B6 | time parser |
