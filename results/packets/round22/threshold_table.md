# Round 22, part A: the sound-alike threshold

Every dev set, build `33773c1` (round 21), no system change: `python -m eval.r22_threshold table`. Synthetic audio. The unit in the match columns is the utterance, so a repeat that merged counts too. Similarity is the spelling similarity the system computes, 0 to 100. Below the threshold, the entry's drug is the heard word with `drug_not_in_lexicon`.

**Rule (from the brief):** the most correct matches, with 0 silent wrong drugs and no more wrong guesses than now. 80.5 and 82 tie; I took the higher one, because it is further from the wrong guess at 80.0. The next correct match is at 82.4.

| Threshold | Correct matches kept | Wrong guesses made | Silent wrong drugs | Silent dangerous errors | Warned entries per 10, all sets | Entries found |
|---|---|---|---|---|---|---|
| 0 (round 20) | 43 of 43 | 8 | 0 | 0 | 5.66 (269/475) | 385 of 454 |
| 70 | 40 of 43 | 2 | 0 | 0 | 5.67 (270/476) | 384 of 454 |
| 76 | 38 of 43 | 2 | 0 | 0 | 5.64 (269/477) | 384 of 454 |
| 79 | 37 of 43 | 2 | 0 | 0 | 5.62 (268/477) | 384 of 454 |
| 80.5 | 37 of 43 | 0 | 0 | 0 | 5.62 (268/477) | 385 of 454 |
| **82 (chosen)** | 37 of 43 | 0 | 0 | 0 | 5.62 (268/477) | 385 of 454 |
| 84 | 35 of 43 | 0 | 0 | 0 | 5.61 (268/478) | 385 of 454 |
| 86 | 32 of 43 | 0 | 0 | 0 | 5.59 (268/479) | 384 of 454 |
| 88 (now) | 19 of 43 | 0 | 0 | 0 | 5.64 (273/484) | 377 of 454 |
| 92 | 9 of 43 | 0 | 0 | 0 | 5.68 (277/488) | 371 of 454 |
| 96 | 3 of 43 | 0 | 0 | 0 | 5.69 (278/489) | 368 of 454 |

Per set, correct kept / wrong guesses / silent wrong drugs:

| Threshold | dev-A | dev-B | blind v1 | blind v2 | new person | out of range |
|---|---|---|---|---|---|---|
| 0 | 18 / 1 / 0 | 15 / 3 / 0 | 5 / 1 / 0 | 3 / 3 / 0 | 2 / 0 / 0 | 0 / 0 / 0 |
| 70 | 15 / 0 / 0 | 15 / 0 / 0 | 5 / 0 / 0 | 3 / 2 / 0 | 2 / 0 / 0 | 0 / 0 / 0 |
| 76 | 14 / 0 / 0 | 14 / 0 / 0 | 5 / 0 / 0 | 3 / 2 / 0 | 2 / 0 / 0 | 0 / 0 / 0 |
| 79 | 14 / 0 / 0 | 14 / 0 / 0 | 5 / 0 / 0 | 2 / 2 / 0 | 2 / 0 / 0 | 0 / 0 / 0 |
| 80.5 | 14 / 0 / 0 | 14 / 0 / 0 | 5 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 | 0 / 0 / 0 |
| 82 | 14 / 0 / 0 | 14 / 0 / 0 | 5 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 | 0 / 0 / 0 |
| 84 | 13 / 0 / 0 | 14 / 0 / 0 | 5 / 0 / 0 | 1 / 0 / 0 | 2 / 0 / 0 | 0 / 0 / 0 |
| 86 | 10 / 0 / 0 | 14 / 0 / 0 | 5 / 0 / 0 | 1 / 0 / 0 | 2 / 0 / 0 | 0 / 0 / 0 |
| 88 | 6 / 0 / 0 | 9 / 0 / 0 | 3 / 0 / 0 | 1 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| 92 | 2 / 0 / 0 | 4 / 0 / 0 | 2 / 0 / 0 | 1 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| 96 | 1 / 0 / 0 | 2 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

