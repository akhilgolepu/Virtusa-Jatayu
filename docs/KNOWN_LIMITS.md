# Known limits (feature freeze `freeze-r22`, lifted for vitals, injuries and handover in round 26, and for critical values and negation in round 27)

One line per limit, with the scene that shows it. All scenes are dev scenes with synthetic voices: `dev-sc` (dev-A), `devb-sc` (dev-B), `B` (blind v1), `C` (blind v2), `N` and `K` (new person), `D` (out of range), `R` (return). "Silent" means no warning on the entry. Counts for drugs are from the round 24 build; rounds 25 to 27 did not change them on any set. `V` is the round 26 vitals set (12 dev scenes written by the same person who wrote the reader); `BV` is blind vitals v1 (8 scenes by the evaluator, one untuned run, dev since); `NG` is the round 27 negation set (12 dev scenes, same author as the code).

## Wrong with no warning

| Limit | Scene |
|---|---|
| **A drug for somebody who was only described goes on patient 1, silently, if patient one was named again and no word points to the other person** ("The passenger is bleeding." "Patient one is stable." "Ondansetron four milligrams IV given."). It is the one silent dangerous error on the dev scene sets. The other known one is on the demo lines: see "ASR number errors". A warning on every such carry-over would cost about 0.36 warned entries per 10 on the new-person set, over the 0.3 allowed. | R2 |
| "Patient one, short of breath, her husband has collapsed" in one sentence is read as a description of patient one, so the husband is not seen. | no audio scene; checked on typed text in the freeze build |
| A person noun that is not in the list ("the security guard"), or one that the recogniser garbles, is not seen as somebody new. | no audio scene; checked on typed text in the freeze build |
| A false entry without a warning: "The label says amiodarone is 150 milligrams per vial" makes an entry. | devb-sc17, devb-sc23 |
| A false entry without a warning: saline, tourniquet, and splinting ("Disprin" heard as "The splint"). | dev-sc06, dev-sc09, C4 |
| **A drug name heard as ordinary words makes no entry and no warning**: "Nitrostat" heard as "nitrous that" or "extra stat". The transcript has it, and the reviewer can add it by hand. | the demo line: no entry with 5 and 8 of 30 synthetic voice pairs in two samples, some of them because of the number (`results/r24-lines-2/`, `results/r24-lines/`) |
| **False merge, not fixed: two splints become one entry.** The same sentence said twice for one patient within 20 seconds, with no word that speaks of a second one. Nothing tells it from an order that is repeated back. | dev-sc19 (dev-A) |
| **Two equal doses for two patients within 20 seconds still become one entry if no name at all is heard between them.** Fixed in round 24 for a name that was misheard ("Patient once says ..."): both doses are kept. The recovered dose stands on the wrong patient, with warnings, and the reviewer must move it. | devb-sc03 (dev-B) shows the fixed case |
| Two equal doses with "again", "another", "second", "repeat" or "more" are kept apart since round 24. **This is covered by unit tests only:** no scene set has such a pair, so it was never tried on speech. | no audio scene; `tests/test_merge_repeat_cue.py` |
| "That is the second one" in a new sentence after the repeated order does not count as such a word. | no audio scene; by the rule |

## ASR number errors

A number that is misheard as another usual number looks normal. No check can see it. **Play every number before confirming.**

| Limit | Scene |
|---|---|
| **Silent dangerous error: aspirin 300 mg read as 200 mg, with no warning** ("three hundred milligrams" heard as "200 milligrams"). | the demo lines, round 23: 1 of 30 voice pairs (`results/packets/round23/lines/30_voice_pairs.txt`, pair 24). Not seen again in the 120 recordings of round 24 |
| "Four hundred" heard as "for 100". "Nitrostat for 100 micrograms" makes no entry. With "GTN spray" the entry says 100 and has a warning, or there is no entry. With another drug 100 may be a usual dose. | the Nitrostat line: 6 of 60 recordings; the GTN line of round 24: 4 of 60 (`results/r24-lines/`, `results/r24-lines-2/`) |
| "One gram" heard as "one ground" or "one crumb": the number has no unit, and a warning. | the demo lines |

## Patients

