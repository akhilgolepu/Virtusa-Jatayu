# Round 19 packet: fixes with measured trade-offs

Written 2026-12-06. Branch `f2r-evidence`, `e847485..HEAD`. All numbers are on **dev sets** (dev-A, dev-B and blind v1, which became a dev set in round 18): synthetic Piper voices, small sets, and the fixes were chosen on them. They are optimistic and are not headlines. Rules mode. No scorer and no existing eval file was changed. No merge to main, no tunnel, history not rewritten.

| File | What |
|---|---|
| `part_a_policy_tables.md` | Part A: all 11 policies on the three sets, on the old build and on the final build |
| `before_after.md` | Every change, before and after, on the three sets, with the no-regression limits |
| `procedure_terms.md` | Part B: every term added and its source |
| `part_b_prompt.md` | Part B: prompt length against drug and procedure recall |
| `part_c_numbers.md`, `part_c_numbers_before_prompt.md`, `part_c_latency.md` | Part C |
| `blind_v1_per_scene.csv` (final), `blind_v1_per_scene_before.csv` | Blind v1 per scene |
| `screens/` | The review screen with info labels and warnings (headless Chromium) |
| `part0/tests.txt` | Part 0 test runs |

## Result

| | dev-A before -> after | dev-B before -> after | blind v1 before -> after |
|---|---|---|---|
| **Silent dangerous errors** | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| Dangerous errors, flagged or not | 40 -> 39 | 28 -> 24 | 4 -> 2 |
| Flagged entries per 10 | 9.15 -> 7.63 | 8.94 -> 7.14 | 10.0 -> 7.50 |
| Flag precision | 26.3% -> 30.7% | 21.3% -> 25.0% | 13.3% -> 9.1% |
| Flag recall | 100% -> 100% | 96.4% -> 100% | 100% -> 100% |
| Entries found | 154 -> 161 of 188 | 134 -> 132 of 164 | 28 -> 30 of 32 |
| Procedures found | 14 -> 19 of 28 | 19 -> 20 of 26 | 3 -> 6 of 7 |
| False entries (with no warning) | 34 (0) -> 33 (1) | 36 (0) -> 36 (2) | 9 (0) -> 6 (0) |

- **The target of 5 flagged per 10 is not met.** It is 7.4 over the three sets together. No policy I tried gets to 5: even "never warn on a carried-over patient" leaves 5.75 and lets 29 dangerous errors through silently.
- A flag is still wrong about two times in three or more. Blind v1 flag precision fell because only 2 dangerous errors are left there to find (2 of 22 flagged scored records).
- Wrong patients did not go down (33, 13 and 1). They are warned about, not prevented.
- dev-B lost 2 entries. Over the three sets, false entries with no warning went from 0 to 3.

## Part 0: hygiene

1. `results/run_log.jsonl` committed as the runs wrote it (`4d4fc0d`), then annotated (`9e28350`). The two rows whose runner reads `eval.blind` have a `note` saying they ran the blind-scenes code. 400 NUL bytes that made row 156 unreadable were removed.
2. `git diff --stat 66dab77 e847485 -- jatayu web` is empty.
3. `test_synthesize_entry_says_the_drug_slower` alone: 3 of 3 passed. Full suite twice, no other pytest running: 643 passed, 12 xfailed, both times. The round-18 failure did not come back. Load from a second pytest is the likely cause, not a proven one.
4. The definitions of flag precision and recall, and the 9 false entries by scene, line, text and cause, are in the addendum of `results/packets/round18/first_run_report.md`. The addendum also corrects three causes I had wrong: IV access, defibrillation and tourniquet were already in the lexicon.

## Part A: flag policy

**Info label** (every entry, never hidden, not a warning): how the patient was found (named, carried over and how many seconds after the patient was named, unassigned, set by the reviewer), the intent, and the required values not stated.

**Warning** (policy P3u, `jatayu/session/policy.py`):

| Warns | Does not warn (info label only) |
|---|---|
| patient unassigned or unclear | unclear intent |
| carried-over patient, **if more than one patient may be present**: two patients named in the session, or a tag whose number could not be read | carried-over patient when one patient was named and no tag was unreadable |
| a dose number read with **no unit** | other missing values (the card shows them empty, and confirm is blocked) |
| every drug, dose, unit and route check: not in the lexicon, sound-alike, out of range, possible duplicate, uncertain route, low recogniser confidence, "to" before a dose (part C), unclear time | |

**Sweep on the final build** (full tables, and the same sweep on the old build, in `part_a_policy_tables.md`). Each cell is dev-A / dev-B / blind v1.