Every wrong guess (at any threshold up to its similarity):

| Similarity | Set, scene | Heard | Would be recorded as | Spoken | Raw ASR text |
|---|---|---|---|---|---|
| 53.3 | dev-B, devb-sc12 | Furospide | midazolam | Furosemide 40 milligrams intravenous administered. | Furospide 40mg intravenous administered. |
| 57.1 | dev-A, dev-sc05 | at vision | lorazepam | Looking at patient one now. | Looking at vision 1 now. |
| 57.1 | blind v1, B1_rta_two_patients | Control | ketorolac | Control, unit twelve on scene, two casualties, one car and one bike. | Control, unit 12 on-scene, two cassobase, one car and one bike. |
| 57.1 | blind v2, C10_chatter_with_numbers | Control | ketorolac | Control, unit four, at the address, flat two hundred, second floor. | Control unit 4 at the address, flat 200 second floor. |
| 66.7 | dev-B, devb-sc06 | rungs | ringer lactate | Administer midazolam 10 milligrams IM. | Administer, nitazolam, 10 minute rungs, IM. |
| 66.7 | dev-B, devb-sc14 | dies upon | aspirin | Patient one, gave diazepam 10 milligrams IV. | Patient one. Game dies upon 10 milligrams, IV. |
| 80.0 | blind v2, C4_indian_names_and_routes | tramadol | ketorolac | Injection tramadol fifty milligrams IV slow. | Injection, tramadol 50 mg, IV slow. |
| 80.0 | blind v2, C4_indian_names_and_routes | Tramadol | ketorolac | Tramadol fifty, IV, in. | Tramadol 50, IV in. |

Every correct match:

