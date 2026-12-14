# Round 26 packet: vitals, injuries and per-patient handover

Written 2026-12-14. Branch `f2r-evidence`, `ee808fa..HEAD`. No merge to main, no tunnel, history not rewritten. No existing scorer or eval file was changed: the new scenes and scorer are new files. **All speech is synthetic. No test with a real microphone was run.** Real-voice recording is deferred, as you asked.

| File | What |
|---|---|
| `vitals_and_findings.md` | Part D1: vitals per type (found, right value, right patient, silent wrong patient) and findings, run by run |
| `gap_lines.md` | Part D2: the `known_gap_vitals` lines and the other vitals lines of the four sets, read by the new reader |
| `no_regression.md` | Part D3: drug and procedure numbers on all seven sets, before and after |
| `dry_runs.md` | Part D4: 5 cold-start dry runs with the vitals line and the handover screen |
| `handover_confirmed/` | Handover sample from dry run 1, patient 2, everything confirmed: `P2.pdf`, `P2.json` (Composition with the handover), `7_handover.png` (screen) |
| `handover_sample/` | Handover sample of scene V01, both patients, nothing confirmed: every line marked "[unconfirmed]" |
| `DEMO_SCRIPT.md`, `RESULTS.md`, `KNOWN_LIMITS.md` | Copies of `docs/` |

## Limits on every commit

| Limit | Final build (f4b3109; the demo commit b20e2f7 changes no app code) |
|---|---|
| Silent dangerous errors on dev-A, dev-B, blind v1, blind v2 | **0, 0, 0, 0** (R2 stays the one, as documented) |
| Typed blind v1 core F1 ≥ 0.86 | 0.906 |
| Piper dev entity F1 within 0.01 of 0.6404 | 0.6404 |
| Full suite, 12 xfail or fewer | 958 passed, 12 xfailed |
| DEMO_SCRIPT dry runs | 5 of 5 pass every step |

**One commit did not meet the suite limit:** `19dc128` (parts A to C) was committed before the suite ran, and failed 2 existing session tests. They took every bundle resource that is not a transcript to be the medication, and the bundle now also holds the handover. Fixed in the next commit (`1686874`) by filtering on the clinical resource type; the intent of the tests is unchanged. Recorded in `results/r22/r26-findings/gates.txt`. Every other commit with app code has its gates in `results/r22/<step>/gates.txt`.

## Part A: vitals

`jatayu/extract/findings.py` reads heart rate, blood pressure, resp rate, SpO2, temperature, glucose, GCS and pain score from the words, each with patient (the same attribution rules as entries), time (word-level) and source words.
- Spoken forms: "one thirty over eighty", "sats ninety-four", "sugar two point one", "GCS thirteen", "pain six out of ten", and the number glued to the word ("GCS14", "Sat89").
- Unit as spoken, or the standard one when it fits the value. A temperature with no unit is °C only if the value is plausible in °C. A glucose with no unit is mmol/L for 1 to 20 and mg/dL for 40 to 630, otherwise no unit and a warning.
- A value outside the plausible range gets `vital_implausible`, never a correction.
- **A vital never makes a drug entry**: a drug word inside the words of a vital is dropped ("glucose 5.6", "oxygen saturation 94"). This is not true for a vital that is not read: see the limits below.
- They are FHIR Observations (LOINC-coded) in the bundle, status preliminary until confirmed.

## Part B: injuries and complaint

Chief complaint, mechanism, injuries with body site, age and sex, as free text with their words. Not coded. Conditions (complaint, injury) and Observations (age, sex, mechanism) in the bundle.

## Part C: handover

Per patient, read-only, built from the validated bundle: on the review screen ("Handover (ATMIST)" button), as a Composition in the JSON, and as a ledger in the PDF. A: age and sex. T: time of incident (never read, so "Not stated" and the start of the recording). M: mechanism. I: injuries and complaint. S: first and latest of each vital. T: confirmed entries only, with times, and how many unconfirmed entries were left out. Every unconfirmed line is marked "unconfirmed". A reviewer confirms or rejects each finding, and assigns a patient to an Unassigned one.

## Part D1: the 12 vitals scenes

`eval/scenes_r26_vitals.yaml`, committed with its scorer before the first run (`c96fc3c`). **I wrote both the scenes and the reader, so these are dev numbers.** I then fixed the reader three times while looking at them.
- 12 scenes, 1 to 3 patients.
- 3 voices per scene, one of them Indian-accented (CMU ARCTIC Indian-English speakers).
- Noise 20, 10 and 5 dB SNR (6 scenes at 10 dB, 3 at 20 dB, 3 at 5 dB).
- 68 vitals and 61 findings.

| Vitals, 68 in all | First run | Final |
|---|---|---|
| Read | 36 | 51 |
| Right value | 30 | 45 |
| Right patient | 28 | 40 |
| Unassigned | 8 | 10 |
| Wrong patient, warned | 0 | 1 |
| **Wrong patient, no warning** | **0** | **0** |
| **Wrong value, no warning** | | **4** |

The four silent wrong values are misheard numbers that still look normal: 88 as 80, 98 as 90, 128 as 120, 38.2 °C as 30 °C. Per type and the findings table: `vitals_and_findings.md`.

**The three fixes, one per commit, each with its failing case:**
1. `fc06ff2`: number glued to the word ("GCS14.", "SATS90, pulse 120, BP85 over 50.", "Sat89"). Read 36 → 42.
2. `8571db5`: the recogniser's spellings of the word ("Respirate 28", "PainScore 7", "sets 94 percent", "Paint 3 out of 10"; "sets" only for 50 to 100, "paint" only with "out of 10"). Read 42 → 51.
3. `f4b3109`: injury words made a drug entry ("Female, 50, leg looks broken": the drug "leg looks" with the age as its dose). A word that is not a known drug, inside an injury or complaint, makes no entry; a known drug is never dropped. False drug entries on the V scenes 6 → 4.

