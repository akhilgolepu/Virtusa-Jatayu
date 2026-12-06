# BLIND v1, first run: per-scene tables

Build `22616f6`, rules mode, no tuning, recogniser output not cached before this run. Evaluator file SHA-256 `76293c23f6cb90a9317c8758aeac81920129352681ca83a9e8bf0832a6ba8513`. Synthetic voices (3 per scene, one Indian-accented). Label: BLIND v1 first run. No headline.

| Scene | Truth | Found | Correct | Right but a value missing | Wrong | Missed | Predicted | False (headline) | False (known gap) | Wrong patient fl/silent | Wrong drug fl/silent | Wrong dose fl/silent | Wrong unit fl/silent | Wrong route fl/silent | Route not read | Merged right / expected | False merges | Time error median / max (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B1_rta_two_patients | 4 | 4 | 4 | 0 | 0 | 0 | 6 | 2 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 1 / 2 | 0 | 0.1 / 0.1 |
| B2_anaphylaxis_repeat_dose | 4 | 4 | 2 | 2 | 0 | 0 | 4 | 0 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 2 / 2 | 0 | 45.1 / 105.1 |
| B3_overdose_negation | 3 | 2 | 2 | 0 | 0 | 1 | 4 | 2 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0 / 2 | 0 | 0.0 / 0.0 |
| B4_three_patients_silent_switch | 5 | 5 | 3 | 1 | 1 | 0 | 6 | 1 | 0 | 1/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 1 / 2 | 0 | 0.1 / 0.2 |
| B5_seizure_correction | 3 | 2 | 2 | 0 | 0 | 1 | 2 | 0 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 2 / 2 | 0 | 0.1 / 0.1 |
| B6_cardiac_arrest | 5 | 4 | 4 | 0 | 0 | 1 | 4 | 0 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 3 / 3 | 0 | 0.1 / 22.6 |
| B7_bleeding_and_fracture_stale_gap | 4 | 3 | 3 | 0 | 0 | 1 | 4 | 1 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 2 / 2 | 0 | 0.1 / 0.1 |
| B8_drug_mentions_only | 1 | 1 | 1 | 0 | 0 | 0 | 3 | 2 | 0 | 0/0 | 1/0 | 0/0 | 0/0 | 0/0 | 0 | 1 / 1 | 0 | 0.1 / 0.1 |
| B9_single_patient_no_tags | 3 | 3 | 2 | 0 | 1 | 0 | 4 | 1 | 0 | 0/0 | 1/0 | 1/0 | 0/0 | 0/0 | 0 | 1 / 1 | 0 | 0.0 / 0.1 |
| **All 9** | 32 | 28 | 23 | 3 | 2 | 4 | 37 | 9 | 0 | 1/0 | 2/0 | 1/0 | 0/0 | 0/0 | 0 | 13 / 17 | 0 | 0.1 / 105.1 |

fl = flagged. Wrong patient counts a wrong assigned patient (an Unassigned entry is acceptable for carry-over truths and for `only`). An entry that has a value missing is not a wrong entry; it is counted as 'right but a value missing' and is blocked at confirm.

## Every miss, wrong value and false entry, by scene

**B1_rta_two_patients**
- false entry `ketorolac 12.0` (chatter, lines [1]); flags ambiguous_dose, field_missing, intent_unclear, patient_unassigned, sound_alike_drug
- false entry `aspirin 320.0 PO` (other_value_of_a_real_order, lines [4]); flags ambiguous_dose, field_missing, patient_assumed, possible_duplicate

**B2_anaphylaxis_repeat_dose**
- found, not exact: truth oxygen 10L/min non-rebreather mask (lines [4]); read `oxygen 10.0`; patient P1 -> P1 (carry_over); wrong -, missing ['unit']; flags field_missing, intent_unclear, patient_assumed
- found, not exact: truth epinephrine 0.3mg IM (lines [7, 8]); read `epinephrine 0.3 IM`; patient P1 -> None (unassigned); wrong -, missing ['unit']; flags field_missing, intent_unclear, patient_unassigned

**B3_overdose_negation**
- missed: truth IV access (lines [4]); nearest prediction: none
- false entry `naloxone 2.0mg` (unmerged_repeat, lines [3]); flags field_missing, intent_unclear, patient_unassigned, possible_duplicate
- false entry `naloxone 0.4 IV` (unmerged_repeat, lines [6]); flags field_missing, patient_unassigned, possible_duplicate

**B4_three_patients_silent_switch**
- found, not exact: truth oxygen 15L/min mask (lines [5]); read `oxygen 15.0`; patient P2 -> P2 (explicit); wrong -, missing ['unit']; flags ambiguous_dose, field_missing, intent_unclear
- found, not exact: truth normal saline 500mL (lines [7]); read `normal saline 500.0`; patient P1 -> P3 (carry_over); wrong ['patient'], missing ['unit']; flags field_missing, intent_unclear, patient_assumed
- false entry `paracetamol 1.0g IN` (unmerged_repeat, lines [9]); flags intent_unclear, low_confidence, patient_assumed, possible_duplicate, route_not_allowed, route_uncertain

**B5_seizure_correction**
- missed: truth recovery position (lines [8]); nearest prediction: none

**B6_cardiac_arrest**
- missed: truth defibrillation 200J (lines [6]); nearest prediction: none

**B7_bleeding_and_fracture_stale_gap**
- missed: truth tourniquet (lines [1]); nearest prediction: ['plaida 1510.0']
- false entry `plaida 1510.0` (no_truth_for_these_lines, lines [1]); flags ambiguous_dose, drug_not_in_lexicon, field_missing, intent_unclear

**B8_drug_mentions_only**
- false entry `fentanyl 2.0` (drug_mention, lines [3]); flags field_missing, intent_unclear, patient_assumed
- false entry `bentanal 50.0 IN` (wrong_drug, lines [5]); flags drug_not_in_lexicon, field_missing, low_asr_confidence, patient_assumed

**B9_single_patient_no_tags**
- found, not exact: truth normal saline 1000mL IV (lines [3]); read `normal saline 1.0`; patient only -> None (unassigned); wrong ['dose'], missing ['unit']; flags field_missing, intent_unclear, low_asr_confidence, patient_unassigned
- false entry `furosemide 1.0g` (wrong_drug, lines [5]); flags field_missing, intent_unclear, low_asr_confidence, patient_unassigned, unit_not_allowed
