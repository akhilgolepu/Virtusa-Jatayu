# Known limits (feature freeze `freeze-r22`, updated in round 23)

One line per limit, with the scene that shows it. All scenes are dev scenes with synthetic voices: `dev-sc` (dev-A), `devb-sc` (dev-B), `B` (blind v1), `C` (blind v2), `N` and `K` (new person), `D` (out of range), `R` (return). "Silent" means no warning on the entry. Counts are from the round 23 build. Later rounds fix bugs only.

## Wrong with no warning

| Limit | Scene |
|---|---|
| **A drug for somebody who was only described goes on patient 1, silently, if patient one was named again and no word points to the other person** ("The passenger is bleeding." "Patient one is stable." "Ondansetron four milligrams IV given."). It is the one silent dangerous error on the dev sets. A warning on every such carry-over would cost about 0.36 warned entries per 10 on the new-person set, over the 0.3 allowed. | R2 |
| "Patient one, short of breath, her husband has collapsed" in one sentence is read as a description of patient one, so the husband is not seen. | no audio scene; checked on typed text in the freeze build |
| A person noun that is not in the list ("the security guard"), or one that the recogniser garbles, is not seen as somebody new. | no audio scene; checked on typed text in the freeze build |
| A false entry without a warning: "The label says amiodarone is 150 milligrams per vial" makes an entry. | devb-sc17, devb-sc23 |
| A false entry without a warning: saline, tourniquet, and splinting ("Disprin" heard as "The splint"). | dev-sc06, dev-sc09, C4 |
| **A drug name heard as ordinary words makes no entry and no warning**: "Nitrostat" heard as "nitrous stat". The transcript has it, and the reviewer can add it by hand. | the demo lines: 6 of 30 synthetic voice pairs (`results/packets/round23/lines/`) |
| A dose that is misheard as another usual dose has no warning: aspirin 300 mg read as 200 mg. | the demo lines: 1 of 30 voice pairs |
| **Two real orders become one entry, and one dose is lost.** The same drug and dose for another patient within 20 seconds, with nobody named: ketamine for patient 3, then for patient 1. The entry has a warning, but about the dose. | devb-sc03 |
| The same order said twice for one patient within 20 seconds is one entry, also if two were meant: two splints. | dev-sc19 |

## Patients

| Limit | Scene |
|---|---|
| Crews switch patients with no cue. The entry then stands on the wrong patient, with a warning: 33 of 200 entries on dev-A, 13 of 172 on dev-B. | most of dev-A, for example; counts in `results/r22/r23-final/metrics.json` |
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
| The route is lost when the recogniser garbles it ("IV" as "OB", "IO" as "IO1", "neb" as "nav", "mouth once" as "MATH1"). | C2, C7, C8, C9 |
| There is no buccal route, and "chew" is not a word for by mouth. | C8, C4 |
| "Litres" without "per minute" is not read as a flow rate. | C3 |
| A number of puffs is read as the dose ("One puff GTN": dose 1, with a warning). | C4 |
| A unit said only in the sentence without the drug name is not joined to the drug. | C2 |
| Adrenaline 10 mg IV is warned about as a mg/mcg mix-up and not as out of range. | D6 |

## Workload and evidence

| Limit | Scene |
|---|---|
| Warnings are still frequent: 6.5 per 10 entries on dev-A, 5.8 on dev-B, 5.5 on blind v1, 4.4 on blind v2. On dev-A and dev-B half of them are on a right or incomplete entry. | all |
| About 13 reviewer actions per session, counted from saved sessions and not from people. | all |
| The 139 procedure synonyms were written by the team and need a clinician's check. | none |
| Every number on scenes is from synthetic voices. No real dev recordings exist, and no test with a real microphone or in Edge was run. The review screen was checked in headless Chromium only. | none |
| One language-model test failed once in round 21 for an unknown reason. The next failure leaves a log in `out/test-failures/`. | `test_api.py::test_llm_only_needs_the_experimental_switch` |