| Limit | Scene |
|---|---|
| Crews switch patients with no cue. The entry then stands on the wrong patient, with a warning: 33 of 201 entries on dev-A, 14 of 173 on dev-B. | most of dev-A, for example; counts in `results/r22/r24-form/metrics.json` |
| An entry with a named patient can end up Unassigned (the tag was misheard or too long ago): 16 entries on dev-A, 26 on dev-B, 5 on blind v1, 6 on blind v2. | C8, C9 |
| A misheard line can look like somebody new: "Let me check the equipment bag" heard as "the good man back" cost one entry its patient. | devb-sc17 |
| "Patient one" heard as "Patient, one" is not read as a tag. | N8 |
| After somebody was described, "he" or "she" said after "patient one" leaves the next entry Unassigned even when patient one was meant. The scene written for it does not show it, because "He" was heard as "Hea". | R3 (control) |
| "His father had a heart attack at fifty" is taken for somebody new. Cost: one assignment. | no audio scene; checked on typed text in the freeze build |

## Drugs

| Limit | Scene |
|---|---|
| Tramadol is not in the drug list. It is recorded as heard with a warning, and **the suggestion on the card is ketorolac, which is wrong**. | C4 |
| A suggestion can be wrong: 4 of the 23 shown on the dev sets (tramadol twice; adrenaline heard as "Abenoline", suggested: adenosine; paracetamol heard as "Dipharazepamol", suggested: diazepam). How often a person would take a wrong one is not measured. | C4, dev-sc19, devb-sc14 |
| A drug that is not in the list makes no entry if another word stands between it and its dose ("Nitrostat tablet, 400 micrograms"). | no audio scene; 78 synthetic clips of two such sentences, none read |
| No suggestion below 70% spelling similarity, so "Aspen" for aspirin must be rejected and added by hand. | dev-sc02, dev-sc03 |
| A drug that is not in the list and is spelt like one in it is recorded as that one, with a warning: sufentanil and alfentanil as fentanyl (2 of 191 real drug names tried). | none; list in `results/packets/round22/threshold_table.md` |
| The single-utterance screen still proposes the nearest drug for any sound match, with a tick, and now a weak-match warning under 82%. "Pulse ox" is proposed as furosemide. | typed blind v1; 18 entries on Piper dev |

## Dose, unit, route

| Limit | Scene |
|---|---|
| The route is lost when the recogniser garbles it ("IV" as "OB", "IO" as "IO1", "neb" as "nav", "mouth once" as "MATH1", "intravenous" as "in Trevenas"). The same recording can be read right in one run and wrong in the next. The field stays empty and Confirm is off until it is filled or marked unknown. | C2, C7, C8, C9; demo dry run 5 of round 25 |
| There is no buccal route, and "chew" is not a word for by mouth. | C8, C4 |
| "Litres" without "per minute" is not read as a flow rate. | C3 |
| A number of puffs is read as the dose ("One puff GTN": dose 1, with a warning). | C4 |
| A unit said only in the sentence without the drug name is not joined to the drug. | C2 |
| Adrenaline 10 mg IV is warned about as a mg/mcg mix-up and not as out of range. | D6 |

## Vitals, injuries and handover (round 26)

Numbers from the 12 `V` scenes, final round 26 build: 51 of 68 vitals read, 45 with the right value, 0 on the wrong patient without a warning. Findings: 47 of 61 read.

