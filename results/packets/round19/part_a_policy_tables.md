# Round 19 part A: policy sweep

## On the round-18 build (the system as it was)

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

## On the final build of this round (after parts B, C and D)

| Policy | Set | Silent dangerous errors | Dangerous errors | Flagged per 10 | Flag precision | Flag recall | False entries with no warning | Meets the rule |
|---|---|---|---|---|---|---|---|---|
| **P0** | dev-A | 0 | 39 | 9.12 | 25.2% | 100.0% | 0 of 33 | yes |
|  | dev-B | 0 | 24 | 9.11 | 18.9% | 100.0% | 0 of 36 |  |
|  | blind v1 | 0 | 2 | 10.0 | 6.5% | 100.0% | 0 of 6 |  |
| **P1** | dev-A | 0 | 39 | 8.51 | 27.3% | 100.0% | 0 of 33 | yes |
|  | dev-B | 0 | 24 | 7.98 | 22.2% | 100.0% | 0 of 36 |  |
|  | blind v1 | 0 | 2 | 8.33 | 8.0% | 100.0% | 0 of 6 |  |
| **P2** | dev-A | 1 | 39 | 8.04 | 28.4% | 97.4% | 0 of 33 | no |
|  | dev-B | 1 | 24 | 7.8 | 21.9% | 95.8% | 1 of 36 |  |
|  | blind v1 | 0 | 2 | 7.78 | 8.7% | 100.0% | 0 of 6 |  |
| **P3** | dev-A | 1 | 39 | 7.47 | 30.6% | 97.4% | 1 of 33 | no |
|  | dev-B | 1 | 24 | 7.02 | 24.5% | 95.8% | 3 of 36 |  |
|  | blind v1 | 0 | 2 | 6.67 | 10.0% | 100.0% | 1 of 6 |  |
| **P3u** | dev-A | 0 | 39 | 7.63 | 30.7% | 100.0% | 1 of 33 | yes |
|  | dev-B | 0 | 24 | 7.14 | 25.0% | 100.0% | 2 of 36 |  |
|  | blind v1 | 0 | 2 | 7.5 | 9.1% | 100.0% | 0 of 6 |  |
| **P3m** | dev-A | 0 | 39 | 7.99 | 29.1% | 100.0% | 1 of 33 | yes |
|  | dev-B | 0 | 24 | 7.5 | 24.0% | 100.0% | 0 of 36 |  |
|  | blind v1 | 0 | 2 | 7.78 | 8.7% | 100.0% | 0 of 6 |  |
| **P4-30** | dev-A | 10 | 39 | 6.65 | 26.9% | 74.4% | 1 of 33 | no |
|  | dev-B | 4 | 24 | 6.85 | 22.0% | 83.3% | 3 of 36 |  |
|  | blind v1 | 0 | 2 | 6.67 | 10.0% | 100.0% | 1 of 6 |  |
| **P4-15** | dev-A | 7 | 39 | 6.96 | 28.1% | 82.0% | 1 of 33 | no |
|  | dev-B | 3 | 24 | 6.9 | 22.8% | 87.5% | 3 of 36 |  |
|  | blind v1 | 0 | 2 | 6.67 | 10.0% | 100.0% | 1 of 6 |  |
| **P4-8** | dev-A | 5 | 39 | 7.11 | 29.1% | 87.2% | 1 of 33 | no |
|  | dev-B | 3 | 24 | 6.9 | 22.8% | 87.5% | 3 of 36 |  |
|  | blind v1 | 0 | 2 | 6.67 | 10.0% | 100.0% | 1 of 6 |  |
| **P4-4** | dev-A | 2 | 39 | 7.37 | 30.3% | 94.9% | 1 of 33 | no |
|  | dev-B | 1 | 24 | 7.02 | 24.5% | 95.8% | 3 of 36 |  |
|  | blind v1 | 0 | 2 | 6.67 | 10.0% | 100.0% | 1 of 6 |  |
| **P5** | dev-A | 19 | 39 | 5.41 | 23.5% | 51.3% | 2 of 33 | no |
|  | dev-B | 9 | 24 | 6.07 | 18.8% | 62.5% | 5 of 36 |  |
|  | blind v1 | 1 | 2 | 6.11 | 5.6% | 50.0% | 1 of 6 |  |

| Policy | Flagged per 10, three sets pooled | Definition |
|---|---|---|
| P0 | 9.2 | current: every carry-over, unclear intent, time and missing value is a flag |
| P1 | 8.27 | P0, unclear intent is an info label |
| P2 | 7.91 | P1, a missing value is an info label (empty on the card, and confirm is blocked until it is filled) |
| P3 | 7.21 | P2, carry-over warned only if more than one patient may be present |
| P3u | 7.41 | P3, plus a warning when a dose number was read with no unit |
| P3m | 7.76 | P3, but a missing value stays a warning |
| P4-30 | 6.73 | P3, and then only on a switch cue, an unread tag, a high-alert drug, or a tag older than 30 s |
| P4-15 | 6.91 | same, older than 15 s |
| P4-8 | 6.98 | same, older than 8 s |
| P4-4 | 7.16 | same, older than 4 s |
| P5 | 5.75 | narrowest: carry-over is never a warning |

Chosen by the rule (fewest flagged per 10 whose silent dangerous errors are no higher than P0 on all three sets): **P3u**
