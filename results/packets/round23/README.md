# Round 23 packet: demo readiness and evidence pack

Written 2026-12-08. Branch `f2r-evidence`, `freeze-r22..HEAD`. No new feature. No scorer, existing eval file, lexicon, threshold or flag policy was changed. No merge to main, no tunnel, history not rewritten. **All speech is synthetic. Nobody has done this demo with a real microphone yet.**

| File | What |
|---|---|
| `false_merges.md` | Part B: every set, before and after, and every merge that differs |
| `DEMO_SCRIPT.md` | Part C: the 3-minute script with the exact spoken lines (copy of `docs/`) |
| `dry_runs.md`, `dry_runs_first_five.md` | Part C: 5 runs on the current build, and the 5 before it that found a bug |
| `lines/` | Part C: how often each line is understood, over 30 voice pairs |
| `RESULTS.md`, `KNOWN_LIMITS.md` | Part D (copies of `docs/`) |
| `before_after.md`, `reviewer_actions.md` | The one change that moves the scene numbers |
| `headless/` | Part A: the card in headless Chromium |

Screenshots, PDF and JSON of the dry runs: `results/r23-demo/`, `results/r23-demo-2/`.

| Limit | Allowed | Result |
|---|---|---|
| Silent dangerous errors | 0 on every set | 0 on six sets, **1 on R** (R2, the known limit from round 22) |
| Typed blind v1 core F1 | 0.86 or more | 0.906 |
| Piper dev entity F1 | 0.6362 to 0.6562 | **0.6404** (0.6462 before, see fix 1) |
| Full suite | passes, 12 xfail or fewer | 866 passed, 12 xfailed (round 22: 850 and 12) |

## Please read these first

1. **Preparing the demo found three bugs, and I fixed them.** Two are in the app's screens. One is in the extractor and moves the numbers a little, so it is yours to accept or refuse: `git checkout freeze-r22 -- jatayu/extract/rules.py` takes it out, and its test `tests/test_unknown_drug_comma.py` goes with it. The Nitrostat line of the demo then works less often.
2. **The demo lines are not safe with every voice.** With 30 random pairs of synthetic voices all four entries were completely right in 11, and the chip appeared in 22. I reworded the lines until they were this good; the first draft was right in 1 of 24. In 6 of 30 the Nitrostat line made no entry at all, and once aspirin 300 was read as 200 with no warning. The script has a table of what to do. The dry runs use one pair of voices that is understood.
3. **Two false merges are older than round 22, and they were not in KNOWN_LIMITS.md.** One loses a real dose (devb-sc03). They are listed now and not fixed.

## Part A: card wording (`9b73763`)

For a drug that is not in the list, the main text is the heard word and the lexicon match is a smaller chip, "sounds like X" (28 px and 14 px). Beside it: "Not recorded. Listen first, then tap only if it is right." Nothing else changed: the drug is stored only after a tap, and the tap is logged and counted as before.

**What I left alone:** a sound match of 82% or more is already stored as the lexicon drug, with a warning ("morphing" as morphine). There the main text is still the stored drug, with the heard word beside it. Showing the heard word as the main text would hide what is being confirmed.

Test counts after this commit and fix 1: 865 passed, 12 xfailed. One new test for the wording, and a headless check on C10 and C4.

## Part B: false merges

**The round 22 merge made no false merge.** It added two merges, both right (C1 ondansetron, N2 tranexamic acid).

| Set | Before (`db1c7b6`) | After (`0ce27d3`) | Now | Merges made, before -> after | Pairs that could be merged falsely |
|---|---|---|---|---|---|
| dev-A | 1 | 1 | 1 | 50 -> 50 | 9 |
| dev-B | 1 | 1 | 1 | 35 -> 35 | 6 |
| blind v1 | 0 | 0 | 0 | 5 -> 5 | 0 |
| blind v2 | 0 | 0 | 0 | 1 -> 2 | 0 |
| new person | 0 | 0 | 0 | 1 -> 2 | 0 |
| out of range | 0 | 0 | 0 | 0 -> 0 | 1 |
| R | 0 | 0 | 0 | 1 -> 1 | 0 |

**The last column matters.** The sets in which the new rule acted have no pair of orders that it could have joined wrongly. So this shows that it did no harm there, not that it cannot.

The two old ones:
- **devb-sc03:** ketamine 50 mg IM for patient 3, and 9 seconds later the same for patient 1 with nobody named. One entry, for patient 3. The second dose is lost.
- **dev-sc19:** the sentence "splint applied to the right arm" twice for patient 2. The truth has two splints.

## Part C: demo script and dry runs

The incident: a driver with chest pain (patient one) and a woman who is first only described, so her morphine is Unassigned, and who is then named as patient two. It avoids negation, Hinglish, and the listed limits as far as the wording can.

**Each run:** a fresh copy of the committed code and an empty database, new processes, `./start_demo.sh` with its pre-flight, a network namespace with no route out, and headless Chromium with a WAV file as its microphone. The server gets SIGKILL 24 seconds after Start. The operating system's file cache is not cleared.

