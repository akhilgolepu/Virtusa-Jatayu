# Round 20: before and after, per change, on all four sets

All four sets are dev sets (blind v2 since `0ff25e6`). Synthetic voices. "0-round19" is build `1a70947`, the build of the blind v2 first run. The recogniser's output is the same in every column (cached per audio segment), so the columns differ by the change only. C1 is the only change that touches warnings. C2 and C3 are review-screen changes: every entry, value, patient and warning is identical in C1, C2 and C3 (checked entry by entry).

## No-regression limits

| | Limit | Before (round 19) | C1 | C2 | C3 |
|---|---|---|---|---|---|
| Typed blind v1 (offtemplate) core F1 | >= 0.86 | 0.906 | 0.906 | 0.906 | 0.906 |
| Piper dev entity F1 | 0.6362 to 0.6562 | 0.6462 | 0.6462 | 0.6462 | 0.6462 |
| Full suite | passes, 12 xfail or fewer | 702 passed, 12 xfailed | 738 passed, 12 xfailed | 758 passed, 12 xfailed | 760 passed, 12 xfailed |

The first C2 gate run had one failure, `test_synthesize_entry_says_the_drug_slower`; see "Tests" in the README. The column shows the run after that test was repaired.

## The four sets

**dev-A**

| Measure | 0-round19 (`1a70947`) | C1 (`85e63b0`) | C2 (`2872937`) | C3 (`b2471cd`) |
|---|---|---|---|---|
| **Silent dangerous errors** / all dangerous errors | **0** / 39 | **0** / 39 | **0** / 39 | **0** / 39 |
| Flagged (warned) entries per 10 | 7.63 (148/194) | 6.44 (125/194) | 6.44 (125/194) | 6.44 (125/194) |
| Flag precision (header: wrong or false) | 40.5% (60/148) | 47.2% (59/125) | 47.2% (59/125) | 47.2% (59/125) |
| Flag recall (header: wrong or false) | 98.4% (60/61) | 96.7% (59/61) | 96.7% (59/61) | 96.7% (59/61) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 30.7% (39/127) | 37.1% (39/105) | 37.1% (39/105) | 37.1% (39/105) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (39/39) | 100.0% (39/39) | 100.0% (39/39) | 100.0% (39/39) |
| Entry precision (found / predicted) | 83.0% (161/194) | 83.0% (161/194) | 83.0% (161/194) | 83.0% (161/194) |
| Entry recall (found / truth) | 85.6% (161/188) | 85.6% (161/188) | 85.6% (161/188) | 85.6% (161/188) |
| Procedure recall | 67.9% (19/28) | 67.9% (19/28) | 67.9% (19/28) | 67.9% (19/28) |
| Fully correct entries / truth | 54.3% (102/188) | 54.3% (102/188) | 54.3% (102/188) | 54.3% (102/188) |
| False entries (with no warning) | 33 (1) | 33 (2) | 33 (2) | 33 (2) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

**dev-B**

| Measure | 0-round19 (`1a70947`) | C1 (`85e63b0`) | C2 (`2872937`) | C3 (`b2471cd`) |
|---|---|---|---|---|
| **Silent dangerous errors** / all dangerous errors | **0** / 24 | **0** / 24 | **0** / 24 | **0** / 24 |
| Flagged (warned) entries per 10 | 7.14 (120/168) | 5.71 (96/168) | 5.71 (96/168) | 5.71 (96/168) |
| Flag precision (header: wrong or false) | 40.0% (48/120) | 50.0% (48/96) | 50.0% (48/96) | 50.0% (48/96) |
| Flag recall (header: wrong or false) | 96.0% (48/50) | 96.0% (48/50) | 96.0% (48/50) | 96.0% (48/50) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 25.0% (24/96) | 33.3% (24/72) | 33.3% (24/72) | 33.3% (24/72) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (24/24) | 100.0% (24/24) | 100.0% (24/24) | 100.0% (24/24) |
| Entry precision (found / predicted) | 78.6% (132/168) | 78.6% (132/168) | 78.6% (132/168) | 78.6% (132/168) |
| Entry recall (found / truth) | 80.5% (132/164) | 80.5% (132/164) | 80.5% (132/164) | 80.5% (132/164) |
| Procedure recall | 76.9% (20/26) | 76.9% (20/26) | 76.9% (20/26) | 76.9% (20/26) |
| Fully correct entries / truth | 56.1% (92/164) | 56.1% (92/164) | 56.1% (92/164) | 56.1% (92/164) |
| False entries (with no warning) | 36 (2) | 36 (2) | 36 (2) | 36 (2) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

**blind v1**

