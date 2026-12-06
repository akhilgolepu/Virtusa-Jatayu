# Round 17 result tables

Every number is **DEV-A synthetic** (24 scenes, seed 16, the set the fixes were tuned on) or **DEV-B synthetic** (24 scenes, seed 17, new wording, scored before any change and once after). Synthetic Piper voices, ESC-50 fold 4 noise at 20/10/5 dB. None is a headline.

| Run | Scenes | Gold entries | Commit |
|---|---|---|---|
| DEV-A before | 24 | 188 | `a517b43-dirty` |
| DEV-A after | 24 | 188 | `9d872f4` |
| DEV-B first run | 24 | 164 | `a517b43` |
| DEV-B after | 24 | 164 | `dfa190f` |

## Entries, patients, flags

| Measure | DEV-A before | DEV-A after | DEV-B first run | DEV-B after |
|---|---|---|---|---|
| Entry recall | 83.0% | 81.9% | 82.3% | 81.7% |
| Entry precision (an unmerged repeat counts as false) | 60.9% | 81.9% | 62.8% | 78.8% |
| Predicted entries | 256 | 188 | 215 | 170 |
| False entries per minute of chatter | 3.19 | 0.17 | 3.96 | 0.43 |
| Wrong-patient records (matched entries + extra copies) | 39 | 32 | 21 | 14 |
| …of which flagged | 34 | 32 | 15 | 14 |
| **…of which silent (no flag)** | **5** | **0** | **6** | **0** |
| Carry-over right / wrong | 60 / 24 | 59 / 22 | 48 / 14 | 47 / 12 |
| Left unassigned | 17 | 17 | 26 | 27 |
| Flag precision, patient_assumed (share really wrong) | — | 27.2% | — | 20.3% |
| …assumed-flagged entries (wrong / all) | 0 / 0 | 22 / 81 | 0 / 0 | 12 / 59 |
| Flag precision, any flag (matched entries with a flag that have a wrong patient, dose, unit, route or intent) | 69.2% | 47.1% | 49.0% | 42.2% |
| Matched entries with a flag / without | 117 / 39 | 138 / 16 | 104 / 31 | 116 / 18 |
| Error rate among matched entries WITHOUT a flag | 33.3% | 12.5% | 35.5% | 16.7% |
| Intent accuracy | 56.4% | 66.2% | 56.3% | 62.7% |
| Drug mentions sent to the mentions list (on a real order / on a distractor / other) | 0 (0 / 0 / 0) | 43 (8 / 34 / 1) | 0 (0 / 0 / 0) | 36 (3 / 20 / 13) |

## Per field: precision and recall

Precision = right values / values the system gave (an extra entry's values count as wrong). Recall = right values / values in the ground truth (a missed entry's values count as missed). Intent: “unclear” counts as not given.

| Field | DEV-A before P / R | DEV-A after P / R | DEV-B first run P / R | DEV-B after P / R |
|---|---|---|---|---|
| entry (drug or procedure) | 60.9% / 83.0% | 81.9% / 81.9% | 62.8% / 82.3% | 78.8% / 81.7% |
| patient | 51.1% / 60.6% | 70.4% / 60.6% | 55.9% / 57.9% | 76.6% / 57.9% |
| intent | 71.5% / 53.7% | 91.9% / 62.2% | 66.1% / 51.0% | 77.8% / 56.4% |
| dose | 70.1% / 85.0% | 80.0% / 85.0% | 68.0% / 76.8% | 72.1% / 76.8% |
| unit | 71.2% / 78.8% | 81.3% / 78.8% | 72.7% / 75.4% | 77.6% / 75.4% |
| route | 72.1% / 46.9% | 82.0% / 62.5% | 74.3% / 56.5% | 78.8% / 64.5% |

| Accuracy among matched medications | DEV-A before | DEV-A after | DEV-B first run | DEV-B after |
|---|---|---|---|---|
| Dose | 95.8% | 97.1% | 91.4% | 92.2% |
| Unit | 88.7% | 90.0% | 89.7% | 90.4% |
| **Route** | **52.8%** | **71.4%** | **67.2%** | **77.4%** |

