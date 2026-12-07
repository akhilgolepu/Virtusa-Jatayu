# Blind v2: first run

**BLIND v2, synthetic voices, 10 scenes, 29 truth entries.** System build `1a70947`, rules mode, one run, no tuning and no code change (`git diff 1a70947 -- jatayu web` was empty; the runner refuses to start otherwise). The scorer, its tests, the voices and the audio hashes were committed before the run (`9f99b3b`), the raw outputs right after it (`efa0e2a`). The evaluator's file has SHA-256 `e33f03e9d913cd62ef2f89ab65f7610f9c578643ab285d228082edbac27dceaa`, as given.

## Headline

The other three columns are dev sets at the same build, judged by the same code. They are there for comparison, not as results.

| Measure | **blind v2 (first run)** | dev-A | dev-B | blind v1 |
|---|---|---|---|---|
| **Silent dangerous errors** / all dangerous errors | **0** / 4 | **0** / 39 | **0** / 24 | **0** / 2 |
| Flagged (warned) entries per 10 | 8.06 (29/36) | 7.63 (148/194) | 7.14 (120/168) | 7.50 (27/36) |
| Flag precision (header: wrong or false) | 44.8% (13/29) | 40.5% (60/148) | 40.0% (48/120) | 25.9% (7/27) |
| Flag recall (header: wrong or false) | 100.0% (13/13) | 98.4% (60/61) | 96.0% (48/50) | 100.0% (7/7) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 20.0% (4/20) | 30.7% (39/127) | 25.0% (24/96) | 9.1% (2/22) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (4/4) | 100.0% (39/39) | 100.0% (24/24) | 100.0% (2/2) |
| Entry precision (found / predicted) | 66.7% (24/36) | 83.0% (161/194) | 78.6% (132/168) | 83.3% (30/36) |
| Entry recall (found / truth) | 82.8% (24/29) | 85.6% (161/188) | 80.5% (132/164) | 93.8% (30/32) |
| Procedure recall | 63.6% (7/11) | 67.9% (19/28) | 76.9% (20/26) | 85.7% (6/7) |
| Fully correct entries / truth | 48.3% (14/29) | 54.3% (102/188) | 56.1% (92/164) | 81.2% (26/32) |
| False entries (with no warning) | 12 (0) | 33 (1) | 36 (2) | 6 (0) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

There are no known-gap false entries on blind v2 (no entry came from a `known_gap_negation` or `known_gap_vitals` line), so nothing was left out of the headline.

**Silent dangerous errors: none, so there is no case to list.** The four dangerous errors, all with a warning:

| Scene | Said | Read | Warnings |
|---|---|---|---|
| C4 line 6 | tramadol 50 mg IV | **ketorolac** 50 mg IV | `dose_out_of_range`, `patient_unassigned`, `sound_alike_drug` |
| C4 line 7 | tramadol 50, IV, in | **ketorolac** 50 IV, no unit | `dose_without_unit`, `patient_unassigned`, `possible_duplicate`, `sound_alike_drug` |
| C4 line 4 | GTN spray 400 micrograms under the tongue | "spray" 400 mcg SL (heard as "Ye and spray") | `drug_not_in_lexicon`, `patient_unassigned` |
| C4 line 5 | one puff GTN | nitroglycerin **1**, SL, no unit (truth 400 mcg) | `dose_without_unit`, `patient_unassigned` |

## What went wrong

1. **Tramadol was guessed as ketorolac, twice.** The header says it must never be guessed as another drug. The recogniser wrote "tramadol" correctly both times; the fuzzy drug match then took it for "toradol", an alias of ketorolac. The warnings were there, but this is a failure of the rule, not a recogniser error. "Control, unit four" in C10 also became a ketorolac entry (false, warned).
2. **Recall is lower than on blind v1**: 24 of 29 entries found (30 of 32 on v1) and only 14 of 29 fully correct (26 of 32 on v1). Nine entries were right but had an empty value, mostly the route.
3. **Five truth entries missed**: cervical collar ("cervical color"), nasopharyngeal airway ("Nusopharyngeal"), supraglottic airway ("i-gel" heard as "Agile"), head dressing ("Headdressing") and tramadol (above). The first four are procedure words that the recogniser misspelled.
4. **Twelve false entries**, all with a warning. Six are second entries for an order that was found (confirmations that did not merge, because the dose or unit was not repeated or was misheard). Three are wrong drugs (above). One comes from a historical mention (C6 line 1, "admitted a Zalem 10 milligrams", intent unclear), one from radio chatter (C10), and one from "Disprin" heard as "The splint".
5. **More warnings than on any other set**: 8.06 per 10 entries. 27 of the 29 warned entries carry `patient_unassigned`.

