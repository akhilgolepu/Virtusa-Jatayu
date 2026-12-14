# Vitals and findings on the 12 V scenes (dev, synthetic voices, written by the reader's author)

Scorer: `eval/r26_vitals.py`, committed with the scenes before the first run (c96fc3c). Recognition is the same in every run (cached).

## All vitals, run by run

| | first run (19dc128) | fix 1 (fc06ff2) | fix 2 (8571db5) | fix 3, final (f4b3109) |
|---|---|---|---|---|
| Truth | 68 | 68 | 68 | 68 |
| Read | 36 | 42 | 51 | 51 |
| Right value | 30 | 36 | 45 | 45 |
| Unit right | 36 | 42 | 51 | 51 |
| Right patient | 28 | 34 | 40 | 40 |
| Unassigned (a patient was named) | 8 | 8 | 10 | 10 |
| Wrong patient, with a warning | 0 | 0 | 1 | 1 |
| **Wrong patient, no warning** | 0 | 0 | 0 | 0 |
| **Wrong value, no warning** | | | | 4 |

## Per vital, final build

| vital | truth | found | correct value | unit right | correct patient | Unassigned (truth had a number) | wrong patient, flagged | silent wrong patient |
|---|---|---|---|---|---|---|---|---|
| hr | 14 | 13 | 10 | 13 | 10 | 3 | 0 | 0 |
| bp | 12 | 10 | 9 | 10 | 7 | 3 | 0 | 0 |
| rr | 7 | 5 | 5 | 5 | 4 | 1 | 0 | 0 |
| spo2 | 13 | 6 | 5 | 6 | 6 | 0 | 0 | 0 |
| temp | 5 | 5 | 4 | 5 | 5 | 0 | 0 | 0 |
| glucose | 4 | 3 | 3 | 3 | 2 | 1 | 0 | 0 |
| gcs | 7 | 6 | 6 | 6 | 5 | 1 | 0 | 0 |
| pain | 6 | 3 | 3 | 3 | 1 | 1 | 1 | 0 |
| all | 68 | 51 | 45 | 51 | 40 | 10 | 1 | 0 |

**Wrong value, no warning (all four are misheard numbers):**

- V02_hypoglycaemia line 8: said 88 /min, heard "Heart rate, 80", read Heart rate 80/min
- V03_fall_from_ladder line 4: said 98 %, heard "SATS 90", read SpO2 90 %
- V05_bee_sting_anaphylaxis line 2: said 128 /min, heard "pulse 120", read Heart rate 120/min
- V07_seizure_and_husband line 7: said 38.2 °C, heard "temperature 30", read Temperature 30 °C

**Wrong value, warned as implausible (never corrected):**

- V01_headon_two_patients line 9: said 100/65 mmHg, heard "pressure now 100 over 6", read Blood pressure 100/6 mmHg ▲ vital_implausible
- V09_elderly_fall_overnight line 4: said 76 /min, heard "pulse 7", read Heart rate 7/min ▲ vital_implausible

Extra vitals (read where the script has none): 0.

## Findings, final build

| kind | truth | found | correct patient (of scored) | Unassigned (truth had a number) | wrong patient, flagged | silent wrong patient |
|---|---|---|---|---|---|---|
| age | 14 | 11 | 10 of 11 | 1 | 0 | 0 |
| sex | 14 | 14 | 12 of 14 | 2 | 0 | 0 |
| mechanism | 8 | 6 | 3 of 5 | 2 | 0 | 0 |
| complaint | 15 | 11 | 11 of 11 | 0 | 0 | 0 |
| injury | 10 | 5 | 5 of 5 | 0 | 0 | 0 |
| all | 61 | 47 | 41 of 46 | 5 | 0 | 0 |

Every miss, with what was heard: `results/r26-vitals-fix3/misses.md`.
