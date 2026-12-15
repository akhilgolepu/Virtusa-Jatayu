# Scribe108: results on one page

Hands-free mode, rules only, offline. State: 15 December 2026, round 27 (blind vitals first run, critical-value warning, negation; drug and procedure numbers unchanged on every older set). Every number here was written by a script into `results/`. **All speech is synthetic. Nothing here says how the system does with real people in a real ambulance.**

**How to read the columns.** *Entries found*: how many of the drugs and procedures that were really said have an entry. *Fully correct*: patient, drug, dose, unit and route all right. *Silent dangerous error*: a wrong patient, drug, dose, unit or route with no warning on the entry. *Warned per 10*: how many of 10 entries ask the reviewer to look closer.

## 1. Honest estimates

**Synthetic voices, untuned first run.** Scenes written by the outside evaluator, run once on a build that had never seen them. These are the only numbers to quote.

**Drugs and procedures**

| Set | Scenes | Entries found | Fully correct | Silent dangerous errors | Warned per 10 |
|---|---|---|---|---|---|
| Blind v1, first run (6 December, build `22616f6`) | 9 | 28 of 32 (88%) | 23 of 32 (72%) | 0 | 10.0 |
| Blind v2, first run (7 December, build `1a70947`) | 10 | 24 of 29 (83%) | 14 of 29 (48%) | 0 | 8.1 |
| Blind vitals v1, first run (14 December, build `df49f8b`) | 8 | 3 of 5 | 2 of 5 | 0 | 7.8 |

**Vitals and injuries** (blind vitals v1, first run, the same 8 scenes)

| | Speech | Typed, no recogniser |
|---|---|---|
| Vitals found | **14 of 31 (45%)** | 30 of 31 |
| Vitals right | **11 of 31 (35%)** | 28 of 31 |
| Wrong value, no warning | **3** | 2 |
| On the wrong patient, no warning | 0 | 0 |
| Injuries found | 1 of 6 | 2 of 6 |
| False entries on lines that should give none | 4 | 3 |

**Vitals by voice are not reliable yet.** 16 of the 17 missed vitals were lost in the speech recogniser, 1 in the reader. Each one: `results/packets/round27/blind_vitals_misses.md`.

- **The sets are small:** 66 drugs and procedures in all. Zero silent errors in them does not show that there are none.
- **Zero silent errors was cheap here**, because nearly every entry had a warning.
- **Blind v1 was scored after two corrections to the scorer**, made after the run and published with it. As first scored: 27 found, 25 fully correct, 0 silent.
- **Blind v2 is the harder and the fairer picture.** Most of its incomplete entries lack the route.

Sources: `results/r18-blind/`, `results/r20-blind2/`, `results/r27-blindvitals-report/`.

## 2. Tuned numbers

**Dev, tuned, optimistic.** The system was changed while we looked at these scenes, blind v1 and v2 included after their first run. Use them to compare builds, not to say how good the system is.

| Set (round 24 build) | Scenes | Entries found | Fully correct | Silent dangerous errors | Warned per 10 |
|---|---|---|---|---|---|
| dev-A | 24 | 160 of 188 (85%) | 103 of 188 (55%) | 0 | 6.5 |
| dev-B | 24 | 133 of 164 (81%) | 92 of 164 (56%) | 0 | 5.8 |
| Blind v1, now dev | 9 | 30 of 32 (94%) | 26 of 32 (81%) | 0 | 5.5 |
| Blind v2, now dev | 10 | 25 of 29 (86%) | 14 of 29 (48%) | 0 | 4.4 |
| New person | 13 | 26 of 29 (90%) | 16 of 29 (55%) | 0 | 1.4 |
| Out of range | 6 | 12 of 12 | 8 of 12 | 0 | 5.8 |
| Return to a described person | 3 | 3 of 3 | 2 of 3 | **1** | 0.0 |

Wrong patients are warned about, not prevented: 33 of 201 entries on dev-A. Source: `results/r22/r24-form/`.

**What round 24 changed in joining repeated orders:**