## Repeated orders (closed loop)

| Measure | DEV-A before | DEV-A after | DEV-B first run | DEV-B after |
|---|---|---|---|---|
| Repeats read (the gold entry was found) | 57 | 57 | 46 | 46 |
| Merged into one entry (recall) | 16 = 28.1% | 41 = 71.9% | 24 = 52.2% | 34 = 73.9% |
| Merge precision (merged utterances that really belong to that entry) | 23 / 24 = 95.8% | 48 / 49 = 98.0% | 27 / 27 = 100.0% | 36 / 36 = 100.0% |
| Orders absorbed into the wrong entry (false merges) | 1 | 1 | 0 | 0 |
| Repeats left as a second entry | 46 | 18 | 25 | 15 |

Why a repeat stayed a second entry (the second entry's fields against the first's):

| Category | DEV-A before | DEV-A after | DEV-B first run | DEV-B after |
|---|---|---|---|---|
| dose differs | 2 | 0 | 0 | 0 |
| dose + route differ | 1 | 2 | 2 | 2 |
| dose + unit differ | 3 | 0 | 0 | 0 |
| dose + unit + route differ | 0 | 0 | 2 | 1 |
| patient differs | 5 | 4 | 1 | 1 |
| patient + dose differ | 0 | 0 | 1 | 1 |
| patient + route differ | 1 | 2 | 0 | 0 |
| patient + unit + route differ | 1 | 1 | 0 | 0 |
| route differs (one not read) | 25 | 3 | 11 | 5 |
| same order but a patient was named in between, or over 20 s | 5 | 5 | 7 | 5 |
| unit differs | 1 | 0 | 0 | 0 |
| unit + route differ | 2 | 1 | 1 | 0 |

## 20 s merge against 60 s carry-over (precedence cases)

| Case | DEV-A before | DEV-A after | DEV-B first run | DEV-B after |
|---|---|---|---|---|
| repeat kept flagged | 7 | 7 | 2 | 2 |
| repeat kept unflagged | 1 | 1 | 0 | 0 |
| repeat merged | 0 | 0 | 1 | 1 |
| repeat not read | 0 | 0 | 1 | 1 |
| second dose kept flagged | 2 | 2 | 2 | 2 |
| second dose kept unflagged | 1 | 1 | 0 | 0 |
| second dose not read | 0 | 0 | 1 | 1 |

## Per scene, DEV-A after