## Part D2: the gap lines

dev-A and dev-B have no `known_gap_vitals` line. The old scorer is unchanged and still leaves these lines out.

| 7 lines (3 `known_gap_vitals`, 2 pain-score remarks, 2 untagged) | Typed | Speech |
|---|---|---|
| Read with the right value | 7 | 4 |
| Right patient | | 3 (1 Unassigned: "Haitian II" for "patient two") |
| Wrong patient, no warning | | 0 |

Not read from speech: "DCS13", "pay 9 out of 10", "breathing for a minute".

## Part D3: no regression

Every field of every one of the seven sets is the same before (`r26-base`, the round 25 build) and after (`r26-fix3`). Table: `no_regression.md`.

## Part D4: the demo

New line at +58 s: "Patient two, pressure one ten over seventy, sats ninety-six."
- The recording is the round 23 one, unchanged, with that line added in the same voice and noise (`data/scenes/demo26`; the hash of the old part is in its meta).
- New steps in the script: confirm the vitals and findings (assigning "woman" and "broken leg" to patient 2), and open the handover.

**5 of 5 runs passed every step.**
- End to review screen: 0.22 to 0.26 s.
- Kill to server ready again: 12.1 to 13.0 s.
- The handover of patient 2 showed sex, the broken leg, both vitals and both drugs, with nothing unconfirmed.

**The first 5 runs (`results/r26-demo-first/`) failed the handover step in all five.** The app was right there; my driver was wrong. It searched the card's text for "unconfirmed", and the note under the card contains that word. The driver now counts lines with that status. Those 5 runs also passed every other step.

In all runs "female" is confirmed twice for patient 2, because both "another woman" and "female" are read. The handover shows it once.

## Environment

The machine was migrated and the old `anpr` env was gone. I rebuilt `anpr`. After fix 2, at your request, the work moved to the conda env `ml`, and the gate of fix 2 ran again there with the same numbers on every set (`results/r22/r26-fix2-ml/`). Changes to `ml`:
- **Packages added:** the project's pinned packages it lacked (faster-whisper, ctranslate2, fastapi, uvicorn, reportlab, piper-tts, pypdf, jiwer, rapidfuzz, onnxruntime and their pins). Nothing already in `ml` was changed or upgraded. Its torch 2.11+cu128 stays, while the lock says 2.10+cu130.
- **Packages built:** llama-cpp-python 0.3.36, built with the system CUDA **13.3** toolkit for sm_120. `DECISIONS.md` says 13.0, so this differs. The LLM tests pass.
- **`av` 18.1.0, as pinned:** PyPI has since yanked it for a decoding bug.
- **Outside the env:**
  - ffmpeg is not on the machine, and apt needs sudo. The suite ran with a conda-forge ffmpeg 9.1 from a scratch folder on PATH.
  - The browser harness uses Playwright's Chromium with libasound from conda-forge, and node 20.20.2 (nvm).
  - None of this is in the repo. `TEAM_HANDOFF.md` still says `anpr`.

## Test counts

958 passed, 12 xfailed (round 24, the last full run before this round: 905 passed, 12 xfailed). New: `tests/test_findings_vitals.py` and `tests/test_handover.py`. Changed: two tests in `tests/test_session_engine.py`, as above.

## Changed files

`git diff --stat ee808fa` without `results/` and the built web app (`jatayu/web/dist`, 3 files):

```
 docs/DEMO_SCRIPT.md                  |  23 +-
 docs/KNOWN_LIMITS.md                 |  21 +-
 docs/RESULTS.md                      |  26 +-
 docs/TEAM_HANDOFF.md                 |   9 +-
 docs/demo/two_patients.yaml          |   4 +
 eval/r26_vitals.py                   | 389 ++++++++++++++++++++++++++++++
 eval/scenes_r26_vitals.yaml          | 361 ++++++++++++++++++++++++++++
 jatayu/extract/findings.py           | 449 +++++++++++++++++++++++++++++++++++
 jatayu/output/pdf.py                 |  14 +-
 jatayu/schemas/fhir_lite.schema.json | 316 ++++++++++++++++++++++++
 jatayu/session/attribution.py        |  11 +-
 jatayu/session/engine.py             |  47 +++-
 jatayu/session/handover.py           | 195 +++++++++++++++
 jatayu/session/outputs.py            |  16 +-
 jatayu/session/router.py             |  36 +++
 jatayu/session/view.py               |  30 ++-
 scripts/demo_dry_run.py              |  96 +++++++-
 tests/test_findings_vitals.py        | 105 ++++++++
 tests/test_handover.py               | 110 +++++++++
 tests/test_session_engine.py         |   4 +-
 web/e2e/hands_free_demo.mjs          |  35 ++-
 web/src/screens/Review.tsx           |  76 +++++-
 web/src/session/api.ts               |  18 +-
```

## Known limits added in this round

These are in `KNOWN_LIMITS.md`, "Vitals, injuries and handover".
- **A misheard vital number can be wrong with no warning.** Play every number.
- **3 vitals lines whose vital was not read still made a warned drug entry:** "Satsnow 94", "Saxman 2-2", and "sugar no 110 after the dextrose".
- **17 of 68 vitals were not read.**
- Only "over" and "/" are read for a blood pressure; "by" is not.
- Injuries are read in five forms only (5 of 10 read).
- Short lists of complaint and mechanism words.
- The time of the incident is never read.
- Nothing is coded.