| Limit | Scene |
|---|---|
| **A vital with a misheard number has the wrong value and no warning** when the wrong number is still plausible: 88 read as 80 ("Heart rate, 80. 8"), 98 as 90 ("SATS 90"), 128 as 120, 38.2 °C as 30 °C ("temperature 30, 8.2"; 30 is the low end of the range). 4 of 51 vitals read. A number outside the range is warned, never corrected ("pulse 7", "100 over 6"). **Play every number before confirming.** | V02, V03, V05, V07 |
| **A vitals line can still make a drug entry when the word of the vital is misheard**: "Satsnow 94" and "Saxman 2-2" (a sats line) became unknown drugs with a "not in the drug list" warning, and "sugar no 110 after the dextrose" (now) made dextrose with a dose of 110, with warnings. A vital that is read never makes a drug entry. | V10, V04, V07 |
| A vital is not read when its word or number is misheard: "SAS 921", "sit around the mouse at 88" (sats), "falls 100" (pulse), "pay 9 out of 10" (pain), "rest 16" (resp rate; not taken, "rest" is too common), "DCS13" (GCS), "breathing for a minute" (four a minute). 17 of 68 vitals on the V scenes not read. | V02, V04, V07, V09, V12; C5, C2 and B3 of the blind sets |
| "One fifty by eighty-five" is not read as a blood pressure: only "over" and "/" are (here also heard as "150 by 8 to 5"). | V09 |
| A vital with no patient name past 60 seconds after the last one stays Unassigned and must be given a patient: 10 of 51. | V02, V05, V06, V11 |
| Injuries are read in five forms only ("cut to the thigh", "leg looks broken", "burns to both forearms", ...): 5 of 10. "Ankle swollen", "stabbed in the abdomen", "open fracture to the right shin", "abrasions to both knees" are not read. | V03, V08, V11 |
| Complaint and mechanism words come from a short list: "sweating", "wheezing", "coughing", "post-ictal", "bee sting", "found on the floor" are not read. One mechanism can be two lines ("head-on", "collision"). | V04, V05, V06, V07, V09, V10, V01 |
| **Vitals are weak in speech.** On the blind first run (BV) 14 of 31 were found and 11 were right; typed, 30 and 28. 16 of the 17 misses are the recogniser's. The list: `results/packets/round27/blind_vitals_misses.md`. | BV1 to BV6, BV8 |
| **A glucose said with "milligrams per decilitre" or "mg/dL" is never read**: the number is taken for a drug dose. "Sugar is 54" is read. A real low sugar (54 mg/dL) was lost this way. Not fixed. | BV3 |
| **A glucose said with no unit gets a guessed one, with no warning** ("sugar 112" becomes mg/dL). | BV3 |
| **A corrected vital keeps the first number**: "sats 89, sorry, 91" reads 89. | BV8 |
| **The critical-value warning does not find misheard numbers that still look normal.** It caught 1 of the 4 silent wrong vitals of round 26 (38.2 °C read as 30 °C); 88 as 80, 98 as 90 and 128 as 120 stay silent. | V02, V03, V05, V07 |
| A vital somebody else measured earlier is read as a current one, with no word about it: "his sugar was 3.1 on their meter this morning". | BV3 |
| Pain with a body site ("pain in the left hip") is not an injury form; of two sites only the first is kept ("burns to the left hand and forearm": hand); "laceration to the back of the head" gives the site "back". Blind first run: 1 of 6 injuries found. | BV2, BV4, BV5, BV7 |
| Some ages are not read: "male 20s" with no comma, "a boy, about eight bones ...", "male, 70 central chest ...", "about 4 to 5" (45). | V11, V04, V06, V07 |
| The time of the incident is never read. The handover says "Not stated" and gives the time the recording started. | all |
| Every vital and finding stays "unconfirmed" until the reviewer confirms it; the handover marks each such line. Nothing is coded (no SNOMED for injuries). | all |

## Negation and cancellation (round 27)

Written and tested on our own 12 scenes: no blind test. Lines recorded as given: 2 before, 0 after. Recorded as not given: 11 of 15.

| Limit | Scene |
|---|---|
| A cancellation is missed when its word is misheard: "Hold the ondansetron" heard as "All the ondansetron". The order stays, as an entry with unclear intent. | NG4 |
| When the drug name is misheard nothing is recorded as not given ("Don't give him more things to see us" for morphine). | NG12, NG11, C6 |
| A cancellation said on its own counts for the latest order only, at most two utterances and 30 seconds back, and never for a drug that was stated as given. | by the rule |
| A drug taken at home ("on warfarin, five milligrams daily") is still an entry, with unclear intent. | C10 |
| "Skip" is not a cancel word: "Let's give" is sometimes heard as "Let's skip", and a real order was lost. | devb-sc16 |

## Workload and evidence

| Limit | Scene |
|---|---|
| Warnings are still frequent: 6.5 per 10 entries on dev-A, 5.8 on dev-B, 5.5 on blind v1, 4.4 on blind v2. On dev-A and dev-B half of them are on a right or incomplete entry. | all |
| An order and its confirmation stay two entries, with a "possible duplicate" warning, if a word like "again" or "more" ("What is the address again?") or a garbled patient name was said between them. One of the two must be rejected. | dev-sc24 (garbled name); the cue words: no audio scene |
| About 13 reviewer actions per session, counted from saved sessions and not from people. | all |
| The 139 procedure synonyms were written by the team and need a clinician's check. | none |
| Every number on scenes is from synthetic voices. No real dev recordings exist, and no test with a real microphone or in Edge was run. The review screen was checked in headless Chromium only. | none |
| The full test suite needs free GPU memory. On 14 December 2026 one language-model test failed because other programs had nearly filled the GPU (7.7 of 8 GB). That test now uses a stub model. Other tests still load the real speech and language models and can fail the same way. | `test_llm.py`, `test_llm_extractor.py`, `test_hybrid.py`, the speech tests |
| With under 4 GB of GPU memory free, `start_demo.sh` warns and starts only after "yes" is typed. It measures the memory once, before the start; a program opened later can still fill it. | `tests/test_start_demo.py` |