| Measure | 0-round19 (`1a70947`) | C1 (`85e63b0`) | C2 (`2872937`) | C3 (`b2471cd`) |
|---|---|---|---|---|
| **Silent dangerous errors** / all dangerous errors | **0** / 2 | **0** / 2 | **0** / 2 | **0** / 2 |
| Flagged (warned) entries per 10 | 7.50 (27/36) | 5.28 (19/36) | 5.28 (19/36) | 5.28 (19/36) |
| Flag precision (header: wrong or false) | 25.9% (7/27) | 36.8% (7/19) | 36.8% (7/19) | 36.8% (7/19) |
| Flag recall (header: wrong or false) | 100.0% (7/7) | 100.0% (7/7) | 100.0% (7/7) | 100.0% (7/7) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 9.1% (2/22) | 14.3% (2/14) | 14.3% (2/14) | 14.3% (2/14) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (2/2) | 100.0% (2/2) | 100.0% (2/2) | 100.0% (2/2) |
| Entry precision (found / predicted) | 83.3% (30/36) | 83.3% (30/36) | 83.3% (30/36) | 83.3% (30/36) |
| Entry recall (found / truth) | 93.8% (30/32) | 93.8% (30/32) | 93.8% (30/32) | 93.8% (30/32) |
| Procedure recall | 85.7% (6/7) | 85.7% (6/7) | 85.7% (6/7) | 85.7% (6/7) |
| Fully correct entries / truth | 81.2% (26/32) | 81.2% (26/32) | 81.2% (26/32) | 81.2% (26/32) |
| False entries (with no warning) | 6 (0) | 6 (0) | 6 (0) | 6 (0) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

**blind v2**

| Measure | 0-round19 (`1a70947`) | C1 (`85e63b0`) | C2 (`2872937`) | C3 (`b2471cd`) |
|---|---|---|---|---|
| **Silent dangerous errors** / all dangerous errors | **0** / 4 | **0** / 4 | **0** / 4 | **0** / 4 |
| Flagged (warned) entries per 10 | 8.06 (29/36) | 4.72 (17/36) | 4.72 (17/36) | 4.72 (17/36) |
| Flag precision (header: wrong or false) | 44.8% (13/29) | 70.6% (12/17) | 70.6% (12/17) | 70.6% (12/17) |
| Flag recall (header: wrong or false) | 100.0% (13/13) | 92.3% (12/13) | 92.3% (12/13) | 92.3% (12/13) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 20.0% (4/20) | 44.4% (4/9) | 44.4% (4/9) | 44.4% (4/9) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (4/4) | 100.0% (4/4) | 100.0% (4/4) | 100.0% (4/4) |
| Entry precision (found / predicted) | 66.7% (24/36) | 66.7% (24/36) | 66.7% (24/36) | 66.7% (24/36) |
| Entry recall (found / truth) | 82.8% (24/29) | 82.8% (24/29) | 82.8% (24/29) | 82.8% (24/29) |
| Procedure recall | 63.6% (7/11) | 63.6% (7/11) | 63.6% (7/11) | 63.6% (7/11) |
| Fully correct entries / truth | 48.3% (14/29) | 48.3% (14/29) | 48.3% (14/29) | 48.3% (14/29) |
| False entries (with no warning) | 12 (0) | 12 (1) | 12 (1) | 12 (1) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

## C1: the choice

The rule: a trigger may go if it warns on many entries (20 or more) and is the only warning on no dangerous error in all four sets; of the combinations whose silent dangerous errors are no higher than now on every set, take the fewest warned entries. "Flag precision" is the header's definition. From `python -m eval.r20_policy --step 0-round19`.

Triggers that meet both conditions: `patient_unassigned`, `low_asr_confidence`, `possible_duplicate`, `route_uncertain`, `sound_alike_drug`, `dose_out_of_range`, `patient_unclear`

**One at a time**