| Step | First five (`9de4ef5`) | After fix 3 (`24846a7`) |
|---|---|---|
| Network off; cold start; mic check; Start | 5 of 5 | 5 of 5 |
| Forced kill; recovery | 5 of 5 | 5 of 5 |
| End, review screen | 5 of 5 | 5 of 5 |
| Hands-free capture, no audio lost, every value right | **4 of 5** | 5 of 5 |
| Named switch | **4 of 5** | 5 of 5 |
| New person goes to Unassigned; "sounds like" chip; play button | 5 of 5 | 5 of 5 |
| Review and confirm; per-patient export; audit chain after the kill | 5 of 5 | 5 of 5 |
| No request left the laptop | 5 of 5 | 5 of 5 |

| Seconds, 5 runs after fix 3 | |
|---|---|
| **End to the review screen** | **0.21 to 0.22** |
| End to every entry on the screen | 2.22 to 2.24 |
| Command to server ready, cold start | 7.0 to 7.2 |
| Kill to server ready again (the restart begins about 6 s after the kill) | 13.1 to 13.3 |

Before the first five there were 7 trial runs while I wrote the harness and the lines. They are not counted. Some failed because of my script, some because of the wording, and two showed fix 2.

## Bugs fixed

| | Failing case | Fix | Effect on the scenes |
|---|---|---|---|
| 1 (`a918437`) | **"We gave diclofenac, 75 mg, IM." made no entry.** An unknown drug followed by a comma was dropped, with no warning | A comma is allowed if a number and a unit follow, and if no known drug stands right before | 11 more entries, all warned. 10 are real orders with a misheard drug that used to vanish (seven have a suggestion, six of them right), one is a home medication. Found and fully correct: unchanged. Warned per 10: between 0 and 0.25 more per set |
| 2 (`78bf07e`) | The mic check said "Too loud: clipping" for normal speech. One sample at full scale was enough, and Chrome's automatic gain gives about 5 | Clipping is more than 0.1% of the samples | none |
| 3 (`24846a7`) | The review screen could say "finished" without the last drug, and then it stopped refreshing (dry run 4 of 5: paracetamol) | The status is read before the entries | none |

**Fix 1 in more detail.** Piper dev F1 goes from 0.6462 to 0.6404. Reviewer actions go from 12.6 to 13.0 per session, because orders that had vanished are now on the screen. Suggestions shown go from 16 to 23, and right ones from 13 to 19. A new wrong one is worth knowing: paracetamol heard as "Dipharazepamol" suggests diazepam.

## Part D

`docs/RESULTS.md`: first runs of blind v1 and v2 as the only honest estimates, tuned dev numbers in their own table, real speech "not yet measured", and a link to KNOWN_LIMITS.md. For blind v1 it also gives the numbers as first scored, because the scorer was corrected after that run.

## Part E

**No dev recordings.** `python -m scripts.run_real_baseline` says so and writes nothing.

With recordings it imports S01 to S03 as dev only, and writes the report that round 15 asked for: WER, entity scores per field, drug recall, dangerous errors, wrong drugs by kind, not-stated counts, latency, the 15 worst prompts and the 5 largest causes, against the Piper clips of the same prompts. The accent is not recorded anywhere, so it is an option on the command line. I tested it on 60 synthetic clips as stand-ins for the three speakers (`results/r23-real-runner-test/`). **Those numbers say nothing about real speech.**

## Files

`docs/demo_script.md` is now `docs/demo_script_single_utterance.md`. On Windows and macOS its old name is the same as `DEMO_SCRIPT.md`, and a clone would have lost one of the two.

| Commit | What |
|---|---|
| `9b73763` | Part A |
| `a918437` | Fix 1 |
| `78bf07e` | Fix 2 |
| `24846a7` | Fix 3 |
| `1f79689`, `309df68`, `9de4ef5` | Demo scene, dry-run script, merge count, real-speech runner, final lines |
| `0bdd7c1` | Dry-run results and the runner test |

`git diff --stat freeze-r22 HEAD` without `results/`, `docs/` and the built `jatayu/web/dist`:

```
 eval/r23_merges.py               |  77 +++++++++++++
 jatayu/extract/rules.py          |   7 +-
 jatayu/session/router.py         |   6 +-
 scripts/demo_dry_run.py          | 205 +++++++++++++++++++++++++++++++++
 scripts/run_real_baseline.py     | 237 +++++++++++++++++++++++++++++++++++++++
 tests/test_run_real_baseline.py  |  56 +++++++++
 tests/test_suggestion.py         |  10 ++
 tests/test_unknown_drug_comma.py |  31 +++++
 tests/test_view_finished_race.py |  27 +++++
 web/e2e/hands_free_demo.mjs      | 143 +++++++++++++++++++++++
 web/package.json                 |   3 +-
 web/src/app.css                  |   4 +
 web/src/components/EntryCard.tsx |  13 ++-
 web/src/screens/Review.tsx       |  12 +-
 web/src/session/mic.ts           |   8 +-
 web/test/mic.test.mjs            |  14 +++
 16 files changed, 832 insertions(+), 21 deletions(-)
```
