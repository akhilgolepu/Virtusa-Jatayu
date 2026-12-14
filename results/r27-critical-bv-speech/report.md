# Blind vitals v1: speech run

Build `edc3f9c`, file SHA-256 `ef8aa4dbee306ca846dc5808f78f96f3fa676a043def0e5f84c067cabaaed173`, recogniser cuda. Scored by the rules in the file's header (choices left open: `eval/blind_vitals.py`).

## Vitals by type

| type | truth | found | correct | **silent wrong vital** | right patient | Unassigned | wrong patient, flagged | **wrong patient, silent** |
|---|---|---|---|---|---|---|---|---|
| hr | 8 | 6 | 5 | 1 | 4 | 2 | 0 | 0 |
| bp | 5 | 1 | 1 | 0 | 0 | 1 | 0 | 0 |
| rr | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| spo2 | 6 | 5 | 4 | 1 | 4 | 1 | 0 | 0 |
| temp | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| glucose | 2 | 1 | 0 | 1 | 0 | 1 | 0 | 0 |
| gcs | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| pain | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 0 |
| all | 31 | 14 | 11 | 3 | 8 | 6 | 0 | 0 |

GCS components (bonus): 0 of 1 read (the reader keeps the total only).

## Every vital

| scene | line | truth | read | words | patient | warnings |
|---|---|---|---|---|---|---|
| V1_chest_pain_trend | [2] | hr 108 (P1) | — | — | - (None) | — |
| V1_chest_pain_trend | [3] | bp 158/96 (P1) | — | — | - (None) | — |
| V1_chest_pain_trend | [4] | spo2 93 (P1) | SpO2 90 % **SILENT WRONG VITAL** | Sats 90 | right (P1) | — |
| V1_chest_pain_trend | [6] | hr 96 (P1) | Heart rate 90/min **SILENT WRONG VITAL** | pulse 90 | unassigned (None) | — |
| V1_chest_pain_trend | [6] | bp 140/88 (P1) | Blood pressure 140/88 mmHg | 140 over 88 | unassigned (None) | — |
| V2_two_patients_vitals_switch | [2] | hr 84 (P1) | Heart rate 84/min | heart rate 84 | right (P1) | patient_assumed |
| V2_two_patients_vitals_switch | [2] | bp 122/78 (P1) | — | — | - (None) | — |
| V2_two_patients_vitals_switch | [4] | hr 114 (P2) | — | — | - (None) | — |
| V2_two_patients_vitals_switch | [4] | bp 100/62 (P2) | — | — | - (None) | — |
| V2_two_patients_vitals_switch | [4] | rr 24 (P2) | — | — | - (None) | — |
| V2_two_patients_vitals_switch | [5] | spo2 97 (P2) | SpO2 97 % | Sets 97 | right (None) | — |
| V3_glucose_units | [2] | glucose 54 mg/dL (P1) | — | — | - (None) | — |
| V3_glucose_units | [4] | glucose 112 not stated (P1) | Blood glucose 112 mg/dL **SILENT WRONG VITAL** | sugar 112 | unassigned (None) | — |
| V4_head_injury_gcs | [2] | gcs 11 (P1) | — | — | - (None) | — |
| V4_head_injury_gcs | [4] | rr 18 (P1) | — | — | - (None) | — |
| V4_head_injury_gcs | [4] | spo2 95 (P1) | SpO2 95 % | sets 95 | unassigned (None) | — |
| V4_head_injury_gcs | [5] | gcs 9 (P1) | — | — | - (None) | — |
| V5_numbers_that_are_not_vitals | [3] | temp 35.4 C (P1) | — | — | - (None) | — |
| V5_numbers_that_are_not_vitals | [6] | pain 4 (P1) | Pain score 4/10 | Pain 4 out of 10 | unassigned (None) | — |
| V6_critical_values | [2] | temp 39.8 C (P1) | — | — | - (None) | — |
| V6_critical_values | [3] | hr 132 (P1) | Heart rate 132/min | Heart rate 132 | right (P1) | — |
| V6_critical_values | [4] | bp 82/46 (P1) | — | — | - (None) | — |
| V6_critical_values | [5] | rr 30 (P1) | — | — | - (None) | — |
| V6_critical_values | [5] | spo2 88 (P1) | SpO2 88 % | sats 88 | right (P1) | vital_critical, vital_critical |
| V7_burns_described_patients | [2] | hr 92 (P_cook) | Heart rate 92/min | pulse 92 | right (None) | — |
| V7_burns_described_patients | [2] | spo2 99 (P_cook) | SpO2 99 % | SATs 99 | right (None) | — |
| V7_burns_described_patients | [3] | hr 120 (P_boy) | Heart rate 120/min | pulse 120 | right (None) | — |
| V8_corrections_and_sound_alikes | [2] | spo2 91 (P1) | — | — | - (None) | — |
| V8_corrections_and_sound_alikes | [3] | hr 118 (P1) | Heart rate 118/min | Heart rate 118 | unassigned (None) | — |
| V8_corrections_and_sound_alikes | [4] | rr 38 (P1) | — | — | - (None) | — |
| V8_corrections_and_sound_alikes | [6] | rr 26 (P1) | — | — | - (None) | — |

