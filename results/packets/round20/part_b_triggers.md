# Part B: warnings by trigger

Metrics only, no code change. Build `1a70947`, all four sets, all of them dev sets now. 434 predicted entries, 324 with a warning. An entry can have several triggers, so the rows add up to more. Code: `python -m eval.r20 triggers --step 0-round19`; the numbers per set are in `part_b_triggers.csv`.

"Wrong or false" and "dangerous" are the definitions of the first-run report. "Only warning on a dangerous error" is what would become a silent error if this one trigger were dropped.

## All four sets together

For comparison: of all 434 entries, 131 (30%) are wrong or false. **A trigger at or below 30% points at bad entries no better than picking entries at random.**

| Trigger | Entries it warns on | Wrong or false among them | Right | Right, value missing | Dangerous errors among them | Only warning on | Only warning on a dangerous error |
|---|---|---|---|---|---|---|---|
| `patient_assumed` | 130 | 67 (52%) | 46 | 17 | 49 | 55 | **26** |
| `patient_unassigned` | 110 | 42 (38%) | 51 | 17 | 9 | 30 | **0** |
| `low_asr_confidence` | 64 | 16 (25%) | 26 | 22 | 8 | 14 | **0** |
| `possible_duplicate` | 47 | 40 (85%) | 6 | 1 | 11 | 1 | **0** |
| `route_uncertain` | 45 | 11 (24%) | 34 | 0 | 8 | 8 | **0** |
| `dose_without_unit` | 43 | 23 (53%) | 0 | 20 | 8 | 9 | **2** |
| `sound_alike_drug` | 34 | 10 (29%) | 13 | 11 | 3 | 5 | **0** |
| `dose_out_of_range` | 32 | 9 (28%) | 21 | 2 | 3 | 3 | **0** |
| `drug_not_in_lexicon` | 28 | 27 (96%) | 1 | 0 | 10 | 6 | **3** |
| `dose_below_range` | 24 | 9 (38%) | 10 | 5 | 7 | 7 | **1** |
| `patient_unclear` | 23 | 10 (43%) | 9 | 4 | 2 | 0 | **0** |
| `duplicate_dose` | 14 | 14 (100%) | 0 | 0 | 0 | 0 | **0** |
| `repeat_too_soon` | 8 | 7 (88%) | 0 | 1 | 0 | 0 | **0** |
| `ambiguous_dose` | 6 | 4 (67%) | 0 | 2 | 0 | 0 | **0** |
| `route_not_allowed` | 4 | 4 (100%) | 0 | 0 | 1 | 0 | **0** |
| `low_confidence` | 4 | 2 (50%) | 1 | 1 | 0 | 0 | **0** |
| `possible_misheard_number` | 2 | 2 (100%) | 0 | 0 | 2 | 1 | **1** |
| `time_unclear` | 2 | 0 (0%) | 2 | 0 | 0 | 1 | **0** |
| `possible_not_given` | 2 | 0 (0%) | 2 | 0 | 0 | 0 | **0** |
| `unit_not_allowed` | 1 | 1 (100%) | 0 | 0 | 1 | 0 | **0** |

`dose_without_unit` is a trigger of the review policy; the others are flags of the extractor, the session or the checks.

## By set

Each cell: entries warned on / wrong or false among them / only warning on / **only warning on a dangerous error**.

| Trigger | dev-A | dev-B | blind v1 | blind v2 | All sets |
|---|---|---|---|---|---|
| `patient_assumed` | 83 / 42 / 39 / **18** | 41 / 22 / 15 / **8** | 6 / 3 / 1 / **0** | - | 130 / 67 / 55 / **26** |
| `patient_unassigned` | 26 / 9 / 6 / **0** | 45 / 20 / 6 / **0** | 12 / 1 / 7 / **0** | 27 / 12 / 11 / **0** | 110 / 42 / 30 / **0** |
| `low_asr_confidence` | 31 / 7 / 7 / **0** | 29 / 8 / 7 / **0** | 3 / 1 / 0 / **0** | 1 / 0 / 0 / **0** | 64 / 16 / 14 / **0** |
| `possible_duplicate` | 20 / 16 / 0 / **0** | 17 / 15 / 0 / **0** | 3 / 2 / 1 / **0** | 7 / 7 / 0 / **0** | 47 / 40 / 1 / **0** |
| `route_uncertain` | 30 / 7 / 7 / **0** | 13 / 3 / 1 / **0** | 2 / 1 / 0 / **0** | - | 45 / 11 / 8 / **0** |
| `dose_without_unit` | 14 / 6 / 3 / **1** | 12 / 6 / 2 / **1** | 9 / 6 / 3 / **0** | 8 / 5 / 1 / **0** | 43 / 23 / 9 / **2** |
| `sound_alike_drug` | 11 / 2 / 2 / **0** | 15 / 3 / 3 / **0** | 2 / 1 / 0 / **0** | 6 / 4 / 0 / **0** | 34 / 10 / 5 / **0** |
| `dose_out_of_range` | 17 / 5 / 1 / **0** | 14 / 3 / 2 / **0** | - | 1 / 1 / 0 / **0** | 32 / 9 / 3 / **0** |
| `drug_not_in_lexicon` | 12 / 12 / 3 / **2** | 11 / 11 / 1 / **1** | 3 / 2 / 1 / **0** | 2 / 2 / 1 / **0** | 28 / 27 / 6 / **3** |
| `dose_below_range` | 2 / 2 / 0 / **0** | 21 / 7 / 7 / **1** | - | 1 / 0 / 0 / **0** | 24 / 9 / 7 / **1** |
| `patient_unclear` | 6 / 1 / 0 / **0** | 17 / 9 / 0 / **0** | - | - | 23 / 10 / 0 / **0** |
| `duplicate_dose` | 6 / 6 / 0 / **0** | 8 / 8 / 0 / **0** | - | - | 14 / 14 / 0 / **0** |
| `repeat_too_soon` | 2 / 2 / 0 / **0** | 3 / 3 / 0 / **0** | - | 3 / 2 / 0 / **0** | 8 / 7 / 0 / **0** |
| `ambiguous_dose` | 2 / 0 / 0 / **0** | - | 2 / 2 / 0 / **0** | 2 / 2 / 0 / **0** | 6 / 4 / 0 / **0** |
| `route_not_allowed` | 1 / 1 / 0 / **0** | 2 / 2 / 0 / **0** | 1 / 1 / 0 / **0** | - | 4 / 4 / 0 / **0** |
| `low_confidence` | - | 2 / 1 / 0 / **0** | 2 / 1 / 0 / **0** | - | 4 / 2 / 0 / **0** |
| `possible_misheard_number` | - | 2 / 2 / 1 / **1** | - | - | 2 / 2 / 1 / **1** |
| `time_unclear` | - | - | 2 / 0 / 1 / **0** | - | 2 / 0 / 1 / **0** |
| `possible_not_given` | - | - | 2 / 0 / 0 / **0** | - | 2 / 0 / 0 / **0** |
| `unit_not_allowed` | 1 / 1 / 0 / **0** | - | - | - | 1 / 1 / 0 / **0** |

