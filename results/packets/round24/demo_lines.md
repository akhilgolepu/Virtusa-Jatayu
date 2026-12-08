# Round 24: the demo lines over 30 pairs of synthetic voices

"Before" is the Nitrostat line, "after" is the GTN line. The other six lines are the same recordings in both, mixed with the same noise, so they differ only a little. What "fully right" means is in `eval/r24_lines.py`.

## Current build, kept recordings (`results/r24-lines-2`)

| Line | Said | Before: pairs fully right | After: pairs fully right |
|---|---|---|---|
| 1 | Patient one is the driver, with chest pain. | 28 of 30 | 27 of 30 |
| 2 | We gave patient one aspirin orally, three hundred milligrams. | 24 of 30 | 24 of 30 |
| 3 | before: We gave patient one Nitrostat, four hundred micrograms, under the tongue.<br>after: GTN spray, four hundred micrograms, under the tongue. | 18 of 30 | 10 of 30 |
| 4 | There is another woman in the car. She has a broken leg. | 30 of 30 | 29 of 30 |
| 5 | I gave morphine, five milligrams, intravenous. | 25 of 30 | 24 of 30 |
| 6 | Patient two is the woman in the car. | 24 of 30 | 24 of 30 |
| 7 | We gave patient two paracetamol, one gram, intravenous. | 26 of 30 | 26 of 30 |
| | **All four drug lines (2, 3, 5, 7)** | 10 of 30 | 6 of 30 |
| | **All seven lines** | 7 of 30 | 3 of 30 |
| | **Silent dangerous errors** (a wrong value, no warning) | 0 | 0 |
| | False entries with no warning | 0 | 0 |

## The same recordings before the dose-form fix (`results/r24-lines-2-before-form-fix`)

| Line | Said | Before: pairs fully right | After: pairs fully right |
|---|---|---|---|
| 1 | Patient one is the driver, with chest pain. | 28 of 30 | 27 of 30 |
| 2 | We gave patient one aspirin orally, three hundred milligrams. | 24 of 30 | 24 of 30 |
| 3 | before: We gave patient one Nitrostat, four hundred micrograms, under the tongue.<br>after: GTN spray, four hundred micrograms, under the tongue. | 18 of 30 | 8 of 30 |
| 4 | There is another woman in the car. She has a broken leg. | 30 of 30 | 29 of 30 |
| 5 | I gave morphine, five milligrams, intravenous. | 25 of 30 | 24 of 30 |
| 6 | Patient two is the woman in the car. | 24 of 30 | 24 of 30 |
| 7 | We gave patient two paracetamol, one gram, intravenous. | 26 of 30 | 26 of 30 |
| | **All four drug lines (2, 3, 5, 7)** | 10 of 30 | 5 of 30 |
| | **All seven lines** | 7 of 30 | 2 of 30 |
| | **Silent dangerous errors** (a wrong value, no warning) | 0 | 0 |
| | False entries with no warning | 0 | 0 |

## First run, recordings not kept, before the dose-form fix (`results/r24-lines`)

The speech synthesis gives other audio each time, so this is a second sample.

| Line | Said | Before: pairs fully right | After: pairs fully right |
|---|---|---|---|
| 1 | Patient one is the driver, with chest pain. | 29 of 30 | 29 of 30 |
| 2 | We gave patient one aspirin orally, three hundred milligrams. | 22 of 30 | 23 of 30 |
| 3 | before: We gave patient one Nitrostat, four hundred micrograms, under the tongue.<br>after: GTN spray, four hundred micrograms, under the tongue. | 12 of 30 | 8 of 30 |
| 4 | There is another woman in the car. She has a broken leg. | 30 of 30 | 30 of 30 |
| 5 | I gave morphine, five milligrams, intravenous. | 22 of 30 | 24 of 30 |
| 6 | Patient two is the woman in the car. | 27 of 30 | 27 of 30 |
| 7 | We gave patient two paracetamol, one gram, intravenous. | 25 of 30 | 24 of 30 |
| | **All four drug lines (2, 3, 5, 7)** | 9 of 30 | 6 of 30 |
| | **All seven lines** | 6 of 30 | 5 of 30 |
| | **Silent dangerous errors** (a wrong value, no warning) | 0 | 0 |
| | False entries with no warning | 2 | 2 |

## Round 23's own run of the old lines, for comparison

Aspirin 26, Nitrostat 13, morphine 25, paracetamol 27 of 30. All four right in 11. **One silent dangerous error: aspirin 300 mg read as 200 mg (pair 24).** That script looked for the right entry anywhere in the session.

## Every line that was not fully right, current build