| Similarity | Set, scene | Heard | Would be recorded as | Spoken | Raw ASR text |
|---|---|---|---|---|---|
| 66.7 | dev-A, dev-sc02 | Aspen | aspirin | Aspirin 300 milligrams orally given. | Aspen 300 milligrams or only even. Thanks for watching! |
| 66.7 | dev-A, dev-sc03 | Aspen | aspirin | Aspirin 300 milligrams orally, drawing up. | Aspen 300 milligrams early, drawing up. |
| 66.7 | dev-A, dev-sc03 | Aspen | aspirin | Aspirin 300 milligrams orally given. | Aspen 300 milligrams, orally given. |
| 75.0 | dev-A, dev-sc17 | norexone | naloxone | Give naloxone 0.4 milligrams IM. | Give norexone 0.4 milligrams iron. |
| 75.0 | dev-B, devb-sc06 | mesosolam | midazolam | Drawing up midazolam 10 milligrams IM. | Drawing out mesosolam, 10 milligrams, IM. |
| 78.3 | blind v2, C10_chatter_with_numbers | Bundensetron | ondansetron | Ondansetron four milligrams IV. | Bundensetron, 4mg, IV. |
| 82.4 | dev-A, dev-sc01 | Amiodar | amiodarone | Amiodarone 300 milligrams IV given. | Amiodar and 300mg IV given. |
| 82.4 | blind v2, C2_number_sound_alikes | Ventanile | fentanyl | Fentanyl fifteen micrograms IV to start, she is frail. | Ventanile, 15 micrograms. I'll be to start. She's frail. |
| 84.2 | dev-A, dev-sc05 | subutamol | salbutamol | Patient one, give salbutamol 5 milligrams nebulised. | Patient 1 gives subutamol 5 mg, nebulized. |
| 84.2 | dev-A, dev-sc07 | Subutamol | salbutamol | Salbutamol 5 milligrams nebulised, drawing up. | Subutamol five milligrams, nebulized, drawing up. |
| 85.7 | dev-A, dev-sc17 | anamodarone | amiodarone | Give amiodarone 300 milligrams IV for patient one. | Tit anamodarone, 300 milligrams, I'll be a proficient one. |
| 87.5 | dev-A, dev-sc09 | Adrenal | epinephrine | Adrenaline 1 milligram IV given. | Adrenal in one minute, but I'll be kidding. |
| 87.5 | dev-A, dev-sc12 | Metazolam | midazolam | Midazolam 5 milligrams IM, drawing up. | Metazolam 5mg IM, drawing up. |
| 87.5 | dev-A, dev-sc22 | Metazolam | midazolam | Midazolam 5 milligrams IM given. | Metazolam 5 mg I am given. Thank you. |
| 87.5 | dev-A, dev-sc24 | metazolam | midazolam | Give midazolam 5 milligrams IM. | Give metazolam 5mg I am. |
| 87.5 | dev-B, devb-sc02 | Morphing | morphine | Morphine 10 milligrams intramuscular administered. | Morphing 10 mg intramuscular administered. |
| 87.5 | dev-B, devb-sc08 | morphing | morphine | Patient one, gave morphine 2.5 milligrams IV. | Patient 1 gave morphing 2.5 milligrams IV. |
| 87.5 | dev-B, devb-sc09 | Morphing | morphine | Morphine 2.5 milligrams IV. | Morphing 2.5 milligrams IV. |
| 87.5 | dev-B, devb-sc22 | K-Morphin | morphine | Gave morphine 2.5 milligrams IV. | K-Morphin 2.5 mg a week. you |
| 87.5 | dev-B, devb-sc23 | Metazolam | midazolam | Midazolam 10 milligrams IM. | Metazolam, 10 milligrams, AM. |
| 87.5 | blind v1, B5_seizure_correction | Metazolam | midazolam | Midazolam ten milligrams IM. Sorry, five milligrams, he is small. | Metazolam, 10mg I am sorry, 5mg, he is small. |
| 87.5 | blind v1, B5_seizure_correction | Metazolam | midazolam | Midazolam five IM, given. | Metazolam, 5I, and Kiven. |
| 87.5 | new person, N3_the_other_one | Morphing | morphine | Morphine five milligrams IV given. | Morphing five milligrams I've been given. |
| 87.5 | new person, K1_wife_says | Morphing | morphine | Morphine five milligrams IV given. | Morphing 5 milligrams of E.G. given. |
| 88.9 | dev-A, dev-sc14 | difentanil | fentanyl | Patient two, give fentanyl 100 micrograms intranasal. | Patient 2, difentanil 100, mycoder and intranasal. |
| 88.9 | dev-B, devb-sc01 | salbutal | salbutamol | Administer salbutamol 2.5 milligrams nebulised for patient two. | Administer salbutal 2.5 milligrams nebulized for patient 2. |
| 88.9 | dev-B, devb-sc13 | hydropotisone | hydrocortisone | Patient two, let's give hydrocortisone 200 milligrams IV. | Patient two, let's keep hydropotisone, 200 millipreins, ideal. |
| 88.9 | dev-B, devb-sc17 | hydropotisone | hydrocortisone | Gave hydrocortisone 200 milligrams IV two minutes ago. | Deep hydropotisone, 200 milligrams, I will need 2 milligrams. |
| 88.9 | blind v1, B1_rta_two_patients | fentanylin | fentanyl | Fifty micrograms of fentanyl, in. | 50 micrograms of fentanylin. |
| 90.0 | dev-A, dev-sc19 | dansetron | ondansetron | Ondansetron 4 milligrams IV, drawing up. | All dansetron, four milligrams are drawing up. |
| 90.0 | dev-B, devb-sc02 | dansetron | ondansetron | Gave ondansetron 8 milligrams intravenous for patient one. | Give on dansetron, 8 million grams, including this, for patient one. |
| 90.9 | dev-A, dev-sc11 | onnansetron | ondansetron | Give ondansetron 4 milligrams IV. | Give onnansetron 4mg IV. |
| 90.9 | dev-A, dev-sc22 | Andansetron | ondansetron | Ondansetron 4 milligrams IV given. | Andansetron, 4mg, IV given. |
| 90.9 | dev-B, devb-sc22 | andansetron | ondansetron | Let's give ondansetron 8 milligrams intravenous. | Let's give andansetron 8 mg intravenous. |
| 92.9 | blind v2, C9_two_patients_named_then_silent | Hydroportisone | hydrocortisone | Hydrocortisone one hundred, in. | Hydroportisone 100N. |
| 93.3 | dev-A, dev-sc13 | etamine | ketamine | Ketamine 25 milligrams IV given. | etamine, 25 milligrams, and a ketone. |
| 93.3 | dev-B, devb-sc02 | morphin | morphine | Administer morphine 10 milligrams intramuscular. | Administer, morphin 10 milligrams into a skull. |
| 93.3 | dev-B, devb-sc19 | atopine | atropine | Administer atropine 0.5 milligrams intravenous. | Administer, atopine, 0.5 milligrams, intravenous. |
| 95.2 | blind v1, B6_cardiac_arrest | Pinephrine | epinephrine | Second epinephrine, one milligram IV. | Pinephrine, one milligram IV. |
| 95.7 | blind v1, B4_three_patients_silent_switch | paracetamols | paracetamol | One gram paracetamol, in. | 1g paracetamols, IN. |
| 100.0 | dev-A, dev-sc20 | Ketamine-25 | ketamine | Ketamine 25 milligrams IV given. | Ketamine-25, may be rums, IV direct. |
| 100.0 | dev-B, devb-sc16 | Fentanyl-15 | fentanyl | Fentanyl 50 micrograms IV. | Fentanyl-15 micrograms, IV. |
| 100.0 | dev-B, devb-sc19 | Paracetamol-1 | paracetamol | Paracetamol 1 gram intravenous administered. | Paracetamol-1 gram intravenous administered. |

