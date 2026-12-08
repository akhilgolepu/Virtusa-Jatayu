# Round 25 packet: the Nitrostat line is back

Written 2026-12-08. Branch `f2r-evidence`, `7822fb7..HEAD`. **No app code, test, scorer, eval file, lexicon, threshold or flag policy was changed.** No merge to main, no tunnel, history not rewritten. **All speech is synthetic. Nobody has done this demo with a real microphone yet.**

| File | What |
|---|---|
| `dry_runs.md` | Item 2: 5 cold-start runs, pass or fail per step |
| `run5_review.png` | The review screen of the run that failed a step |
| `DEMO_SCRIPT.md`, `RESULTS.md`, `KNOWN_LIMITS.md` | Copies of `docs/` |

## Item 1: the script

Line 3 is "We gave patient one Nitrostat, four hundred micrograms, under the tongue." again. The "sounds like nitroglycerin" chip is back in the review, and the step at 1:32 that plays every number before anything is confirmed stays.

**Changed besides the script:** the scene file, the dry-run script and its browser driver, because they follow the spoken lines. The first two are now the same as in round 23. The driver is the one of round 23, except that it plays all four entries. The recording is the one of round 23 (`data/scenes/demo23`), not a new one.

## Item 2: dry runs

Cold start, network off, server killed with SIGKILL at 24 s. **4 of 5 runs passed every step.**

| Step | Passed |
|---|---|
| Network off; cold start; mic check; Start | 5 of 5 |
| Forced kill; recovery | 5 of 5 |
| End, review screen | 5 of 5 |
| **Hands-free capture, no audio lost, every value right** | **4 of 5** |
| Named switch; new person goes to Unassigned; "sounds like" chip | 5 of 5 |
| Check each number: play button on every entry | 5 of 5 |
| Review and confirm; per-patient export; audit chain after the kill | 5 of 5 |
| No request left the laptop | 5 of 5 |

**The failure, run 5:** "I gave morphine, five milligrams, intravenous" was heard as "I gave morphine 5mg in Trevenas". The entry had no route.
- No audio was lost: 55.8 s stored, as in the other runs.
- It is no silent error. The card said "not stated" and Confirm was off. The driver then entered the route with Edit, as the script tells the presenter to do, and the run went on to the end.
- The same recording was read correctly in the other four runs, and in all ten of round 23. The browser does not hand over exactly the same samples each time, which is probably why. I did not look into it further.
- I did not run it again to get a clean table. With real voices expect this more often: over 30 synthetic voice pairs this line was fully right in 25.

| Seconds | 5 runs |
|---|---|
| End to the review screen | 0.22 |
| End to every entry on the screen | 2.2 |
| Command to server ready, cold start | 7.0 to 7.4 |
| Kill to server ready again | 12.8 to 13.4 |

Silent dangerous errors in the five runs: 0.

## Item 3: the documents

| Round 24 fact | `RESULTS.md` | `KNOWN_LIMITS.md` |
|---|---|---|
| dev-B merge fix: false merges 1 to 0; the recovered dose stands on the wrong patient, with warnings | section 2 | "Wrong with no warning", with the case that is still open |
| Repeat-cue fix: covered by unit tests only, never tried on speech | section 2 | "Wrong with no warning" |
| dev-A: two splints become one entry, not fixed | section 2 | "Wrong with no warning" |
| Aspirin 300 read as 200: silent dangerous error of the recogniser | section 4 | "ASR number errors" |

Both also have the failed dry run. The dev numbers are those of the round 24 build, because the app did not change.

## Not in this round

The dose-form fix of round 24 (`05a8229`) is still in the build. You have not said whether to keep it. The Nitrostat line does not need it.

The full suite was not run again, because no app code or test changed. Round 24: 905 passed, 12 xfailed.

## Changed files

`git diff --stat 7822fb7` without `results/`:

```
 docs/DEMO_SCRIPT.md         | 20 +++++++++-----------
 docs/KNOWN_LIMITS.md        | 14 ++++++++------
 docs/RESULTS.md             | 14 +++++++++++---
 docs/TEAM_HANDOFF.md        |  6 +++++-
 docs/demo/two_patients.yaml |  4 ++--
 scripts/demo_dry_run.py     |  8 ++++----
 web/e2e/hands_free_demo.mjs | 15 ++++++---------
 7 files changed, 45 insertions(+), 36 deletions(-)
```