| Triggers no longer warnings | Silent dangerous errors (dev-A / dev-B / blind v1 / blind v2) | Warned per 10, by set | Warned per 10, all | Flag precision (header), by set | False entries with no warning | Allowed |
|---|---|---|---|---|---|---|
| none (now) | 0 / 0 / 0 / 0 | 7.63 / 7.14 / 7.5 / 8.06 | 7.47 | 40% / 40% / 26% / 45% | 3 | yes |
| `patient_unassigned` | 0 / 0 / 0 / 0 | 7.32 / 6.79 / 5.56 / 5.0 | 6.77 | 42% / 42% / 35% / 67% | 4 | yes |
| `low_asr_confidence` | 0 / 0 / 0 / 0 | 7.27 / 6.73 / 7.5 / 8.06 | 7.14 | 42% / 42% / 26% / 45% | 4 | yes |
| `possible_duplicate` | 0 / 0 / 0 / 0 | 7.63 / 7.14 / 7.22 / 8.06 | 7.44 | 40% / 40% / 27% / 45% | 3 | yes |
| `route_uncertain` | 0 / 0 / 0 / 0 | 7.27 / 7.08 / 7.5 / 8.06 | 7.28 | 43% / 40% / 26% / 45% | 3 | yes |
| `sound_alike_drug` | 0 / 0 / 0 / 0 | 7.53 / 6.96 / 7.5 / 8.06 | 7.35 | 41% / 41% / 26% / 45% | 3 | yes |
| `dose_out_of_range` | 0 / 0 / 0 / 0 | 7.58 / 7.02 / 7.5 / 8.06 | 7.40 | 41% / 41% / 26% / 45% | 3 | yes |
| `patient_unclear` | 0 / 0 / 0 / 0 | 7.63 / 7.14 / 7.5 / 8.06 | 7.47 | 40% / 40% / 26% / 45% | 3 | yes |

**Together.** First the choice (the triggers in KEPT left alone), then the choice plus each kept trigger, then what the rule alone would choose

| Triggers no longer warnings | Silent dangerous errors (dev-A / dev-B / blind v1 / blind v2) | Warned per 10, by set | Warned per 10, all | Flag precision (header), by set | False entries with no warning | Allowed |
|---|---|---|---|---|---|---|
| `patient_unassigned`, `low_asr_confidence`, `route_uncertain`, `patient_unclear` | 0 / 0 / 0 / 0 | 6.44 / 5.71 / 5.28 / 4.72 | 5.92 | 47% / 50% / 37% / 71% | 5 | yes |
| `patient_unassigned`, `low_asr_confidence`, `route_uncertain`, `patient_unclear`, `possible_duplicate` | 0 / 0 / 0 / 0 | 6.29 / 5.54 / 5.0 / 4.17 | 5.71 | 48% / 48% / 39% / 67% | 11 | yes |
| `patient_unassigned`, `low_asr_confidence`, `route_uncertain`, `patient_unclear`, `sound_alike_drug` | 0 / 0 / 0 / 0 | 6.19 / 5.42 / 5.28 / 4.44 | 5.67 | 49% / 53% / 37% / 75% | 5 | yes |
| `patient_unassigned`, `low_asr_confidence`, `route_uncertain`, `patient_unclear`, `dose_out_of_range` | 0 / 0 / 0 / 0 | 5.88 / 5.18 / 5.28 / 4.72 | 5.46 | 52% / 55% / 37% / 71% | 5 | yes |
| `patient_unassigned`, `low_asr_confidence`, `possible_duplicate`, `route_uncertain`, `dose_out_of_range`, `patient_unclear` | 0 / 0 / 0 / 0 | 5.67 / 5.0 / 5.0 / 4.17 | 5.23 | 52% / 54% / 39% / 67% | 12 | yes |

Kept on purpose:

- `possible_duplicate`: when it warns it is nearly always right, and what it catches is one dose recorded as two. The scorer calls that a false entry, not a dangerous one.
- `sound_alike_drug`: it says that the system guessed the drug. Without it a wrong guess is caught only if its dose happens to be out of range.
- `dose_out_of_range`: it checks what was done against the drug's limits or the earlier doses. No truth entry in these scenes has a wrong dose, a repeated dose or a forbidden route, so here it can only look like noise (eval.seeded_errors is the test made for it).

## C2: reviewer actions per session

Counted from the saved sessions, not from a person (`eval/r20_actions.py` says what one action is). Per session: `reviewer_actions.csv`.

| Set | Sessions | With the one confirm | Patient actions per session, before | after | All actions per session, before | after | In the sessions with the one confirm: patient actions, before | after | all actions, before | after | Entries put on the wrong patient by the one confirm |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dev-A | 24 | 5 | 4.2 | 3.7 | 18.0 | 17.5 | 3.8 | 1.2 | 17.0 | 14.4 | 0 of 22 |
| dev-B | 24 | 6 | 3.5 | 2.8 | 15.0 | 14.3 | 5.2 | 2.3 | 19.5 | 16.7 | 0 of 25 |
| blind v1 | 9 | 3 | 2.2 | 2.0 | 10.7 | 10.4 | 3.0 | 2.3 | 11.3 | 10.7 | 0 of 7 |
| blind v2 | 10 | 2 | 2.3 | 2.0 | 9.5 | 9.2 | 3.5 | 2.0 | 11.5 | 10.0 | 0 of 5 |
| All | 67 | 16 | 3.4 | 2.9 | 14.7 | 14.2 | 4.1 | 1.9 | 16.2 | 14.0 | 0 of 59 |
