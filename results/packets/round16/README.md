# Round 16 packet (Part B): hands-free incident mode

Branch `f2r-evidence`; nothing merged to main. Rules mode stays the default; no extractor, lexicon, validator, threshold, ASR setting or drug-name prompt changed. No test-split clip or sealed scene was read, played or processed; `eval/real_test.py` was not run; no release file exists; no audio is in git. **Every number here is DEV (synthetic scenes). None is a headline.**

**Bottom line:** the mode works end to end and loses no audio, but on synthetic scenes it is **not safe to rely on without careful review**: 39 wrong-patient records over 188 true entries, 53% route accuracy, and under a third of repeated orders merged.

| In this folder | |
|---|---|
| `interim_m1.md` | milestone 1 note (written late; it says so) |
| `DESIGN.md` | one page: what runs where, rules, clock, privacy, assumptions, choices made |
| `demo_script.md` | 90-second two-patient demo with siren noise |
| `../../r16-scenes/report.md` | all metric tables (GPU and CPU), recovery, precedence, first run against final, per scene |
| `../../r16-wifi-off/report.md` | a whole session in a namespace with no network: **PASS**, 0 outbound attempts |

## Items

| # | Item | State |
|---|---|---|
| 1-5 | Capture with hash-before-process, VAD on the recording clock, ASR queue, extraction with time source, timeline | done |
| 6 | Patients P1..Pn, 60 s carry-over, Unassigned, basis stored, never auto-assigned | done |
| 7 | 20 s merge with precedence; intent from cue words | done; merging is weak in practice (below) |
| 8 | Review screen: per patient, flagged first, playback, confirm/edit/reject, required fields, optional silent dose alert (off) | done |
| 9 | Per-patient JSON and PDF ("Unidentified patient N"), incident timeline, unconfirmed labels | done |
| 10 | Consent on Start; keep or delete-after-review with hashes; nothing leaves the device | done |
| 11 | Dev scenes | 24 (`dev-sc01`..`dev-sc24`, 2-9 min) plus `demo-two-patients`; rebuilt by `python -m datagen.scenes` (seed 16) |
| 12 | Report | done |
| 13 | Tests and full suite | 583 passed, 12 xfailed |

## Main numbers, DEV (synthetic scenes)

| Measure | Value |
|---|---|
| Entry recall / precision | 83.0% / 60.9% (74.3% with unmerged repeats set aside) |
| Attribution when the patient was named (basis explicit) | 54 right, 1 wrong |
| Attribution by carry-over | 60 right, **24 wrong** |
| Unassigned | 17, none auto-assigned |
| **Wrong-patient records** | **39**, 5 of them with no flag |
| False entries per minute of chatter | 3.19 (all need a fix or a tick before Confirm) |
| Time error, median / p95 | 0.14 s / 12.0 s |
| Merge accuracy / false merges | 28.1% / 1 |
| Intent accuracy | 56.4% (43 unclear and flagged, 25 wrong) |
| 60 min, GPU: RTF / worst lag / RSS | 0.040 / 2.3 s / 1256 → 1293 MB |
| 60 min, CPU i5-14400F: RTF / worst lag | 0.22 / 14.9 s |
| SIGKILL recovery (4 kill points) | audio, segment cuts, transcripts and entries identical to an uninterrupted run |
| 20 s merge against 60 s carry-over (11 cases) | none merged across patients; 9 kept apart and flagged, 2 kept apart with no flag |

## Known limits

**Safety**
1. **Carry-over is wrong 24 times in 84.** A crew that changes patient without saying so is undetectable (10 of 11 read cases went to the wrong patient). A misheard tag does the same.
2. **A drug that is only mentioned becomes an entry** ("do we have more adrenaline"): 34 entries, the largest source of chatter errors. They have empty fields and cannot be confirmed as they stand.
3. **Intent can mislead.** When a repeat does not merge, the order and the "given" are two entries. A reviewer who rejects the "given" copy as a duplicate would leave a record saying only "ordered" (25 matched entries read "ordered" though given).
4. A spoken time that is not read leaves the recording clock; the only flag is v1's low `time_not_stated`.
5. A wrong device clock shifts every recording-clock time (`DESIGN.md`).

**Recognition**

6. Route is right 53% of the time on these scenes: "IM" and "IV" are often heard as other words. This is the main reason repeats do not merge (25 of the unmerged differ only in route).
7. Cross-talk can replace a clinical line with the other speaker's words.
8. The recogniser is not fully deterministic on garbled audio: one word differed between two runs of the same scene in one check; the recorded recovery control was identical.
9. Procedure intent is usually "unclear": "applied", "done" are not cue words.

**Evidence**

10. Scenes are synthetic: Piper voices, a short templated chatter list, scripts written by the same author as the rules. No real speech, no real crew.
11. Two flag rules and one segmentation fix were added after the first scoring run, so the final numbers are tuned on dev. The first run is in the report (44 wrong-patient, 7 unflagged).
12. The UI was driven in headless Chromium with a substituted microphone stream, including a reload mid-session. **It has not been tried with a real microphone, in another browser, on a phone, or by a user.** The last change (Capture and Incidents pointing sessions to review) was type-checked and API-tested, not clicked through. Firefox may refuse the 16 kHz audio context.
13. Recording stops if the page closes or the machine sleeps. A reload loses up to the last 0.5 s slice and everything said until Resume (about 0.6 s in the scripted run, longer by hand).
14. No speaker separation. The review screen was not tried with an hour-long session's number of entries.
15. The backlog degrade path never triggered at these speeds; it is covered by a test only.

## Changed files (7a8a156..HEAD, excluding built web assets)

- New: `jatayu/session/{__init__,engine,segmenter,attribution,view,outputs,router}.py`; `web/src/session/{api,capture}.ts`; `web/src/screens/{Session,Review}.tsx`; `datagen/scenes.py`; `eval/{scenes,scenes_report}.py`; `tests/{test_session_engine,test_session_rules}.py`.
- Changed: `jatayu/api.py` (session router, resume on server start, session confirm check, v1 export and input refused for sessions); `jatayu/asr.py` (optional per-call beam, word times); `jatayu/incident.py` (review rows in the fold); `jatayu/output/pdf.py` (session entries show UNCONFIRMED, intent, patient basis); `web/src/{App.tsx,app.css,api.ts,components/EntryCard.tsx,screens/Capture.tsx,screens/Incidents.tsx}`; `scripts/wifi_off_proof.py` (`--session`); `tests/test_spa.py`.

## Tests

`tests/test_session_rules.py` (tags, aliases, carry-over, unreadable tags, intent, merge precedence, times) and `tests/test_session_engine.py` (consent, hash-before-process, idempotent chunks and gaps, clock stamps, timeline, crash and restart, resume on server start, degrade and restore, segment cuts across restart, review blockers, possible-duplicate tick, silent alert, exports, ordered-never-administered, required fields, retention, v1 refusal).

## Rerun

```
python -m datagen.scenes && python -m datagen.scenes --demo
python -m eval.scenes run && python -m eval.scenes long && python -m eval.scenes recovery && python -m eval.scenes report
JATAYU_ASR_DEVICE=cpu JATAYU_ASR_COMPUTE=int8 python -m eval.scenes long --out results/r16-scenes/cpu
python -m scripts.wifi_off_proof --session --tag r16-wifi-off
```