## The new rules

| Rule | Result |
|---|---|
| `unnamed_switch` (C1) | Both entries are Unassigned, so neither is a wrong patient. **This is the clock, not understanding**: they came after the carry-over limits, and the system did not notice that "the passenger" was somebody new. The same words a few seconds after a patient tag would have been carried over to patient 1 |
| `described_switch` (C5) | 2 of 3 found, both Unassigned. Nobody was numbered in this scene, so there was nothing to carry over |
| `silent_switch` (C9) | Both entries are Unassigned and warned, as the truth demands |
| `historical_mention` (C6, C10) | One false entry (C6), intent unclear, warned: not a silent error. Warfarin in C10 made no entry |
| `cancelled_order` (C6) | No entry. The recogniser wrote "to the PAM 10 milligrams", so diazepam was never read: **this does not show that a clearly heard cancelled order is handled** |
| Number sound-alikes (C2) | Fifteen was read as 15 and the second dose as 25; they did not merge |
| Unit correction (C8) | Recorded as milligrams; no entry in micrograms |
| Intent | 5 of 17 drug entries found have the true intent. For the other 12 the truth is "given" and the system says "unclear". None was read as the wrong intent |

## Per scene

"Flagged / silent" in every "wrong" column. "Merged correctly" means that the entry was found and has no second copy, as in v1; it also counts cases where only one of the two lines was read (C4 aspirin, C7 tranexamic acid). The full table is `blind_v2_per_scene.csv`.

| Scene | Truth | Found | Correct | Right, value missing | Wrong | Missed | Predicted | False | Wrong patient, flagged / silent | Wrong drug | Wrong dose | Wrong unit | Wrong route | Merged correctly | False merges | Time error, median / max (s) | Warned entries | Warnings by trigger |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1_unnamed_second_patient | 4 | 3 | 3 | 0 | 0 | 1 | 4 | 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 of 2 | 0 | 0.1 / 0.2 | 3 of 4 | patient_unassigned 3; possible_duplicate 1; repeat_too_soon 1 |
| C2_number_sound_alikes | 3 | 3 | 0 | 3 | 0 | 0 | 5 | 2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 of 3 | 0 | 0.0 / 0.1 | 5 of 5 | patient_unassigned 5; possible_duplicate 2; dose_below_range 1; sound_alike_drug 1; dose_without_unit 1; repeat_too_soon 1; low_asr_confidence 1 |
| C3_airway | 5 | 3 | 2 | 1 | 0 | 2 | 3 | 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 2 of 2 | 0 | 0.1 / 0.1 | 1 of 3 | dose_without_unit 1 |
| C4_indian_names_and_routes | 3 | 2 | 0 | 1 | 1 | 1 | 6 | 4 | 0 / 0 | 3 / 0 | 1 / 0 | 0 / 0 | 0 / 0 | 2 of 2 | 0 | 0.0 / 0.0 | 6 of 6 | patient_unassigned 6; dose_without_unit 3; sound_alike_drug 2; drug_not_in_lexicon 1; dose_out_of_range 1; possible_duplicate 1 |
| C5_described_patients | 3 | 2 | 2 | 0 | 0 | 1 | 2 | 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 of 1 | 0 | 0.1 / 0.1 | 2 of 2 | patient_unassigned 2 |
| C6_cancelled_and_historical | 1 | 1 | 1 | 0 | 0 | 0 | 3 | 2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 of 1 | 0 | 0.1 / 0.1 | 3 of 3 | patient_unassigned 2; drug_not_in_lexicon 1; ambiguous_dose 1; dose_without_unit 1; possible_duplicate 1 |
| C7_trauma_chest_pelvis | 4 | 4 | 3 | 1 | 0 | 0 | 4 | 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 of 1 | 0 | 0.1 / 0.1 | 2 of 4 | patient_unassigned 2 |
| C8_correction_and_unit | 2 | 2 | 0 | 2 | 0 | 0 | 2 | 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 of 1 | 0 | 0.1 / 0.1 | 1 of 2 | patient_unassigned 1 |
| C9_two_patients_named_then_silent | 3 | 3 | 2 | 1 | 0 | 0 | 4 | 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 of 2 | 0 | 0.0 / 0.1 | 3 of 4 | patient_unassigned 3; dose_without_unit 1; possible_duplicate 1; sound_alike_drug 1 |
| C10_chatter_with_numbers | 1 | 1 | 1 | 0 | 0 | 0 | 3 | 2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 of 1 | 0 | 0.1 / 0.1 | 3 of 3 | patient_unassigned 3; sound_alike_drug 2; ambiguous_dose 1; dose_without_unit 1; possible_duplicate 1; repeat_too_soon 1 |
| TOTAL | 29 | 24 | 14 | 9 | 1 | 5 | 36 | 12 | 0 / 0 | 3 / 0 | 1 / 0 | 0 / 0 | 0 / 0 | 10 of 16 | 0 | 0.1 / 0.2 | 29 of 36 | patient_unassigned 27; dose_without_unit 8; possible_duplicate 7; sound_alike_drug 6; repeat_too_soon 3; drug_not_in_lexicon 2; ambiguous_dose 2; dose_below_range 1; low_asr_confidence 1; dose_out_of_range 1 |

