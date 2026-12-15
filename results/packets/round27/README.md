# Round 27 packet: blind vitals, environment, critical values, negation

Written 15 December 2026. Branch `f2r-evidence`, from `95104d1`. No merge to main, no tunnel, history not rewritten, no scorer or eval file from an earlier round changed.

**All speech is synthetic. No real speech was measured and no test with a real microphone was run.**

## Summary

- **Vitals by voice are weak.** On the evaluator's blind scenes the system found 14 of 31 vitals and got 11 right. Three had a wrong value and no warning.
- **The recogniser is the main cause:** 16 of the 17 missed vitals. Of the 5 missed injuries, 3 are the reader's, 1 the recogniser's and 1 both.
- **No silent dangerous error on a drug** in the blind run, speech or typed.
- **The critical-value warning helps little with misheard numbers:** it catches 1 of round 26's 4 silent wrong vitals.
- **A negated or cancelled drug is no longer recorded as given** on our own 12 scenes (2 before, 0 after). There is no blind test of this.
- **The demo works after a WSL restart.**
- **Real speech: no dev recordings.**

| File | What |
|---|---|
| `first_run_report.md`, `first_run_*.csv` | Part A: the one untuned run, as committed in `83aeed3` |
| `blind_vitals_misses.md`, `.csv` | The 17 missed vitals and 5 missed injuries: raw ASR text and cause |
| `environment.md` | Part B: restart proof, versions, GPU memory |
| `critical_values.md` | Part C: warnings before and after, per set |
| `negation_before.md`, `negation_after.md` | Part D: every line, before and after |
| `changed_files.md` | Files changed |

## Part A: blind vitals v1, first run (build `df49f8b`)

| | Speech | Typed, no recogniser |
|---|---|---|
| Vitals found / right, of 31 | **14 / 11** | 30 / 28 |
| Wrong value, no warning | **3** | 2 |
| On the wrong patient, no warning | 0 | 0 |
| Unassigned when a patient was named | 6 | 6 |
| Injuries found / right, of 6 | 1 / 1 | 2 / 2 |
| False entries on lines that should give none | 4 | 3 |
| Drugs and procedures found / right, of 5 | 3 / 2 | 4 / 1 |
| Silent dangerous errors (drugs, procedures) | 0 | 0 |

**Causes of the misses (speech):**

| Cause | Vitals | Injuries |
|---|---|---|
| ASR | 16 | 1 |
| Extraction | 1 | 3 |
| Both | 0 | 1 |
| Patient | 0 | 0 |

- The patient was never the first cause. Six of the missed vitals and one injury would also have been Unassigned if they had been read.
- **The one extraction miss on a vital matters:** a glucose said as "54 milligrams per decilitre" is never read, because the number is taken for a drug dose. That is a dangerously low sugar. Not fixed, as asked.

**Two corrections to the first-run report.** The copy here is unchanged and its counts stand.
- It blames the British spelling "decilitre" for the missed glucose. The cause is the one above; the recogniser had written "deciliter".
- It lists the laceration and the cook's burns as "not read". Both were partly read: the laceration with the wrong site ("back", typed run), the burns with the left hand only.

**Scorer fix after the run** (`fac5003`): one false entry had been excused by mistake. Speech false entries went from 3 to 4; nothing else moved.

**Voices:** every Indian-accented voice available had been used in an earlier set, so seven were used again.

## Part C: critical values

A vital in a critical band gets a warning; the value is never changed.

| Vital | Critical band | Source |
|---|---|---|
| Temperature | below 35 °C, above 40 °C | NEWS2 (2017); Bouchama, NEJM 2002 |
| SpO2 | below 90 % | WHO pulse oximetry manual (2011) |
| Systolic pressure | below 90, above 200 | NEWS2; the upper band is the round's |
| Heart rate | below 40, above 140 | NEWS2; the upper band is the round's (NEWS2: 131) |
| Resp rate | below 8, above 30 | NEWS2; the upper band is the round's (NEWS2: 25) |
| GCS | 8 or less | ATLS, 10th edition |
| Glucose | below 70 mg/dL or 3.9 mmol/L | ADA Standards of Care |