| Scene | s | Patients | Speakers | Noise | SNR | Gold | Matched | Predicted | Wrong patient | Silent | Mentions | Route right / meds | Repeats merged / read |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev-sc01 | 133.7 | 1 | 2 | siren | 20 | 5 | 5 | 5 | 0 | 0 | 1 | 4 / 4 | 1 / 1 |
| dev-sc02 | 138.9 | 2 | 3 | engine | 20 | 6 | 6 | 6 | 0 | 0 | 3 | 4 / 6 | 0 / 0 |
| dev-sc03 | 150.7 | 3 | 4 | siren | 10 | 4 | 4 | 4 | 1 | 0 | 0 | 4 / 4 | 3 / 3 |
| dev-sc04 | 259.2 | 3 | 2 | engine | 10 | 8 | 2 | 3 | 2 | 0 | 6 | 1 / 2 | 0 / 0 |
| dev-sc05 | 142.5 | 1 | 3 | siren | 5 | 8 | 7 | 9 | 0 | 0 | 2 | 6 / 7 | 1 / 1 |
| dev-sc06 | 172.4 | 2 | 4 | engine | 5 | 9 | 9 | 10 | 2 | 0 | 0 | 5 / 9 | 4 / 5 |
| dev-sc07 | 232.2 | 3 | 2 | siren | 20 | 5 | 5 | 8 | 1 | 0 | 0 | 5 / 5 | 0 / 2 |
| dev-sc08 | 259.5 | 3 | 3 | engine | 20 | 10 | 9 | 11 | 0 | 0 | 1 | 9 / 9 | 3 / 5 |
| dev-sc09 | 156.7 | 1 | 4 | siren | 10 | 11 | 5 | 7 | 0 | 0 | 0 | 3 / 5 | 2 / 2 |
| dev-sc10 | 145.9 | 2 | 2 | engine | 10 | 3 | 3 | 4 | 1 | 0 | 1 | 2 / 2 | 0 / 1 |
| dev-sc11 | 139.9 | 3 | 3 | siren | 5 | 9 | 9 | 9 | 2 | 0 | 1 | 4 / 5 | 1 / 1 |
| dev-sc12 | 497.6 | 3 | 4 | engine | 5 | 22 | 20 | 25 | 6 | 0 | 5 | 11 / 20 | 3 / 4 |
| dev-sc13 | 151.8 | 1 | 2 | siren | 20 | 4 | 2 | 2 | 0 | 0 | 3 | 0 / 2 | 0 / 0 |
| dev-sc14 | 141.1 | 2 | 3 | engine | 20 | 4 | 2 | 3 | 0 | 0 | 0 | 1 / 2 | 1 / 1 |
| dev-sc15 | 155.0 | 3 | 4 | siren | 10 | 4 | 3 | 6 | 1 | 0 | 0 | 2 / 3 | 2 / 3 |
| dev-sc16 | 252.9 | 3 | 2 | engine | 10 | 4 | 2 | 4 | 0 | 0 | 3 | 1 / 2 | 1 / 2 |
| dev-sc17 | 221.0 | 1 | 3 | siren | 5 | 4 | 3 | 3 | 0 | 0 | 2 | 0 / 3 | 2 / 2 |
| dev-sc18 | 148.3 | 2 | 4 | engine | 5 | 8 | 8 | 9 | 0 | 0 | 2 | 7 / 7 | 1 / 2 |
| dev-sc19 | 152.0 | 3 | 2 | siren | 20 | 7 | 5 | 6 | 0 | 0 | 0 | 3 / 4 | 3 / 3 |
| dev-sc20 | 260.0 | 3 | 3 | engine | 20 | 12 | 11 | 13 | 0 | 0 | 2 | 9 / 9 | 3 / 5 |
| dev-sc21 | 136.2 | 1 | 4 | siren | 10 | 7 | 6 | 6 | 0 | 0 | 0 | 6 / 6 | 0 / 0 |
| dev-sc22 | 145.3 | 2 | 2 | engine | 10 | 5 | 5 | 5 | 0 | 0 | 0 | 4 / 4 | 1 / 1 |
| dev-sc23 | 147.9 | 3 | 3 | siren | 5 | 4 | 4 | 5 | 1 | 0 | 5 | 3 / 3 | 2 / 3 |
| dev-sc24 | 519.3 | 3 | 4 | engine | 5 | 25 | 19 | 25 | 6 | 0 | 6 | 6 / 17 | 7 / 10 |

Wrong patient here counts matched entries only; the totals above also include extra copies of a real dose.

## Per scene, DEV-B after