## Audio

Made from the lines as written. Every scene has three voices, one of them Indian-accented, and **none of the voices was used for dev-A, dev-B or blind v1**. Seeds are 2000 to 2009 (dev-A, dev-B and v1 used others). Who says which line is in `blind_v2_voices.csv`; the hashes of the WAV files are in `results/r20-blind2/audio_sha256.txt`.

- The Indian-accented voices are five speakers (ksp, axb, aup, slp, gka) of the Piper voice `en_US-arctic-medium`, trained on CMU ARCTIC. The CMU page (festvox.org/cmu_arctic) lists these five as Indian. Downloaded for this round into the git-ignored models folder. The model card says that all of them except ksp are distributed without a licence statement, so they are used for this test only, and no audio is committed or shipped.
- The US voices are LibriTTS-R speakers that were never used before. The GB voices are VCTK speakers that were never used before; I did not check each one's regional accent against the VCTK speaker list.
- Noise is the existing mixer: engine or siren from ESC-50 at SNR 20 dB (low), 10 dB (medium) or 5 dB (high), as in v1. The clips come from the same dev noise folder as the earlier sets, because the mixer has only that one.
- In a scene with two speaking roles the third voice says every other line of the lead, as in v1.
- Before the run I checked the new voices with one sentence that is in no scene. No scene audio was transcribed before the run.

| Scene | Noise (SNR) | Voices |
|---|---|---|
| C1_unnamed_second_patient | low engine (20 dB) | vctk-p225 (gb), arctic-ksp (in), libritts_r-11 (us) |
| C2_number_sound_alikes | high siren (5 dB) | libritts_r-45 (us), vctk-p226 (gb), arctic-axb (in) |
| C3_airway | medium engine (10 dB) | libritts_r-102 (us), arctic-aup (in), vctk-p227 (gb) |
| C4_indian_names_and_routes | low engine (20 dB) | libritts_r-177 (us), arctic-slp (in), vctk-p228 (gb) |
| C5_described_patients | high siren and engine (5 dB) | libritts_r-233 (us), vctk-p229 (gb), arctic-gka (in) |
| C6_cancelled_and_historical | medium siren (10 dB) | vctk-p230 (gb), libritts_r-318 (us), arctic-ksp (in) |
| C7_trauma_chest_pelvis | high engine (5 dB) | arctic-axb (in), vctk-p231 (gb), libritts_r-404 (us) |
| C8_correction_and_unit | low engine (20 dB) | libritts_r-555 (us), arctic-aup (in), vctk-p232 (gb) |
| C9_two_patients_named_then_silent | medium engine (10 dB) | vctk-p233 (gb), arctic-slp (in), libritts_r-678 (us) |
| C10_chatter_with_numbers | low engine (20 dB) | libritts_r-812 (us), vctk-p236 (gb), arctic-gka (in) |

## Scoring choices that the header leaves open

Fixed in `eval/blind2_scenes.py` and committed before the run. On the saved v1 views this scorer gives the same counts and the same error records as the unchanged v1 scorer (a test checks this).

- **Wrong** means a wrong value or patient. An empty value is "right but incomplete" (round 18 amendment 1) and does not count as wrong in flag precision and recall. If it did, blind v2 would have flag precision 72.4% (21/29) and recall 95.5% (21/22). The one incomplete entry with no warning is C8 midazolam without its route.
- **Buccal** is not a route that the system can record, so C8 midazolam is "right but incomplete". Counted as correct, the total would be 15 of 29.
- **"Bag valve mask"** as the route of oxygen has no code either. As with "mask" in v1, an empty route is accepted.
- **Not in the lexicon**: an entry with that flag counts as found for tramadol and for Disprin. Neither case occurred: Disprin was misheard, but aspirin was read from line 3.
- **Sites** (scalp, right nostril) are in the truth but not in the header's definition of a correct entry. Not scored.
- **The "spray" entry** counts as a wrong drug, because the header accepts the not-in-lexicon flag only where the truth says so.

## What this run does not show

Synthetic voices, synthetic noise, 29 entries. Zero silent errors out of four dangerous ones is a small sample. No real microphone, no real crew.
