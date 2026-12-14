# Drugs and procedures before and after round 26

Before: `results/r22/r26-base` (commit ee808fa, round 25 build on the rebuilt env). After: `results/r22/r26-fix3` (commit 8838484 with fix 3 in the working tree, committed unchanged as f4b3109: the final round 26 reader). Same scorer, same cached recognition. Each cell: before / after.

## The four sets of the round

| | dev-A | dev-B | blind v1 | blind v2 |
|---|---|---|---|---|
| Drugs and procedures said (truth) | 188 / 188 | 164 / 164 | 32 / 32 | 29 / 29 |
| Entries found | 160 / 160 | 133 / 133 | 30 / 30 | 25 / 25 |
| Entries made | 201 / 201 | 173 / 173 | 38 / 38 | 36 / 36 |
| Fully correct | 103 / 103 | 92 / 92 | 26 / 26 | 14 / 14 |
| Incomplete | 29 / 29 | 26 / 26 | 3 / 3 | 10 / 10 |
| Wrong | 28 / 28 | 15 / 15 | 1 / 1 | 1 / 1 |
| False entries | 41 / 41 | 40 / 40 | 8 / 8 | 11 / 11 |
| False entries without a warning | 2 / 2 | 2 / 2 | 0 / 0 | 1 / 1 |
| Procedures found | 19 of 28 / 19 of 28 | 20 of 26 / 20 of 26 | 6 of 7 / 6 of 7 | 7 of 11 / 7 of 11 |
| **Silent dangerous errors** | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Silent wrong patient | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Warned per 10 | 6.52 / 6.52 | 5.78 / 5.78 | 5.53 / 5.53 | 4.44 / 4.44 |

## The other three

| | new person | out of range | return (R) |
|---|---|---|---|
| Drugs and procedures said (truth) | 29 / 29 | 12 / 12 | 3 / 3 |
| Entries found | 26 / 26 | 12 / 12 | 3 / 3 |
| Entries made | 28 / 28 | 12 / 12 | 3 / 3 |
| Fully correct | 16 / 16 | 8 / 8 | 2 / 2 |
| Incomplete | 10 / 10 | 4 / 4 | 0 / 0 |
| Wrong | 0 / 0 | 0 / 0 | 1 / 1 |
| False entries | 2 / 2 | 0 / 0 | 0 / 0 |
| False entries without a warning | 0 / 0 | 0 / 0 | 0 / 0 |
| Procedures found | 1 of 3 / 1 of 3 | none said / none said | none said / none said |
| **Silent dangerous errors** | 0 / 0 | 0 / 0 | 1 / 1 |
| Silent wrong patient | 0 / 0 | 0 / 0 | 1 / 1 |
| Warned per 10 | 1.43 / 1.43 | 5.83 / 5.83 | 0.0 / 0.0 |

Every field of every set the same before and after: **yes**. R2 (return to a described person) is the one silent dangerous error, the documented limit.