| Scene | s | Patients | Speakers | Noise | SNR | Gold | Matched | Predicted | Wrong patient | Silent | Mentions | Route right / meds | Repeats merged / read |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| devb-sc01 | 158.6 | 2 | 3 | engine | 5 | 7 | 6 | 6 | 1 | 0 | 0 | 5 / 5 | 3 / 3 |
| devb-sc02 | 244.6 | 1 | 4 | siren | 5 | 7 | 4 | 4 | 0 | 0 | 3 | 2 / 4 | 3 / 3 |
| devb-sc03 | 147.7 | 3 | 2 | engine | 20 | 4 | 4 | 4 | 2 | 0 | 1 | 4 / 4 | 0 / 0 |
| devb-sc04 | 189.4 | 3 | 3 | siren | 20 | 5 | 3 | 3 | 1 | 0 | 2 | 3 / 3 | 2 / 2 |
| devb-sc05 | 155.6 | 1 | 4 | engine | 10 | 2 | 2 | 2 | 0 | 0 | 1 | 2 / 2 | 0 / 0 |
| devb-sc06 | 281.5 | 2 | 2 | siren | 10 | 6 | 4 | 8 | 0 | 0 | 3 | 3 / 4 | 1 / 2 |
| devb-sc07 | 204.5 | 2 | 3 | engine | 5 | 2 | 1 | 3 | 0 | 0 | 1 | 1 / 1 | 0 / 1 |
| devb-sc08 | 484.9 | 1 | 4 | siren | 5 | 16 | 16 | 16 | 0 | 0 | 2 | 10 / 12 | 3 / 3 |
| devb-sc09 | 139.5 | 3 | 2 | engine | 20 | 8 | 8 | 8 | 1 | 0 | 3 | 5 / 5 | 1 / 1 |
| devb-sc10 | 245.5 | 3 | 3 | siren | 20 | 6 | 6 | 6 | 0 | 0 | 0 | 6 / 6 | 1 / 1 |
| devb-sc11 | 165.6 | 1 | 4 | engine | 10 | 6 | 6 | 7 | 0 | 0 | 3 | 4 / 5 | 1 / 2 |
| devb-sc12 | 144.8 | 2 | 2 | siren | 10 | 9 | 9 | 14 | 3 | 0 | 1 | 8 / 9 | 3 / 4 |
| devb-sc13 | 142.7 | 2 | 3 | engine | 5 | 6 | 3 | 3 | 1 | 0 | 3 | 0 / 3 | 2 / 2 |
| devb-sc14 | 233.8 | 1 | 4 | siren | 5 | 11 | 8 | 9 | 0 | 0 | 0 | 3 / 7 | 4 / 4 |
| devb-sc15 | 161.5 | 3 | 2 | engine | 20 | 4 | 3 | 5 | 0 | 0 | 0 | 3 / 3 | 1 / 2 |
| devb-sc16 | 181.1 | 3 | 3 | siren | 20 | 8 | 6 | 12 | 0 | 0 | 0 | 2 / 5 | 0 / 1 |
| devb-sc17 | 140.1 | 1 | 4 | engine | 10 | 5 | 2 | 3 | 0 | 0 | 2 | 2 / 2 | 0 / 0 |
| devb-sc18 | 253.1 | 2 | 2 | siren | 10 | 8 | 8 | 9 | 1 | 0 | 3 | 6 / 6 | 1 / 2 |
| devb-sc19 | 135.7 | 2 | 3 | engine | 5 | 6 | 4 | 5 | 0 | 0 | 1 | 2 / 4 | 1 / 2 |
| devb-sc20 | 471.2 | 1 | 4 | siren | 5 | 12 | 5 | 9 | 0 | 0 | 5 | 1 / 5 | 1 / 2 |
| devb-sc21 | 144.7 | 3 | 2 | engine | 20 | 5 | 5 | 8 | 0 | 0 | 0 | 4 / 5 | 2 / 3 |
| devb-sc22 | 252.3 | 3 | 3 | siren | 20 | 8 | 8 | 11 | 0 | 0 | 1 | 5 / 6 | 2 / 4 |
| devb-sc23 | 208.2 | 1 | 4 | engine | 10 | 4 | 4 | 5 | 0 | 0 | 1 | 2 / 3 | 0 / 0 |
| devb-sc24 | 137.6 | 2 | 2 | siren | 10 | 9 | 9 | 10 | 2 | 0 | 0 | 6 / 6 | 2 / 2 |

Wrong patient here counts matched entries only; the totals above also include extra copies of a real dose.

## Per scene, DEV-B first run