| Policy | Silent dangerous errors | Flagged per 10 | Flag precision | Flag recall | Meets the rule |
|---|---|---|---|---|---|
| P0 flag every carry-over (round 18) | 0 / 0 / 0 | 9.12 / 9.11 / 10.0 | 25.2 / 18.9 / 6.5% | 100 / 100 / 100% | yes |
| P1 unclear intent is info | 0 / 0 / 0 | 8.51 / 7.98 / 8.33 | 27.3 / 22.2 / 8.0% | 100 / 100 / 100% | yes |
| P2 P1 + missing values are info | 1 / 1 / 0 | 8.04 / 7.80 / 7.78 | 28.4 / 21.9 / 8.7% | 97.4 / 95.8 / 100% | no |
| P3 P2 + carry-over only if several patients | 1 / 1 / 0 | 7.47 / 7.02 / 6.67 | 30.6 / 24.5 / 10.0% | 97.4 / 95.8 / 100% | no |
| **P3u** P3 + number without unit | **0 / 0 / 0** | **7.63 / 7.14 / 7.50** | 30.7 / 25.0 / 9.1% | 100 / 100 / 100% | **yes, chosen** |
| P3m P3 + every missing value | 0 / 0 / 0 | 7.99 / 7.50 / 7.78 | 29.1 / 24.0 / 8.7% | 100 / 100 / 100% | yes |
| P4-15 P3, only on a cue, a high-alert drug or a tag older than 15 s | 7 / 3 / 0 | 6.96 / 6.90 / 6.67 | 28.1 / 22.8 / 10.0% | 82.0 / 87.5 / 100% | no |
| P5 carry-over never warns | 19 / 9 / 1 | 5.41 / 6.07 / 6.11 | 23.5 / 18.8 / 5.6% | 51.3 / 62.5 / 50% | no |

- **The choice changed once.** On the old build the rule picks P3, and I built P3 first (`02c67de`). Two errors there were caught only by accident: the number of "patient 1" counted as a second dose number. Once that accident was fixed (B3a), P3 let them through silently, so the number-without-unit warning was added (A2). On the old build P3u is 0.05 flagged per 10 above P3.
- A carry-over age limit does not work: many wrong patients come 3 to 6 s after the last tag, with no cue that the crew switched.
- I did not turn off the dose-range, sound-alike or duplicate checks, though removing some would lower the count. They exist for errors these scenes hardly contain.

**Please decide:** the confirm step is unchanged. A carried-over patient and an unclear intent must still be settled before an entry can be confirmed, even when the entry carries no warning. So the reviewer sees fewer warnings but has the same number of things to settle. Should a carried-over patient in a one-patient session be confirmable without that step?

## Part B: procedure recall

| Procedures found | dev-A | dev-B | blind v1 | Commit |
|---|---|---|---|---|
| Before | 14 of 28 | 19 of 26 | 3 of 7 | |
| B1: procedure family, 14 -> 41 procedures, 230 terms | 14 | 19 | 4 | `7720c0a` |
| B2: words joined by a hyphen ("Shock-delivered") | 14 | 19 | 5 | `c0c2402` |
| B3: 7 procedure words in the prompt | 19 | 20 | 6 | `a3cc434` |

- **Sources:** the procedures come from NASEMSO v3.0 (the document the lexicon already cites) and the NEMSIS procedure list. 91 of the 230 terms are in a source word for word. The other 139 are spoken variants I wrote, and no clinician has checked them.
- The word list alone did nothing for dev-A and dev-B. Almost all their misses are misheard words ("CPVAR", "splinter plate").
- Bare "cannula" is not a term, because it also means a nasal cannula. "Cannula in", "wide bore cannula" and similar are.

**Prompt and drug recall** (recogniser run from scratch for each prompt; the unchanged prompt reproduced the cached results):

| Prompt | Procedures found (61) | Drugs found in the scenes (323) | Piper dev drug-term recall (460) | Piper dev F1 |
|---|---|---|---|---|
| No procedures (before) | 38 | 280 | 0.574 | 0.645 |
| **7 words, as many as fit (used)** | 45 | 278 | 0.563 | 0.650 |
| All 25 words (13 drug names pushed out) | 43 | 277 | 0.498 | 0.621, **fails the 0.01 limit** |

The short list costs a little drug recall (2 of 323 in the scenes, about 1 point on Piper dev) and gains 7 of 61 procedures. Set `JATAYU_ASR_PROMPT_PROCEDURES=off` to undo it.

**B3a** (found while testing the prompt): "Patient 1, ondansetron for milligrams" was read as a dose of 1. A patient's number is now never a dose.

## Part C: number confidence

Word probabilities are available, and a check at 0.2 already existed. I swept the threshold T for dose and unit words, and T stays at 0.2.

| T | Silent dose or unit errors (dev-A / dev-B / blind) | Entries flagged (dev-A / dev-B / blind) |
|---|---|---|
| 0.2 (kept) | 0 / 1 / 0 | 148 / 119 / 28 |
| 0.5 | 0 / 1 / 0 | 152 / 121 / 29 |
| 0.7 | 0 / 1 / 0 | 161 / 134 / 34 |
| 0.9 | 0 / 0 / 0 | 177 / 148 / 36 |

