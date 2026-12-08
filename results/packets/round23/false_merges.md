# Round 23, part B: false merges before and after the same-person merge (`0ce27d3`)

Steps: `C` is the build just before that commit, `D1a` just after it, `D2` is `freeze-r22`, `r23-final` the current build. Counted by each set's own scorer, unchanged (`python -m eval.r23_merges C D1a D2 r23-final`). A pair "could be merged falsely" if two real orders of the same drug or procedure were said within the 20 s merge window.

| Set | False merges, C | False merges, D1a | False merges, D2 | False merges, r23-final | Merges made, C | Merges made, D1a | Merges made, D2 | Merges made, r23-final | Pairs that could be merged falsely |
|---|---|---|---|---|---|---|---|---|---|
| dev-A | **1** | **1** | **1** | **1** | 50 | 50 | 50 | 50 | 9 |
| dev-B | **1** | **1** | **1** | **1** | 35 | 35 | 35 | 35 | 6 |
| blind v1 | **0** | **0** | **0** | **0** | 5 | 5 | 5 | 5 | 0 |
| blind v2 | **0** | **0** | **0** | **0** | 1 | 2 | 2 | 2 | 0 |
| new person | **0** | **0** | **0** | **0** | 1 | 2 | 2 | 2 | 0 |
| out of range | **0** | **0** | **0** | **0** | 0 | 0 | 0 | 0 | 1 |
| return (R) | **0** | **0** | **0** | **0** | 1 | 1 | 1 | 1 | 0 |
| All | **2** | **2** | **2** | **2** | 93 | 95 | 95 | 95 | 16 |

False merges at C: dev-sc19: 1; devb-sc03: 1

False merges at D1a: dev-sc19: 1; devb-sc03: 1

False merges at D2: dev-sc19: 1; devb-sc03: 1

False merges at r23-final: dev-sc19: 1; devb-sc03: 1

Merges that differ, C -> D1a:

| | Scene | Entry | Patient | Kept words (ASR) | Merged words (ASR) |
|---|---|---|---|---|---|
| new | blind v2, C1_unnamed_second_patient | ondansetron | Unassigned | Ondansetron, 4mg, IV. She has vomited twice. | Ondansetron IV, IV given. |
| new | new person, N2_the_driver | tranexamic acid | Unassigned | Tranexamic acid, one gram of E. | Tranexamic acid, 1 gram, IV given. |

Merges that differ, D1a -> D2:

| | Scene | Entry | Patient | Kept words (ASR) | Merged words (ASR) |
|---|---|---|---|---|---|
| gone | return (R), R1_she_is_the_passenger | morphine | P1 | She needs morphine, five milligrams IV. | Morphine, 5 mg, IV giver. |
| new | return (R), R1_she_is_the_passenger | morphine | Unassigned | She needs morphine, five milligrams IV. | Morphine, 5 mg, IV giver. |

Merges that differ, D2 -> r23-final:

none
