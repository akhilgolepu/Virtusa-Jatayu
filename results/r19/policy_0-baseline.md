| Policy | Set | Silent dangerous errors | Dangerous errors | Flagged per 10 | Flag precision | Flag recall | False entries with no warning | Meets the rule |
|---|---|---|---|---|---|---|---|---|
| **P0** | dev-A | 0 | 40 | 9.15 | 26.3% | 100.0% | 0 of 34 | yes |
|  | dev-B | 1 | 28 | 8.94 | 21.3% | 96.4% | 0 of 36 |  |
|  | blind v1 | 0 | 4 | 10.0 | 13.3% | 100.0% | 0 of 9 |  |
| **P1** | dev-A | 0 | 40 | 8.51 | 28.6% | 100.0% | 0 of 34 | yes |
|  | dev-B | 1 | 28 | 7.94 | 24.6% | 96.4% | 0 of 36 |  |
|  | blind v1 | 0 | 4 | 8.92 | 15.4% | 100.0% | 0 of 9 |  |
| **P2** | dev-A | 0 | 40 | 8.19 | 29.8% | 100.0% | 0 of 34 | yes |
|  | dev-B | 1 | 28 | 7.94 | 24.6% | 96.4% | 0 of 36 |  |
|  | blind v1 | 0 | 4 | 8.65 | 16.0% | 100.0% | 0 of 9 |  |
| **P3** | dev-A | 0 | 40 | 7.71 | 32.0% | 100.0% | 0 of 34 | yes |
|  | dev-B | 1 | 28 | 7.18 | 27.3% | 96.4% | 2 of 36 |  |
|  | blind v1 | 0 | 4 | 7.57 | 18.2% | 100.0% | 1 of 9 |  |
| **P3u** | dev-A | 0 | 40 | 7.71 | 32.0% | 100.0% | 0 of 34 | yes |
|  | dev-B | 1 | 28 | 7.18 | 27.3% | 96.4% | 2 of 36 |  |
|  | blind v1 | 0 | 4 | 8.11 | 17.4% | 100.0% | 0 of 9 |  |
| **P3m** | dev-A | 0 | 40 | 8.03 | 30.5% | 100.0% | 0 of 34 | yes |
|  | dev-B | 1 | 28 | 7.47 | 26.5% | 96.4% | 0 of 36 |  |
|  | blind v1 | 0 | 4 | 8.38 | 16.7% | 100.0% | 0 of 9 |  |
| **P4-30** | dev-A | 8 | 40 | 6.76 | 29.9% | 80.0% | 0 of 34 | no |
|  | dev-B | 4 | 28 | 7.0 | 25.0% | 85.7% | 2 of 36 |  |
|  | blind v1 | 0 | 4 | 7.57 | 18.2% | 100.0% | 1 of 9 |  |
| **P4-15** | dev-A | 6 | 40 | 7.07 | 30.1% | 85.0% | 0 of 34 | no |
|  | dev-B | 3 | 28 | 7.06 | 25.8% | 89.3% | 2 of 36 |  |
|  | blind v1 | 0 | 4 | 7.57 | 18.2% | 100.0% | 1 of 9 |  |
| **P4-8** | dev-A | 4 | 40 | 7.34 | 30.5% | 90.0% | 0 of 34 | no |
|  | dev-B | 3 | 28 | 7.06 | 25.8% | 89.3% | 2 of 36 |  |
|  | blind v1 | 0 | 4 | 7.57 | 18.2% | 100.0% | 1 of 9 |  |
| **P4-4** | dev-A | 1 | 40 | 7.61 | 31.7% | 97.5% | 0 of 34 | no |
|  | dev-B | 1 | 28 | 7.18 | 27.3% | 96.4% | 2 of 36 |  |
|  | blind v1 | 0 | 4 | 7.57 | 18.2% | 100.0% | 1 of 9 |  |
| **P5** | dev-A | 15 | 40 | 5.85 | 27.8% | 62.5% | 1 of 34 | no |
|  | dev-B | 10 | 28 | 6.24 | 21.2% | 64.3% | 4 of 36 |  |
|  | blind v1 | 1 | 4 | 6.76 | 15.8% | 75.0% | 1 of 9 |  |

| Policy | Flagged per 10, three sets pooled | Definition |
|---|---|---|
| P0 | 9.14 | current: every carry-over, unclear intent, time and missing value is a flag |
| P1 | 8.3 | P0, unclear intent is an info label |
| P2 | 8.13 | P1, a missing value is an info label (empty on the card, and confirm is blocked until it is filled) |
| P3 | 7.47 | P2, carry-over warned only if more than one patient may be present |
| P3u | 7.52 | P3, plus a warning when a dose number was read with no unit |
| P3m | 7.82 | P3, but a missing value stays a warning |
| P4-30 | 6.94 | P3, and then only on a switch cue, an unread tag, a high-alert drug, or a tag older than 30 s |
| P4-15 | 7.11 | same, older than 15 s |
| P4-8 | 7.24 | same, older than 8 s |
| P4-4 | 7.42 | same, older than 4 s |
| P5 | 6.1 | narrowest: carry-over is never a warning |

Chosen by the rule (fewest flagged per 10 whose silent dangerous errors are no higher than P0 on all three sets): **P3**