- **Silent dose errors caught: none at any T below 0.9.** dev-A has no silent dose error to choose T by. At 0.9 the one on dev-B is caught, at the price of 66 more flagged entries over the three sets.
- **Latency:** no change, since T did not move. The check takes under 0.1 ms per segment. The word probabilities cost about 19 ms per segment (229 against 210 ms) and have been on since round 4.
- **devb-sc09:** "gave hydrocortisone two hundred milligrams" came out as "gave hydrocortisone **to 100** milligrams". The model was sure of it: p = 0.89 for "to" and 0.90 for "100". The extractor then read 100 correctly from a wrong transcript. The same thing happened in devb-sc08.
- **C2, the fix for it:** "to" or "too" straight before a dose is now a warning, except in "up to 100", "increased to 100" and "5 to 10". It removes the last silent error and adds 1 flag (dev-B).

**Where wrong doses and wrong drugs come from** (automatic rule: was the right value in the transcript?, then read by hand):

| | Wrong doses | Wrong drugs |
|---|---|---|
| Before the new prompt | 9: 7 ASR, 1 extraction, 1 both | 15: all ASR |
| After it | 5: 4 ASR, 1 both | 12: all ASR |

My reading differs from the automatic rule, which says ASR for all, in two cases. In dev-sc13 "four" was in the transcript as "four-minute" and the extractor took "five minutes" instead. In devb-sc20 the recogniser lost "forty" and the extractor took "two" from "two minutes to go". In some of the "ASR" drug cases the extractor also matched the garbled word to a drug by sound ("dies upon" to aspirin).

## Part D: the 9 blind false entries

| Cause | Cases | Now |
|---|---|---|
| ASR, five different mishearings | B1 line 4 "320, 4"; B4 line 9 "IN"; B7 line 1 "Plaida 1510"; B8 line 5 "Bentanal"; B9 line 5 "Furosemide" | B9 is gone with the new prompt, four remain |
| Merge rule, one cause | both B3 naloxone confirmations | **fixed** |
| Extraction, two different mechanisms | B1 line 1 "control" read as ketorolac; B8 line 3 "two" of "two vials" read as a dose | left alone, one case each |

Two unassigned copies of one order never merged, even when nobody had been named in the whole call. Now they merge if no patient, no garbled tag and no "other patient" has been heard. The merged entry stays unassigned and a warning. With the round-18 recogniser output the change takes blind v1 from 9 to 7 false entries. On the final build it takes 7 to 6, because the new prompt had already removed one of the two. dev-A and dev-B did not change.

The ASR group has 5 cases but no common fix, so I did not write rules for single words.

## Part E

**No dev recordings.** `data/real/` holds the test split only. Nothing was run on real speech, and no real microphone test was run.

## Tests and limits

- Final full suite: **702 passed, 12 xfailed**, the same 12 as before. After every change the typed blind v1 core F1 was 0.906 (limit 0.86) and Piper dev F1 0.6445 to 0.6462 (limit 0.01). Those Piper numbers reuse old transcripts, so the prompt's effect is the fresh-output column in part B.
- `tests/test_lexicon.py` had a check that the lexicon holds 10 to 15 procedures. I changed it to ask for at least 40, each with a source.

`git diff --stat e847485 HEAD -- eval/` (new files only):

```
 eval/r19.py         | 177 ++++++++++++++++++++++++++++++++++++++++++++++++++++
 eval/r19_latency.py |  55 ++++++++++++++++
 eval/r19_numbers.py | 154 +++++++++++++++++++++++++++++++++++++++++++++
 eval/r19_policy.py  | 155 +++++++++++++++++++++++++++++++++++++++++++++
 eval/r19_prompt.py  |  81 ++++++++++++++++++++++++
 5 files changed, 622 insertions(+)
```

**Changed files**
- System: `jatayu/session/{policy (new),view,engine,attribution,outputs}.py`, `jatayu/extract/rules.py`, `jatayu/asr.py`, `jatayu/config.py`, `jatayu/lexicon/{__init__.py,procedures.yaml}`
- Web: `web/src/screens/Review.tsx`, `web/src/components/EntryCard.tsx`, `web/src/session/api.ts`, `web/src/app.css`, built bundle `jatayu/web/dist`
- Tests: `tests/{test_review_policy,test_misheard_number,test_prompt_procedures}.py` (new), `tests/test_lexicon.py`
- Results and docs: `results/r19*`, `results/packets/round19/`, `results/packets/round18/first_run_report.md`, `results/run_log.jsonl`, `docs/TEAM_HANDOFF.md`

**Limits**
- **The main risk of the new policy:** if a second patient is treated and never named in the call, carried-over entries for that patient get no warning. The info label and the confirm step still show the assumption. No scene in the three sets has this and slips through, but real calls could.
- Garbled tags are recognised from the mishearings seen in these sets ("Haitian", "patience"). Other garbles will be missed.
- Blind v1 has 9 scenes and 32 entries, so one entry moves a rate by 3 points.
- One commit message has a wrong number: B3 says drugs found went from 281 to 278 of 323. It is 280 to 278. I left it, since history is not to be rewritten.
