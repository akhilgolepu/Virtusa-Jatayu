# Blind vitals v1, first run: what was missed and why

The one untuned speech run (build `df49f8b`, synthetic voices). **No fix was made.** Written by `eval/r27_misses.py` from the saved outputs; it checks that this list is exactly the scorer's misses and that every transcript below is the saved one. The causes were decided by hand.

- **ASR:** the recogniser lost the word or the number. With the words as they were said, the reader reads it (exceptions: last column).
- **Extraction:** the words were heard right and the reader still does not read them.
- **Patient:** never the first cause. Where the patient would also have been lost, the last column says so.

| Cause | Vitals | Injuries |
|---|---|---|
| ASR | 16 | 1 |
| Extraction | 1 | 3 |
| ASR + extraction | 0 | 1 |
| Patient | 0 | 0 |
| **Total** | **17** | **5** |

## The 17 missed vitals

| # | Scene, line | Truth | Said | Raw ASR text | Cause | Why | Also |
|---|---|---|---|---|---|---|---|
| 1 | V1 line 2 | hr 108 | Pulse one hundred and eight, irregular. | Plus 108, the regular. | **ASR** | "pulse" heard as "Plus" | — |
| 2 | V1 line 3 | bp 158/96 | BP one fifty-eight over ninety-six. | BP150, Y8 over 96. | **ASR** | 158 split into "150, Y8" | — |
| 3 | V2 line 2 | bp 122/78 | Patient one, heart rate eighty-four, BP one twenty-two over seventy-eight. | Titian 1, heart rate 84, pp. 122, over 70. | **ASR** | "BP" heard as "pp.", 78 as 70 | With only "BP" put right, the comma before "over" still blocks it; with the comma gone too it would read a wrong 122/70. |
| 4 | V2 line 4 | hr 114 | Patient two, pulse one hundred and fourteen, BP one hundred over sixty-two, resps twenty-four. | Patient 2, PoS 114, BT100, although 62, plus 24. | **ASR** | "pulse" heard as "PoS" | — |
| 5 | V2 line 4 | bp 100/62 | Patient two, pulse one hundred and fourteen, BP one hundred over sixty-two, resps twenty-four. | Patient 2, PoS 114, BT100, although 62, plus 24. | **ASR** | "BP" heard as "BT", "over" as "although" | — |
| 6 | V2 line 4 | rr 24 | Patient two, pulse one hundred and fourteen, BP one hundred over sixty-two, resps twenty-four. | Patient 2, PoS 114, BT100, although 62, plus 24. | **ASR** | "resps" heard as "plus" | — |
| 7 | V3 line 2 | glucose 54 mg/dL | Sugar is fifty-four milligrams per decilitre. | Sugar is 54 milligrams per deciliter. | **EXTRACTION** | a number followed by "milligrams" or "mg" is taken for a drug dose, so no glucose said in mg/dL is read ("Sugar is 54." is) | — |
| 8 | V4 line 2 | gcs 11 | GCS eleven, E three, V three, M five. | VCS11 E3B3M5. | **ASR** | "GCS" heard as "VCS" | Patient too: the name on line 1 was heard as "Efficient one", so it would have been Unassigned. |
| 9 | V4 line 4 | rr 18 | Resp rate eighteen, sats ninety-five on fifteen litres. | Rescrate 18 sets 95 and 15 liters. | **ASR** | "resp rate" heard as "Rescrate"; it also made a false drug entry, with a warning | Patient too: the name on line 1 was heard as "Efficient one", so it would have been Unassigned. |
| 10 | V4 line 5 | gcs 9 | GCS now nine. | Just see as normal. | **ASR** | word and number both lost | Patient too: more than 60 s after the last name, so Unassigned. It was in the typed run. |
| 11 | V5 line 3 | temp 35.4 C | Temp thirty-five point four. | Temps are the 5.4. | **ASR** | 35.4 heard as "the 5.4" | The reader also does not take "Temps": "Temps 35.4." is not read. |
| 12 | V6 line 2 | temp 39.8 C | Temp thirty-nine point eight. | 1039.8. | **ASR** | word lost, its end joined to the number | — |
| 13 | V6 line 4 | bp 82/46 | BP eighty-two over forty-six. | Bp80, 2 over 46. | **ASR** | 82 split into "80, 2" | — |
| 14 | V6 line 5 | rr 30 | Resps thirty, sats eighty-eight. | Rescs 30, sats 88. | **ASR** | "resps" heard as "Rescs"; it also made a false drug entry, with a warning | — |
| 15 | V8 line 2 | spo2 91 | Sats eighty-nine, sorry, ninety-one. | Zach's 89, sorry, 91. | **ASR** | "sats" heard as "Zach's" | Extraction too: "Sats 89, sorry, 91." reads 89, the corrected value. Patient too: the name on line 1 was heard as "Haitian one", so it would have been Unassigned. |
| 16 | V8 line 4 | rr 38 | Resps thirty-eight. | Press 38. | **ASR** | "resps" heard as "Press" | Patient too: the name on line 1 was heard as "Haitian one", so it would have been Unassigned. |
| 17 | V8 line 6 | rr 26 | Peak flow one eighty, resps now twenty-six. | Pit flow 180, rest now 26. | **ASR** | "resps" heard as "rest", which the reader leaves out on purpose (too common) | Patient too: more than 60 s after the last name, so Unassigned. It was in the typed run. |

## The 5 missed injuries

| # | Scene, line | Truth | Said | Raw ASR text | Cause | Why | Also |
|---|---|---|---|---|---|---|---|
| 1 | V2 line 1 | graze right elbow | Patient one, cyclist, graze to the right elbow, alert. | Patient one, cyclist, grazed to the right elbow of alert. | **ASR** | "graze" heard as "grazed"; "graze to the right elbow" is read | — |
| 2 | V2 line 3 | pain left hip | Patient two, pedestrian, struck by the bike, pain in the left hip. | Patient 2, pedestrian, struck by the bike, pain in the left hip. | **EXTRACTION** | pain with a body site is not one of the injury forms | — |
| 3 | V4 line 1 | laceration back head | Patient one, fell from a ladder, about three metres, laceration to the back of the head. | Efficient one fell from a ladder about 3 meters, lascivation to the back of the head. | **ASR + EXTRACTION** | "laceration" heard as "lascivation"; with the right word the reader gives the wrong site, "back" for "back of the head" (as in the typed run) | Patient too: the name on line 1 was heard as "Efficient one", so it would have been Unassigned. |
| 4 | V5 line 6 | pain right wrist | Pain four out of ten in the right wrist. | Pain 4 out of 10 in the right wrist. | **EXTRACTION** | pain with a body site is not one of the injury forms; only the pain score was read | — |
| 5 | V7 line 1 | burn left hand and forearm | Two casualties. The cook has burns to the left hand and forearm. The boy has a burn on his right foot. | Two casualties. The cook has burns to the left hand and forearm. The boy has a burn on his right foot. | **EXTRACTION** | only "left hand" was read; the second site, the forearm, was dropped, so the scorer counts it as not found | — |