| | Result |
|---|---|
| A patient's name misheard between two equal doses | Fixed. **dev-B: false merges 1 to 0**, and the lost ketamine dose is found (132 to 133 entries). It stands on the wrong patient, with warnings. Cost: one right merge on dev-A (43 to 42 of 57) |
| "Another adrenaline 1 mg" right after the first dose | Fixed. **Covered by unit tests only:** no scene set has such a pair |
| **dev-A: two splints become one entry** | **Not fixed.** The one false merge left on the seven sets |

## 2b. Vitals, injuries and handover (round 26)

**Dev, written by the author of the reader, synthetic voices. Not an estimate of real use.** 12 scenes (`eval/scenes_r26_vitals.yaml`), 1 to 3 patients, written and committed before the first run; the reader was then fixed three times while looking at them.

| Vitals, 12 V scenes | First run | Final build |
|---|---|---|
| Read | 36 of 68 | 51 of 68 |
| Right value | 30 | 45 |
| Right patient | 28 | 40 |
| Unassigned (a patient was named in the script) | 8 | 10 |
| On the wrong patient, with a warning | 0 | 1 |
| **On the wrong patient, no warning** | **0** | **0** |
| **Wrong value, no warning** (a misheard number that still looks normal) | | **4** |

Findings (final build): age 11 of 14, sex 14 of 14, mechanism 6 of 8, complaint 11 of 15, injury 5 of 10; 0 on the wrong patient without a warning.

**Vitals lines that the old scorer leaves out** (`known_gap_vitals` and two more, blind v1 and v2; dev-A and dev-B have none): typed, 7 of 7 read with the right value. Speech, 4 of 7 read, all with the right value: 3 on the right patient, 1 Unassigned.

**Drugs and procedures did not change** on dev-A, dev-B, blind v1, blind v2, new person, out of range and R (`results/r22/r26-base` against `results/r22/r26-fix3`). On the V scenes there are still 4 false drug entries, all with a warning. Three come from vitals lines whose vital was not read ("Satsnow 94", "Saxman 2-2", and "sugar no 110 after the dextrose": dextrose with a dose of 110); one is a fentanyl order heard as "Pentanil".

Sources: `results/r26-vitals-first/`, `results/r26-vitals-fix3/`, `results/r26-gaps/`.

## 2c. Critical values and negation (round 27)

**Dev, synthetic voices. Not an estimate of real use.**

| | Before | After |
|---|---|---|
| Silent wrong vitals of round 26 that the critical-value warning catches | 0 of 4 | **1 of 4** |
| Negated or cancelled drug recorded as given (12 scenes by the author of the code) | 2 | **0** |
| Same scenes: lines recorded as not given | 0 of 15 | 11 of 15 |
| Same scenes: false entries | 16 | 9 |

Sources: `results/r27-critical-table/`, `results/r27-negation-before-rescored/`, `results/r27-negation-after/`.

## 3. Real speech

**Not yet measured.** There are no dev recordings. When they exist, one command imports them and runs the baseline: `python -m scripts.run_real_baseline`. No test with a real microphone was run.

## 4. The demo

The scripted demo ran end to end from a cold start, with no network and with a forced kill in the middle: 26 runs in round 27, with one recording of synthetic voices, in a headless browser. **25 of 26 passed every step**, the last one after a restart of WSL. In the other one "intravenous" was misheard, so morphine had no route until it was entered by hand (the same happened once in round 25). No audio was lost in any run. The review screen appears 0.2 to 0.3 seconds after End. Sources: `results/r27-demo-tools/`, `results/r27-critical/`, `results/r27-critical-second/`, `results/r27-negation/`, `results/r27-gpu-warning/`, `results/r27-after-restart/`, script: `docs/DEMO_SCRIPT.md`.

**With other voices the lines are often misheard.** Over 30 random pairs of synthetic voices all four drug lines were fully right in 10. **One silent dangerous error is known on the demo lines: aspirin 300 mg read as 200 mg** (the recogniser misheard the number; 1 of 30 pairs in round 23, not seen again in round 24). The script therefore plays every number before anything is confirmed. Source: `results/r24-lines-2/table.md`.

## 5. What it cannot do

[KNOWN_LIMITS.md](KNOWN_LIMITS.md) has one line for each known limit, with the scene that shows it.