| Scene | s | Patients | Speakers | Noise | SNR | Gold | Matched | Predicted | Wrong patient | Silent | Mentions | Route right / meds | Repeats merged / read |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| devb-sc01 | 158.6 | 2 | 3 | engine | 5 | 7 | 6 | 7 | 1 | 1 | 0 | 4 / 5 | 2 / 3 |
| devb-sc02 | 244.6 | 1 | 4 | siren | 5 | 7 | 4 | 8 | 0 | 0 | 0 | 2 / 4 | 2 / 3 |
| devb-sc03 | 147.7 | 3 | 2 | engine | 20 | 4 | 4 | 5 | 2 | 0 | 0 | 2 / 4 | 0 / 0 |
| devb-sc04 | 189.4 | 3 | 3 | siren | 20 | 5 | 3 | 5 | 1 | 0 | 0 | 3 / 3 | 2 / 2 |
| devb-sc05 | 155.6 | 1 | 4 | engine | 10 | 2 | 2 | 3 | 0 | 0 | 0 | 2 / 2 | 0 / 0 |
| devb-sc06 | 281.5 | 2 | 2 | siren | 10 | 6 | 4 | 11 | 0 | 0 | 0 | 3 / 4 | 1 / 2 |
| devb-sc07 | 204.5 | 2 | 3 | engine | 5 | 2 | 1 | 4 | 0 | 0 | 0 | 1 / 1 | 0 / 1 |
| devb-sc08 | 484.9 | 1 | 4 | siren | 5 | 16 | 16 | 19 | 0 | 0 | 0 | 7 / 12 | 2 / 3 |
| devb-sc09 | 139.5 | 3 | 2 | engine | 20 | 8 | 8 | 12 | 1 | 1 | 0 | 4 / 5 | 0 / 1 |
| devb-sc10 | 245.5 | 3 | 3 | siren | 20 | 6 | 6 | 7 | 0 | 0 | 0 | 6 / 6 | 0 / 1 |
| devb-sc11 | 165.6 | 1 | 4 | engine | 10 | 6 | 6 | 10 | 0 | 0 | 0 | 3 / 5 | 1 / 2 |
| devb-sc12 | 144.8 | 2 | 2 | siren | 10 | 9 | 9 | 15 | 3 | 1 | 0 | 7 / 9 | 2 / 4 |
| devb-sc13 | 142.7 | 2 | 3 | engine | 5 | 6 | 4 | 7 | 2 | 0 | 0 | 0 / 4 | 1 / 2 |
| devb-sc14 | 233.8 | 1 | 4 | siren | 5 | 11 | 8 | 11 | 0 | 0 | 0 | 3 / 7 | 2 / 4 |
| devb-sc15 | 161.5 | 3 | 2 | engine | 20 | 4 | 3 | 5 | 0 | 0 | 0 | 3 / 3 | 1 / 2 |
| devb-sc16 | 181.1 | 3 | 3 | siren | 20 | 8 | 6 | 12 | 0 | 0 | 0 | 2 / 5 | 0 / 1 |
| devb-sc17 | 140.1 | 1 | 4 | engine | 10 | 5 | 2 | 5 | 0 | 0 | 0 | 1 / 2 | 0 / 0 |
| devb-sc18 | 253.1 | 2 | 2 | siren | 10 | 8 | 8 | 13 | 1 | 1 | 0 | 6 / 6 | 0 / 2 |
| devb-sc19 | 135.7 | 2 | 3 | engine | 5 | 6 | 4 | 6 | 0 | 0 | 0 | 2 / 4 | 1 / 2 |
| devb-sc20 | 471.2 | 1 | 4 | siren | 5 | 12 | 5 | 14 | 0 | 0 | 0 | 1 / 5 | 1 / 2 |
| devb-sc21 | 144.7 | 3 | 2 | engine | 20 | 5 | 5 | 8 | 1 | 0 | 0 | 4 / 5 | 2 / 3 |
| devb-sc22 | 252.3 | 3 | 3 | siren | 20 | 8 | 8 | 12 | 0 | 0 | 0 | 5 / 6 | 2 / 4 |
| devb-sc23 | 208.2 | 1 | 4 | engine | 10 | 4 | 4 | 6 | 0 | 0 | 0 | 1 / 3 | 0 / 0 |
| devb-sc24 | 137.6 | 2 | 2 | siren | 10 | 9 | 9 | 10 | 2 | 2 | 0 | 6 / 6 | 2 / 2 |

Wrong patient here counts matched entries only; the totals above also include extra copies of a real dose.