## Extra check: other real drugs that the lexicon does not have

The sets hold only one such drug (tramadol), so "0 wrong guesses" is weak evidence there. `python -m eval.r22_other_drugs` types the names of real drugs that are not in the lexicon, spelt correctly. The list was written from general knowledge before the first run.

191 real drug names that are not in the lexicon (5 of the list are in it and were left out)

| Threshold | Recorded as another drug | with no warning |
|---|---|---|
| 0 | 9 of 191 | 0 |
| 70 | 3 of 191 | 0 |
| 76 | 3 of 191 | 0 |
| 79 | 3 of 191 | 0 |
| 80.5 | 2 of 191 | 0 |
| 81 | 2 of 191 | 0 |
| 82 | 2 of 191 | 0 |
| 83 | 2 of 191 | 0 |
| 84 | 2 of 191 | 0 |
| 85 | 2 of 191 | 0 |
| 86 | 2 of 191 | 0 |
| 87 | 2 of 191 | 0 |
| 88 (now) | 2 of 191 | 0 |
| 90 | 0 of 191 | 0 |
| 92 | 0 of 191 | 0 |
| 94 | 0 of 191 | 0 |
| 96 | 0 of 191 | 0 |
| 98 | 0 of 191 | 0 |

| Similarity | Said | Recorded as | High flags |
|---|---|---|---|
| 88.9 | sufentanil | fentanyl | sound_alike_drug |
| 88.9 | alfentanil | fentanyl | sound_alike_drug |
| 80.0 | tramadol | ketorolac | sound_alike_drug |
| 66.7 | enoxaparin | aspirin | sound_alike_drug |
| 64.0 | hydroxyzine | hydrocortisone | sound_alike_drug |
| 47.1 | phenytoin | fentanyl | sound_alike_drug |
| 46.2 | digoxin | dexamethasone | sound_alike_drug |
| 44.4 | amoxicillin | metoclopramide | sound_alike_drug |
| 40.0 | clobazam | calcium chloride | sound_alike_drug |
