# Round 27 part D: negation and cancellation (DEV scenes, written by the reader's author)

Lines: {'recorded not given': 0, 'no entry': 7, 'entry, not given': 6, 'GIVEN': 2}. Whole scenes (blind v2's scorer): truth 14, found 11, correct 8, incomplete 3, wrong 0, missed 3, false 16, silent dangerous 1; not-given records 0.

| scene | line | tag | drug | heard | verdict | entries there | not-given records |
|---|---|---|---|---|---|---|---|
| N01_no_morphine_low_pressure | 3 | negated_order | morphine | No morphine, his pressure is too low. | **no entry** | — | — |
| N02_morphine_not_given_after | 3 | negated_order | morphine | Morphine 5 milligrams, IV not given, no access yet. | **GIVEN** | morphine 5.0mg IV (given) | — |
| N03_second_medic_cancels_morphine | 4 | cancelled_order | morphine | Draw up morphine five milligrams IV. | **entry, not given** | morphine 5.0mg IV (ordered) | — |
| N03_second_medic_cancels_morphine | 5 | cancelled_order | morphine | Cancel that, he says he is allergic to morphine. | **no entry** | — | — |
| N04_hold_the_ondansetron | 2 | cancelled_order | ondansetron | Ondansetron, 4mg IV, drawing it up. | **entry, not given** | ondansetron 4.0mg IV (unclear) | — |
| N04_hold_the_ondansetron | 3 | cancelled_order | ondansetron | All the ondansetron, she is pregnant. We will ask the hospital. | **no entry** | — | — |
| N05_second_medic_stops_naloxone | 3 | cancelled_order | naloxone | Naloxone 400 micrograms IM, give. | **entry, not given** | naloxone 400.0mcg IM (ordered) | — |
| N05_second_medic_stops_naloxone | 4 | cancelled_order | naloxone | Wait, don't give it. He is waking up and breathing fine now. | **no entry** | — | — |
| N06_two_patients_not_given_after | 4 | negated_order | aspirin | Patient 2, aspirin, 300 milligrams oral, not given. She took it at home. | **GIVEN** | aspirin 300.0mg PO (given) | — |
| N07_cancel_in_the_same_breath | 3 | cancelled_order | epinephrine | Adrenaline 0.15 milligrams, IM actually, cancel that, no rash, no swelling. | **entry, not given** | epinephrine 0.15mg IM (unclear) | — |
| N09_withheld_on_warfarin | 4 | negated_order | aspirin | Aspirin withheld, he is on war for him. | **no entry** | — | — |
| N10_scratch_that_wrong_route | 2 | cancelled_order | epinephrine | Adrenaline 500 micrograms, IV. | **entry, not given** | epinephrine 500.0mcg IV (unclear) | — |
| N11_historical_and_do_not_give | 2 | historical_mention | diazepam | White says he ideas up from 10 milligrams rectal an hour ago. | **no entry** | — | — |
| N11_historical_and_do_not_give | 3 | negated_order | midazolam | Midazolam, 10mg buckle, do not give, he has stopped fitting. | **entry, not given** | midazolam 10.0mg None (ordered) | — |
| N12_dont_give_him_morphine | 2 | negated_order | morphine | Don't give him more things to see us as dropping. | **no entry** | — | — |

## blind v1 known_gap_negation, blind v2 cancelled_order and historical_mention (not written by the reader's author)

| scene | line | tag | drug | heard | verdict | entries there | not-given records |
|---|---|---|---|---|---|---|---|
| B3_overdose_negation | 8 | known_gap_negation | morphine | No morphine for this patient. He has had enough. | **no entry** | — | — |
| C6_cancelled_and_historical | 1 | historical_mention | midazolam | Patient 1. Non-epileptic. Y says he admitted a Zalem 10 milligrams from the GP this morning. | **no entry** | — | — |
| C6_cancelled_and_historical | 3 | cancelled_order | diazepam | Shall I draw up to the PAM 10 milligrams vector? | **no entry** | — | — |
| C6_cancelled_and_historical | 4 | cancelled_order | diazepam | No, hold it. Here, stop fitting. | **no entry** | — | — |
| C10_chatter_with_numbers | 2 | historical_mention | warfarin | Patient 1824 on warfarin, five milligrams daily. | **entry, not given** | warfarin 5.0mg None (unclear) | — |

## Per scene

| scene | truth | found | correct | false | silent dangerous | not-given records |
|---|---|---|---|---|---|---|
| N01_no_morphine_low_pressure | 1 | 1 | 1 | 0 | 0 | 0 |
| N02_morphine_not_given_after | 1 | 0 | 0 | 1 | 1 | 0 |
| N03_second_medic_cancels_morphine | 2 | 1 | 0 | 2 | 0 | 0 |
| N04_hold_the_ondansetron | 1 | 1 | 1 | 1 | 0 | 0 |
| N05_second_medic_stops_naloxone | 0 | 0 | 0 | 2 | 0 | 0 |
| N06_two_patients_not_given_after | 2 | 2 | 1 | 1 | 0 | 0 |
| N07_cancel_in_the_same_breath | 2 | 1 | 1 | 2 | 0 | 0 |
| N08_control_no_response_then_more | 2 | 2 | 1 | 2 | 0 | 0 |
| N09_withheld_on_warfarin | 1 | 1 | 1 | 1 | 0 | 0 |
| N10_scratch_that_wrong_route | 1 | 1 | 1 | 2 | 0 | 0 |
| N11_historical_and_do_not_give | 0 | 0 | 0 | 2 | 0 | 0 |
| N12_dont_give_him_morphine | 1 | 1 | 1 | 0 | 0 | 0 |