What this says:

- **`patient_assumed` carries the safety.** It is the only warning on 26 dangerous errors. The others that are the only warning on at least one: `drug_not_in_lexicon` (3), `dose_without_unit` (2), `dose_below_range` (1), `possible_misheard_number` (1). None of these can be dropped.
- **Seven triggers warn on 20 or more entries and are never the only warning on a dangerous error**: `patient_unassigned`, `low_asr_confidence`, `possible_duplicate`, `route_uncertain`, `sound_alike_drug`, `dose_out_of_range`, `patient_unclear`. They are the candidates of Part C1.
- Of these, `low_asr_confidence` (25%) and `route_uncertain` (24%) are below the 30% of all entries. `possible_duplicate` is the opposite: 40 of its 47 entries are false.
- "Never the only warning" does not mean that they can all go together: two of them can be the only two warnings on one entry. Part C1 therefore tries combinations.

## Why flag precision on blind v1 fell from 13.3% to 9.1% in round 19

That number uses the dangerous-only definition: dangerous errors with a warning, divided by all judged entries with a warning. **The errors halved (4 to 2) and the warnings fell by about a quarter (30 to 22).** 4/30 is 13.3%, 2/22 is 9.1%.

| Step | Dangerous errors | Judged entries with a warning | Flag precision (dangerous only) | Flag precision (header) |
|---|---|---|---|---|
| Round 18 policy | 4 | 30 | 13.3% | 29.7% (11/37) |
| A: info label instead of some warnings | 4 | 22 | 18.2% | 35.7% (10/28) |
| A2: a number with no unit is a warning | 4 | 24 | 16.7% | 35.5% (11/31) |
| B1: procedure words | 4 | 22 | 18.2% | 35.7% (10/28) |
| B2: hyphenated procedure | 4 | 23 | 17.4% | 34.5% (10/29) |
| B3a: tag number is not a dose | 4 | 24 | 16.7% | 35.5% (11/31) |
| B3: procedure words in the recogniser prompt | 2 | 21 | 9.5% | 26.9% (7/26) |
| C2: "to" before a dose | 2 | 22 | 9.1% | 28.6% (8/28) |
| D: merge (end of round 19) | 2 | 22 | 9.1% | 25.9% (7/27) |

- The warning policy (step A) alone raised it: the same 4 errors, 22 warned entries instead of 30, 18.2%.
- The drop is in step B3. With the new recogniser prompt, two dangerous errors in B9 are gone: normal saline read with dose 1 instead of 1000, and paracetamol read as furosemide. The two that are left are normal saline for the wrong patient in B4 and "bentanal" for fentanyl in B8. Both have a warning.
- So precision fell because there was less to find, not because the warnings got worse at finding it. With 2 errors in the set, one error more or less moves this number by 4 to 5 points. It is too small to steer by.
- With the header's definition (wrong or false), the same two builds are 29.7% (11/37) and 25.9% (7/27). The cause is the same: 11 bad entries became 7.

## The three false entries with no warning

| Set, scene | Heard | Entry | What happened |
|---|---|---|---|
| dev-B, devb-sc17 | "The label says amiodarone is 150 milligrams per vial." | amiodarone 150 mg, patient 1 (carried over), intent unclear | **Lost its warning in round 19, step A.** Before: `field_missing`, `intent_unclear`, `patient_assumed`. All three became info labels, because one patient was named in the session |
| dev-B, devb-sc23 | the same sentence in another scene | the same entry | The same |
| dev-A, dev-sc09 | "Ondansetron, 4mg, Ibene, tourniquet." (said: "Ondansetron 4 milligrams IV, drawing up.") | tourniquet, patient 1 (carried over) | **It never had a warning to lose.** The entry did not exist before step B3: the recogniser used to write "toenail" there. "Tourniquet" is one of the words that step B3 put into the prompt, and the recogniser now writes it where nobody said it |

A correction to how round 19 can be read: two entries lost their warning, and the third is a new false entry that the new prompt caused. All three have an unclear intent and a carried-over patient, so none of them can be confirmed until a reviewer has set both.