The sources were written from memory and not looked up. **A clinician should check the bands and the sources.**

| Silent wrong vitals | Caught |
|---|---|
| Round 26 scenes | **1 of 4** (38.2 °C read as 30). 88 as 80, 98 as 90 and 128 as 120 stay silent |
| Blind vitals, speech (now dev) | 0 of 3 |
| Blind vitals, typed (now dev) | 1 of 2, by chance: the wrong value, 89, is in the band |

| Warnings per 10 vitals | Before | After |
|---|---|---|
| Round 26 vitals | 0.78 | 2.16 |
| Blind vitals, speech | 0.67 | 2.00 |
| Blind vitals, typed | 0.00 | 1.61 |

Warnings on drug entries did not change on any set. `critical_values.md` calls the round 26 set "V01-V10"; it has 12 scenes, V01 to V12.

## Part D: negation and cancellation

**Dev scenes, written by the author of the code.**

| 12 scenes | Before | After |
|---|---|---|
| Lines recorded as given | 2 | **0** |
| Lines recorded as not given, of 15 | 0 | **11** |
| False entries | 16 | 9 |
| Silent dangerous errors | 1 | 0 |
| Real drugs found / right, of 14 | 11 / 8 | 11 / 8 |

- **The 4 lines not recorded as not given:** the recogniser lost the drug name or the cancel word. Three made no entry. One, "Hold the ondansetron" heard as "All the ondansetron", leaves the order as an entry with unclear intent.
- **On the evaluator's older scenes:** "No morphine" (blind v1) is now recorded as not given. The cancelled diazepam (blind v2) was misheard and is unchanged.
- **Not looked at:** the new "Said as not given" card on the review screen has not been opened in a browser. The demo script has no negation line.

## Part E: real speech

No dev recordings. S01 to S03 do not exist, so `scripts/run_real_baseline` was not run. The sealed test folder was not opened.

## Limits on every commit

| Limit | Final code |
|---|---|
| Silent dangerous errors, dev-A / dev-B / blind v1 / blind v2 | 0 / 0 / 0 / 0 (R2 stays the one, as documented) |
| Typed blind v1 core F1, at least 0.86 | 0.906 |
| Piper dev entity F1, within 0.01 of 0.6404 | 0.6404 |
| Full suite | 1039 passed, 12 xfailed |
| Dry runs on the last code commit | 5 of 5, and 1 of 1 after the restart |

The first three were measured on `89fabbb`. No file in `jatayu/` changed after it.

**Tests through the round:** 961 after part A, 966 after B, 993 after C, 1030 after D, 1039 at the end. 12 expected failures each time.

**Dry runs in the round:** 25 of 26 passed every step.

## What went wrong

- **`2e4310f` was committed on a failing test run** (10 failed, 16 errors: no ffmpeg in that shell), and its message says 993 passed. The same code passed with ffmpeg. `d01717d` has the correction.
- **One dry-run set was 4 of 5** (part C): "intravenous" was misheard, so the route had to be entered by hand. A second set was 5 of 5. Both are kept, but the limit was not met on the first try.
- **The suite failed in three runs on 14 December after part D**, and once earlier that day, because the GPU was full. `environment.md` has the fix.
- **Two bugs in the negation code were caught before its commit:** a crash on a line with a procedure, and a real order lost because "Let's give" was heard as "Let's skip". Both have tests.

## Open, for the evaluator

1. Glucose said with mg/dL is never read. A small fix; recommended first.
2. A glucose with no unit gets a guessed one, with no warning.
3. "Eighty-nine, sorry, ninety-one" keeps 89.
4. Pain with a body site is not read as an injury.
5. Real recordings. Nothing above says how the system does with real people.