| Pair | Voices | Version | Line | Heard | What was wrong | Warning |
|---|---|---|---|---|---|---|
| 0 | vctk-p236 + ryan | both | 7 | We gave patient two paracetamol, one ground, intravenous. | no unit | dose_without_unit |
| 1 | libritts_r-177 + vctk-p248 | before | 3 | We gave patient one nitrostat 400 micrograms under the tone. | no route | drug_not_in_lexicon |
| 1 | libritts_r-177 + vctk-p248 | after | 3 | GTN spray, 400 micrograms under the tone. | no route | patient_assumed |
| 2 | arctic-slp + libritts_r-11 | before | 2 | We gave patient 1 aspirin already, 300 milligrams. | no route | none |
| 2 | arctic-slp + libritts_r-11 | after | 2 | We gave patient one aspirin already, 300 milligrams. | no route | none |
| 2 | arctic-slp + libritts_r-11 | after | 3 | Heedian spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 3 | vctk-p225 + vctk-p251 | before | 3 | We gave patient one nitrostat 400 micrograms under the tone. | no route | drug_not_in_lexicon |
| 3 | vctk-p225 + vctk-p251 | after | 3 | GTN spray, 400 micrograms under the tone. | no route | patient_assumed |
| 4 | vctk-p225 + vctk-p229 | before | 3 | We gave patient one nitrostat 400 micrograms under the tone. | no route | drug_not_in_lexicon |
| 4 | vctk-p225 + vctk-p229 | both | 5 | I gave morphine five milligrams and Trevinas. | no route | none |
| 6 | vctk-p248 + libritts_r-11 | after | 3 | Heating spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 7 | vctk-p230 + libritts_r-233 | after | 3 | Heating spray, 400 micrograms under the tongue. | 0 entries | none |
| 7 | vctk-p230 + libritts_r-233 | before | 5 | I gave morphine 5 mg in Trevenas. | no route | none |
| 7 | vctk-p230 + libritts_r-233 | after | 5 | I gave morphine five milligrams in Trevenas. | no route | none |
| 7 | vctk-p230 + libritts_r-233 | both | 6 | Patient, too, is the woman in the car. | number not read | none |
| 7 | vctk-p230 + libritts_r-233 | after | 7 | We gave patient 2-paracetamol, 1 gram, and travines. | no route | none |
| 9 | libritts_r-0 + vctk-p233 | before | 3 | We gave patient one extra stat, 400 micrograms under the tongue. | 0 entries | none |
| 9 | libritts_r-0 + vctk-p233 | both | 6 | Haitian too is the woman in the car. | number not read | none |
| 10 | vctk-p248 + arctic-aup | both | 2 | We gave patient 1 aspirin early, 300 milligrams. | no route | none |
| 11 | kusal + l2arctic-TNI | before | 3 | Retail patient 1 nitrostat for 100 micrograms under the tone. | 0 entries | none |
| 11 | kusal + l2arctic-TNI | after | 3 | Tritium spray for 100 micrograms under the tone. | 0 entries | none |
| 11 | kusal + l2arctic-TNI | both | 5 | Ideal morphine, 5 mg, intravenous. | intent unclear | none |
| 12 | alan + vctk-p227 | before | 3 | We gave patient one nitrostat 400 micrograms under the tonne. | no route | drug_not_in_lexicon |
| 12 | alan + vctk-p227 | after | 3 | DTN spray, 400 micrograms under the tonne. | 0 entries | none |
| 13 | vctk-p226 + vctk-p228 | after | 3 | GTN spray, 400 micrograms under the tonne. | no route | patient_assumed |
| 14 | libritts_r-45 + l2arctic-RRBI | before | 3 | We gave patients one nitros tag for a hundred microbranes and naloxone. | dose 1.0; no unit; no route | dose_without_unit, patient_assumed, sound_alike_drug |
| 14 | libritts_r-45 + l2arctic-RRBI | after | 3 | GTN spray for 100 megaproms under the tone. | dose 100.0; no unit; no route | dose_without_unit, patient_assumed |
| 14 | libritts_r-45 + l2arctic-RRBI | after | 5 | ITA morphine, 5 milligrams, intravenous. | intent unclear | none |
| 14 | libritts_r-45 + l2arctic-RRBI | before | 7 | With a patient 2, paracetamol, one gram, intravenous. | intent unclear | none |
| 14 | libritts_r-45 + l2arctic-RRBI | after | 7 | With a patient 2 plus atamol, one gram, intravenous. | drug salbutamol; intent unclear | drug_not_in_lexicon |
| 16 | vctk-p233 + alan | both | 6 | Patient who's the woman in the car. | number not read | none |
| 17 | l2arctic-RRBI + ryan | both | 1 | Haitian one is a driver with chest pain. | number not read | none |
| 17 | l2arctic-RRBI + ryan | both | 2 | With the addition, one is spent over 300 milligrams. | 0 entries | none |
| 17 | l2arctic-RRBI + ryan | after | 3 | GTN spray, 400 micrograms under the tum. | no patient; no route | none |
| 17 | l2arctic-RRBI + ryan | after | 4 | There is another woman in the cart. She has a buck on lead. | nobody new | none |
| 17 | l2arctic-RRBI + ryan | before | 6 | Tension 2 is the woman in the car. Thank you. | number not read | none |
| 17 | l2arctic-RRBI + ryan | after | 6 | Tation 2 is the woman in the car. | 1 entries; number not read | dose_without_unit, drug_not_in_lexicon |
| 18 | libritts_r-404 + libritts_r-102 | after | 3 | He and spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 19 | arctic-aup + l2arctic-RRBI | before | 3 | We take patient 1 nitrostat for 100 micrograms under the term. | 0 entries | none |
| 19 | arctic-aup + l2arctic-RRBI | after | 3 | Chitian sprite, 400 microbrands, and adetone. | 0 entries | none |
| 19 | arctic-aup + l2arctic-RRBI | both | 5 | I did morphine, 5 milligrams, intravenous. | intent unclear | none |
| 20 | libritts_r-233 + vctk-p226 | after | 1 | Hation 1 is the driver with chest pain. | 1 entries; number not read | dose_without_unit, drug_not_in_lexicon |
| 20 | libritts_r-233 + vctk-p226 | both | 2 | The gay patient won aspirin orally, 300 milligrams. | no patient; intent unclear | none |
| 20 | libritts_r-233 + vctk-p226 | before | 3 | We gave patient one nitrous that 400 micrograms under the tongue. | 0 entries | none |
| 20 | libritts_r-233 + vctk-p226 | after | 3 | GTN spray, 400 micrograms under the tonne. | no patient; no route | none |
| 21 | libritts_r-318 + ryan | both | 1 | Haitian one is the driver with chest pain. | number not read | none |
| 22 | libritts_r-177 + vctk-p225 | before | 3 | We gave patient one letter of staph, 400 micrograms, under the tongue. | drug staph | drug_not_in_lexicon |
| 22 | libritts_r-177 + vctk-p225 | after | 3 | GTN spray, 400 micrograms under the tone. | no route | patient_assumed |
| 23 | vctk-p228 + libritts_r-11 | after | 3 | Yeti and spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 24 | vctk-p236 + vctk-p251 | both | 2 | We gave patient one asp in only 300 milligrams. | 0 entries | none |
| 24 | vctk-p236 + vctk-p251 | before | 3 | We gave patient one nitrostat 400 micrograms under the tone. | no route | drug_not_in_lexicon |
| 24 | vctk-p236 + vctk-p251 | after | 3 | GTN spray, 400 micrograms under the town. | no route | patient_assumed |
| 24 | vctk-p236 + vctk-p251 | both | 6 | Patient who is the woman in the car. | number not read | none |
| 24 | vctk-p236 + vctk-p251 | both | 7 | We gave patient two paracetamol, one gram, and trolinas. | no route | none |
| 25 | vctk-p236 + arctic-ksp | before | 3 | We gave patient one nitrostat for 100 micrograms under the tongue. | 0 entries | none |
| 25 | vctk-p236 + arctic-ksp | after | 3 | GTN spray 400 micrograms under the tank. | no route | patient_assumed |
| 26 | libritts_r-555 + libritts_r-678 | after | 3 | Heedian spray, 400 micrograms under the tongue. | 0 entries | none |
| 26 | libritts_r-555 + libritts_r-678 | both | 6 | He should choose the woman in the car. | number not read | none |
| 27 | alan + vctk-p227 | after | 3 | DTN spray, 400 micrograms under the tonne. | 0 entries | none |
| 27 | alan + vctk-p227 | both | 5 | I gave morphine 5 milligrams in Trevenis. | no route | none |
| 28 | libritts_r-102 + libritts_r-177 | after | 3 | Heat and spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 28 | libritts_r-102 + libritts_r-177 | before | 7 | We gave patient two paracetamol, one gramage, or venous. | no unit; no route | dose_without_unit |
| 29 | l2arctic-TNI + arctic-gka | both | 2 | We gave patient one acetone orally, 300 milligrams. | drug acetone | drug_not_in_lexicon |
