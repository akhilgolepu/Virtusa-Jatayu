# Round 24: merges on every set, step by step

`python -m eval.r24_merges r23-final r24-name r24-cue r24-form`. Counted by each set's own scorer, unchanged. All sets are dev sets with synthetic voices.

- `r23-final`: before this round. `r24-name`: a misheard patient name between. `r24-cue`: a repeat cue between. `r24-form`: the dose-form fix (current build).
- **Merge recall:** of the real orders that were said more than once and were found, how many are one entry.

| Set | Step | Merge recall | False merges | Merges made | Entries flagged possible_duplicate | Silent dangerous errors | Entries found | Fully correct |
|---|---|---|---|---|---|---|---|---|
| dev-A | r23-final | 43 of 57 | **1** | 50 | 19 | **0** | 160 of 188 | 103 |
| dev-A | r24-name | 42 of 57 | **1** | 49 | 20 | **0** | 160 of 188 | 103 |
| dev-A | r24-cue | 42 of 57 | **1** | 49 | 20 | **0** | 160 of 188 | 103 |
| dev-A | r24-form | 42 of 57 | **1** | 49 | 20 | **0** | 160 of 188 | 103 |
| dev-B | r23-final | 34 of 46 | **1** | 35 | 16 | **0** | 132 of 164 | 92 |
| dev-B | r24-name | 34 of 46 | **0** | 34 | 17 | **0** | 133 of 164 | 92 |
| dev-B | r24-cue | 34 of 46 | **0** | 34 | 17 | **0** | 133 of 164 | 92 |
| dev-B | r24-form | 34 of 46 | **0** | 34 | 17 | **0** | 133 of 164 | 92 |
| blind v1 | r23-final | 15 of 17 | **0** | 5 | 3 | **0** | 30 of 32 | 26 |
| blind v1 | r24-name | 15 of 17 | **0** | 5 | 3 | **0** | 30 of 32 | 26 |
| blind v1 | r24-cue | 15 of 17 | **0** | 5 | 3 | **0** | 30 of 32 | 26 |
| blind v1 | r24-form | 15 of 17 | **0** | 5 | 3 | **0** | 30 of 32 | 26 |
| blind v2 | r23-final | 12 of 17 | **0** | 2 | 5 | **0** | 25 of 29 | 14 |
| blind v2 | r24-name | 12 of 17 | **0** | 2 | 5 | **0** | 25 of 29 | 14 |
| blind v2 | r24-cue | 12 of 17 | **0** | 2 | 5 | **0** | 25 of 29 | 14 |
| blind v2 | r24-form | 12 of 17 | **0** | 2 | 5 | **0** | 25 of 29 | 14 |
| new person | r23-final | 2 of 3 | **0** | 2 | 1 | **0** | 26 of 29 | 16 |
| new person | r24-name | 2 of 3 | **0** | 2 | 1 | **0** | 26 of 29 | 16 |
| new person | r24-cue | 2 of 3 | **0** | 2 | 1 | **0** | 26 of 29 | 16 |
| new person | r24-form | 2 of 3 | **0** | 2 | 1 | **0** | 26 of 29 | 16 |
| out of range | r23-final | 0 of 0 | **0** | 0 | 1 | **0** | 12 of 12 | 8 |
| out of range | r24-name | 0 of 0 | **0** | 0 | 1 | **0** | 12 of 12 | 8 |
| out of range | r24-cue | 0 of 0 | **0** | 0 | 1 | **0** | 12 of 12 | 8 |
| out of range | r24-form | 0 of 0 | **0** | 0 | 1 | **0** | 12 of 12 | 8 |
| return (R) | r23-final | 1 of 1 | **0** | 1 | 0 | **1** | 3 of 3 | 2 |
| return (R) | r24-name | 1 of 1 | **0** | 1 | 0 | **1** | 3 of 3 | 2 |
| return (R) | r24-cue | 1 of 1 | **0** | 1 | 0 | **1** | 3 of 3 | 2 |
| return (R) | r24-form | 1 of 1 | **0** | 1 | 0 | **1** | 3 of 3 | 2 |

Merges that differ, r23-final -> r24-name:

- gone: dev-A, dev-sc24, aspirin, P1: "Patient 1, aspirin 300 milligrams already given." + "Aspirin, 300 milligrams early dealing."
- gone: dev-B, devb-sc03, ketamine, P3: "Patient 3, ketamine 50mg. I am given." + "Ketamine 50mg I am administered."

Merges that differ, r24-name -> r24-cue: none


Merges that differ, r24-cue -> r24-form: none