Corrected value (V8 line 2, 89 then 91): V8_corrections_and_sound_alikes: old value stored no

Extra vitals (read on a truth line, matching no truth vital): none

## Injuries

Found 1 of 6, correct (side too) 1.

| scene | line | truth | read | patient | read instead |
|---|---|---|---|---|---|
| V2_two_patients_vitals_switch | [1] | graze right elbow (P1) | — | - (None) |  |
| V2_two_patients_vitals_switch | [3] | pain left hip (P2) | — | - (None) |  |
| V4_head_injury_gcs | [1] | laceration back head (P1) | — | - (None) | fell from a ladder |
| V5_numbers_that_are_not_vitals | [6] | pain right wrist (P1) | — | - (None) |  |
| V7_burns_described_patients | [1] | burn left hand and forearm (P_cook) | — | - (None) |  |
| V7_burns_described_patients | [1] | burn right foot (P_boy) | burn on his right foot | right (None) |  |

Complaints (not scored by the header): V1_chest_pain_trend chest pain: found ['crushing chest pain']; V4_head_injury_gcs fall from ladder: found ['fell from a ladder']

## False entries on no_entry lines, by tag

- historical_vital (vital): 1
- oxygen_flow_in_vitals_line (drug): 1
- chatter (drug): 1
- historical_mention (drug): 1
  - V3_glucose_units line 5: vital Blood glucose 3.1 mmol/L ("sugar was 3.1") warned
  - V4_head_injury_gcs line : drug rescrate 18.0 ("Rescrate 18 sets 95 and 15 liters.") warned
  - V5_numbers_that_are_not_vitals line : drug control 9.0 ("Control Unit 9 at Block 212 Flat 44.") warned
  - V5_numbers_that_are_not_vitals line : drug metaprolo 50.0 ("She takes Metaprolo 50 twice a day.") warned

## Drugs and procedures (blind v2 scorer, unchanged)

Truth 5, found 3, correct 2, incomplete 0, wrong 1, missed 2, entries made 9, false (headline) 6, **silent dangerous errors 0**.

| scene | truth | found | correct | incomplete | wrong | false | silent dangerous | false by tag | warnings |
|---|---|---|---|---|---|---|---|---|---|
| V1_chest_pain_trend | 1 | 0 | 0 | 0 | 0 | 1 | 0 | false_wrong_drug 1 | drug_not_in_lexicon 1 |
| V2_two_patients_vitals_switch | 0 | 0 | 0 | 0 | 0 | 1 | 0 | false_no_truth_for_these_lines 1 | ambiguous_dose 1; dose_without_unit 1; drug_not_in_lexicon 1; patient_assumed 1 |
| V3_glucose_units | 1 | 1 | 0 | 0 | 1 | 0 | 0 |  | ambiguous_dose 1; dose_without_unit 1 |
| V4_head_injury_gcs | 0 | 0 | 0 | 0 | 0 | 1 | 0 | false_oxygen_flow_in_vitals_line 1 | ambiguous_dose 1; dose_without_unit 1; drug_not_in_lexicon 1 |
| V5_numbers_that_are_not_vitals | 0 | 0 | 0 | 0 | 0 | 2 | 0 | false_chatter 1; false_historical_mention 1 | dose_without_unit 2; drug_not_in_lexicon 2; ambiguous_dose 1; possible_not_given 1 |
| V6_critical_values | 1 | 1 | 1 | 0 | 0 | 1 | 0 | false_no_truth_for_these_lines 1 | ambiguous_dose 1; dose_without_unit 1; drug_not_in_lexicon 1 |
| V7_burns_described_patients | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  |  |
| V8_corrections_and_sound_alikes | 1 | 1 | 1 | 0 | 0 | 0 | 0 |  |  |

## Warnings per 10 entries

Drug and procedure entries 7.78; vitals 1.43; together 3.91.

## Voices

- V1_chest_pain_trend: l2arctic-ASI, libritts_r-251, vctk-p240 (low engine, 20 dB)
- V2_two_patients_vitals_switch: l2arctic-RRBI, libritts_r-710, vctk-p264 (medium siren, 10 dB)
- V3_glucose_units: l2arctic-SVBI, libritts_r-462, vctk-p245 (low engine, 20 dB)
- V4_head_injury_gcs: l2arctic-TNI, libritts_r-180, vctk-p298 (high engine, 5 dB)
- V5_numbers_that_are_not_vitals: libritts_r-17, vctk-p248, vctk-p269 (low engine, 20 dB)
- V6_critical_values: libritts_r-361, vctk-p251, vctk-p287 (medium siren, 10 dB)
- V7_burns_described_patients: libritts_r-793, vctk-p286, vctk-p376 (low engine, 20 dB)
- V8_corrections_and_sound_alikes: l2arctic-ASI, libritts_r-771, vctk-p313 (high siren, 5 dB)
