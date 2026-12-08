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

Every line that was not fully right:

| Pair | Voices | Version | Line | Heard | What was wrong | Warning |
|---|---|---|---|---|---|---|
| 0 | vctk-p236 + ryan | before | 3 | We gave patient one nitro-stacked 400 micrograms under the tongue. | 0 entries | none |
| 1 | libritts_r-177 + vctk-p248 | both | 2 | We gave patient one aspirin or 300 milligrams. | no route | none |
| 1 | libritts_r-177 + vctk-p248 | before | 3 | We gave patient one metrostat 400 micrograms under the tongue. | drug metrostat | drug_not_in_lexicon |
| 1 | libritts_r-177 + vctk-p248 | after | 3 | GTN spray 400 micrograms under the town. | drug spray; no route | drug_not_in_lexicon, patient_assumed |
| 2 | arctic-slp + libritts_r-11 | after | 3 | Ketamine spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 2 | arctic-slp + libritts_r-11 | both | 6 | Patient is the woman in the car. | number not read | none |
| 3 | vctk-p225 + vctk-p251 | before | 3 | We gave patient one nitrostat 400 micrograms under the tone. | no route | drug_not_in_lexicon |
| 3 | vctk-p225 + vctk-p251 | after | 3 | GTN spray, 400 micrograms, under the towel. | no route | patient_assumed |
| 3 | vctk-p225 + vctk-p251 | before | 5 | I gave morphine 5mg in tardines. | no route | none |
| 5 | vctk-p226 + vctk-p232 | both | 2 | We gave patient one aspirin, nore, 300 milligrams. | no route | none |
| 5 | vctk-p226 + vctk-p232 | before | 3 | We gave patient one nitrostat, 400 micrograms, under the tone. | no route | drug_not_in_lexicon |
| 6 | vctk-p248 + libritts_r-11 | after | 3 | Heating spray, 400 micrograms under the tongue. | 0 entries | none |
| 7 | vctk-p230 + libritts_r-233 | before | 3 | We gave patient one nitrostat 400 micrograms under the tone. | no route | drug_not_in_lexicon |
| 7 | vctk-p230 + libritts_r-233 | after | 3 | Yeet and spray, 400 micrograms under the tongue. | 0 entries | none |
| 9 | libritts_r-0 + vctk-p233 | before | 3 | We gave patient one extra start, 400 micrograms under the tongue. | 0 entries | none |
| 9 | libritts_r-0 + vctk-p233 | after | 3 | DTN spray, 400 micrograms under the tongue. | 0 entries | none |
| 10 | vctk-p248 + arctic-aup | before | 2 | We gave patient 1 aspirin early, 300 milligrams. | no route | none |
| 10 | vctk-p248 + arctic-aup | before | 3 | We gave patient one night to stat 400 micrograms under the tongue. | drug stat | drug_not_in_lexicon |
| 10 | vctk-p248 + arctic-aup | both | 5 | I gave morphine 5mg into venus. | no route | none |
| 11 | kusal + l2arctic-TNI | before | 3 | We gave patient one metrostead for 100 micrograms under the tongue. | 0 entries | none |
| 11 | kusal + l2arctic-TNI | after | 3 | duty lens spray, 400 made programs, amiodetron. | drug amiodarone; no unit; no route | dose_without_unit, drug_not_in_lexicon, patient_assumed |
| 11 | kusal + l2arctic-TNI | both | 5 | I gave morphine five milligrams in tourniquets. | 2 entries; no route; drug tourniquet; no dose; no unit; no route | none on the false entry (tourniquet) |
| 11 | kusal + l2arctic-TNI | both | 7 | We gave patient two paracetamol, one ground intravenous. | no unit | dose_without_unit |
| 12 | alan + vctk-p227 | before | 3 | We gave the patient one extra step, 400 micrograms under the tonne. | 0 entries | none |
| 12 | alan + vctk-p227 | after | 3 | GTN spray, 400 micrograms under the tonne. | no route | patient_assumed |
| 12 | alan + vctk-p227 | both | 5 | I gave morphine 5 milligrams in Trevenis. | no route | none |
| 12 | alan + vctk-p227 | both | 7 | We gave patient to paracetamol one gram intravenous. | no patient | none |
| 13 | vctk-p226 + vctk-p228 | before | 3 | We gave patient one natural step, 400 micrograms, under the tongue. | 0 entries | none |
| 14 | libritts_r-45 + l2arctic-RRBI | before | 3 | We did patient one night for start, 400 microbrands, and adetron. | 0 entries | none |
| 14 | libritts_r-45 + l2arctic-RRBI | after | 3 | Chitian spray for 100 micrograms under the tongue. | 0 entries | none |
| 14 | libritts_r-45 + l2arctic-RRBI | both | 5 | It is morphing 5 milligrams in tourniquets. | 2 entries; no route; intent unclear; drug tourniquet; no dose; no unit; no route; intent unclear | none on the false entry (tourniquet) |
| 14 | libritts_r-45 + l2arctic-RRBI | after | 7 | We gave patient two paracetamol, one crumb, intravenous. | no unit | dose_without_unit |
| 15 | libritts_r-678 + arctic-ksp | before | 3 | We gave patient one nitrostat for 100 micrograms under the tongue. | 0 entries | none |
| 15 | libritts_r-678 + arctic-ksp | after | 3 | GTN spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 17 | l2arctic-RRBI + ryan | both | 2 | We take patient one aspect already. / 300 milligrams. | 0 entries | none |
| 17 | l2arctic-RRBI + ryan | after | 3 | GTN spray, 400 micrograms under the tone. | no route | patient_assumed |
| 17 | l2arctic-RRBI + ryan | both | 7 | We gave patient two paracetamol, one ground, intravenous. | no unit | dose_without_unit |
| 18 | libritts_r-404 + libritts_r-102 | after | 3 | He and spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 19 | arctic-aup + l2arctic-RRBI | before | 3 | We gave patient one night was tagged 400 micrograms under the tunnel. | drug tagged; no route | drug_not_in_lexicon |
| 19 | arctic-aup + l2arctic-RRBI | after | 3 | GTN spray for 100 micrograms adutatone. | dose 100.0; no route | dose_below_range, patient_assumed |
| 19 | arctic-aup + l2arctic-RRBI | both | 5 | I gave morphine 5 milligrams into the industry. | no route | none |
| 19 | arctic-aup + l2arctic-RRBI | before | 7 | We gave patients two paracetamol, one gram, into minutes. | no route | patient_assumed |
| 19 | arctic-aup + l2arctic-RRBI | after | 7 | We gave patient to paracetamol one gram into rinse. | no patient; no route | none |
| 20 | libritts_r-233 + vctk-p226 | both | 2 | The gay patient won aspirin orally, 300 milligrams. | no patient; intent unclear | none |
| 20 | libritts_r-233 + vctk-p226 | after | 3 | GTN spray, 400 micrograms under the tongue. | no patient | none |
| 21 | libritts_r-318 + ryan | both | 6 | Haitian too is the woman in the car. | number not read | none |
| 22 | libritts_r-177 + vctk-p225 | before | 3 | We gave patient one nitrostat 400 micrograms under the tone. | no route | drug_not_in_lexicon |
| 22 | libritts_r-177 + vctk-p225 | after | 3 | GTN spray, 400 micrograms under the term. | no route | patient_assumed |
| 22 | libritts_r-177 + vctk-p225 | before | 5 | I cave morphine, 5mg intravenous. | intent unclear | none |
| 23 | vctk-p228 + libritts_r-11 | after | 3 | Ketamine spray, 400 micrograms under the tongue. | drug ketamine | patient_assumed, route_not_allowed, unit_not_allowed |
| 23 | vctk-p228 + libritts_r-11 | both | 6 | Patient, too, is the woman in the car. | number not read | none |
| 24 | vctk-p236 + vctk-p251 | both | 2 | We gave patient one asping orally, 300 milligrams. | 0 entries | none |
| 24 | vctk-p236 + vctk-p251 | before | 3 | We gave patient one nitrostat 400 micrograms under the tone. | no route | drug_not_in_lexicon |
| 24 | vctk-p236 + vctk-p251 | after | 3 | GTN spray, 400 micrograms under the town. | no route | patient_assumed |
| 25 | vctk-p236 + arctic-ksp | both | 1 | Haitian one is the driver with chest pain. | number not read | none |
| 25 | vctk-p236 + arctic-ksp | both | 2 | We gave patient one asping orally, 300 milligrams. | 0 entries | none |
| 25 | vctk-p236 + arctic-ksp | after | 3 | GTN spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 26 | libritts_r-555 + libritts_r-678 | before | 3 | We gave patient one nitrostack, 400 micrograms under the tongue. | drug nitrostack | drug_not_in_lexicon |
| 26 | libritts_r-555 + libritts_r-678 | after | 3 | Heian spray, 400 micrograms under the tongue. | 0 entries | none |
| 27 | alan + vctk-p227 | before | 3 | We gave patient one extra stack, 400 micrograms, under the tongue. | 0 entries | none |
| 27 | alan + vctk-p227 | after | 3 | DTN's Bay, 400 micrograms under the tonne. | 0 entries | none |
| 27 | alan + vctk-p227 | both | 5 | I gave morphine 5 mg in Trevenas. | no route | none |
| 28 | libritts_r-102 + libritts_r-177 | after | 3 | Union spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 29 | l2arctic-TNI + arctic-gka | both | 2 | With their patients, one aspect orally, 300 milligrams. | 0 entries | none |
| 29 | l2arctic-TNI + arctic-gka | before | 3 | We gave patient one nitro stack 400 micrograms under the tongue. | 2 entries; drug stack; no dose; no unit; no route | drug_not_in_lexicon |
| 29 | l2arctic-TNI + arctic-gka | after | 3 | GTN spray 400 micrograms under the tongue. | drug spray | drug_not_in_lexicon, patient_assumed |
| 29 | l2arctic-TNI + arctic-gka | both | 7 | We gave patient two pairs at a mall, one gram intravenous. | 0 entries | none |
