# Round 21 packet: new-person switch, never-guess drugs, accuracy breakdown

Written 2026-12-07. Branch `f2r-evidence`, `16a5e51..HEAD`. Synthetic voices and noise throughout, small sets. **There is no blind number in this packet.** All four sets are dev sets, the 19 new scenes were written by the team, and the fixes were chosen on them. Rules mode. No scorer and no existing eval file was changed. No merge to main, no tunnel, history not rewritten.

| File | What |
|---|---|
| `part_a.md` | Part A: the 10 incomplete entries, the 5 false entries with no warning, why C1 was not silent |
| `before_after.md` | Every change on all four sets and on the new scenes |
| `part_c_matches.md` | Part C: every drug name that changed, with the raw ASR text |

## Result

| | dev-A | dev-B | blind v1 | blind v2 | new scenes N (9) | controls K (4) |
|---|---|---|---|---|---|---|
| **Silent wrong-patient errors**, before -> after | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | **9 -> 0** | 0 -> 0 |
| **Silent dangerous errors**, before -> after | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 | **9 -> 0** | 0 -> 0 |
| Dangerous errors, all warned after | 39 -> 41 | 24 -> 28 | 2 -> 3 | 4 -> 4 | 12 -> 2 | 0 -> 1 |
| Warned entries per 10 | 6.44 -> 6.49 | 5.71 -> 5.68 | 5.28 -> 5.28 | 4.72 -> 4.17 | 1.50 -> 1.90 | 1.25 -> 1.25 |
| Flag precision (header) | 47.2% -> 52.7% | 50.0% -> 55.2% | 36.8% -> 42.1% | 70.6% -> 73.3% | 3/3 -> 4/4 | 0/1 -> 1/1 |
| Entries found | 161 -> 159 of 188 | 132 -> 128 of 164 | 30 -> 29 of 32 | 24 -> 25 of 29 | 18 -> 17 of 21 | 8 -> 7 of 8 |

**Most of the rise in flag precision is not an improvement.** It comes from Part C: a drug that was matched correctly by sound ("metazolam", midazolam) is now recorded as heard, so it counts as a wrong drug with a warning.

| Limit | Allowed | Result |
|---|---|---|
| Typed blind v1 core F1 | 0.86 or more | 0.906 |
| Piper dev entity F1 | 0.6362 to 0.6562 | 0.6462, **see point 1 below** |
| Full suite | passes, 12 xfail or fewer | 816 passed, 12 xfailed |
| Silent dangerous errors | 0 on all four sets | 0 |

## Please read these first

1. **Two rules of this round conflict, and the product owner chose how to settle it.** Recording every poorly matching drug as heard takes Piper dev entity F1 from 0.6462 to **0.5971**, below the limit of 0.6362. Any spelling line that refuses tramadol (0.80) does: 0.6178 at 0.801, 0.6100 at 0.84, 0.5971 at 0.88. So the rule applies **in hands-free sessions only**. The one-utterance screen still records the nearest drug, with the "did you mean" tick before it can be confirmed; tramadol is still proposed as ketorolac there. **The Piper limit holds only because Piper dev measures that other path. It does not show that the session rule is free.**
2. **The session rule costs more right matches than it removes wrong ones**: 20 correct matches lost and 8 wrong ones removed on the four sets. Every lost one carries a warning and shows the word as heard, but the reviewer cannot edit a drug name on the card: they have to reject the entry and add it again.
3. **The new-person cue has known holes** (listed under Part B). One of them can still give a silent wrong patient.
4. **One test failed once.** `test_api.py::test_llm_only_needs_the_experimental_switch` failed in the first full run after B2. It passed three times alone and in the three full runs since. It loads the real language model through the one-utterance path, which this round had not changed at that point. I did not find the cause.

## Part A (`part_a.md`)

- **The 10 incomplete entries on blind v2.** First cause: ASR 7, lexicon 2, extraction 1, merge 0, scorer 0. Seven of the ten are a missing route.
- **The 5 false entries with no warning.** ASR 3, extraction 2 (the same sentence, "The label says amiodarone is 150 milligrams per vial.", in two scenes).
- **C1 was protected by timing only**: a silence of 32.8 s (limit 30 s), and the last readable tag more than 60 s earlier. With both rules off it fails exactly as the reproduction does.

## Part B: new-person switch

**Failure addressed:** "Patient one, driver, neck pain." / "The passenger is bleeding from the scalp." / "Ondansetron 4 mg IV given." went on patient 1 with no warning.

**The change (`jatayu/session/people.py`):** a newly described person ends carry-over. Later entries are Unassigned until a patient is named, and the card says why ("Somebody new was described ("The passenger") after patient 1 was named"). An Unassigned entry cannot be confirmed until the reviewer assigns it. No patient is created.

- **It is a cue:** a person noun with an article, a possessive or "another" ("the driver", "an old man", "her husband"); "the other one"; a bare noun that opens a sentence ("Passenger has ...").
- **It is no cue:** a pronoun; the words that introduce a numbered patient; the same person again ("girl", then "the child"); a bystander who speaks or is spoken to ("his wife says", "tell the driver").

I chose Unassigned and not a warning on patient 1, because nothing then stands on the wrong person. It also leaves the number of warnings alone.

| B2 alone, before -> after | dev-A | dev-B | blind v1 | blind v2 | new scenes N | controls K |
|---|---|---|---|---|---|---|
| Silent wrong patient / all wrong patient | 0/33 -> 0/33 | 0/13 -> 0/13 | 0/1 -> 0/1 | 0/0 -> 0/0 | **9/11 -> 0/0** | 0/0 -> 0/0 |
| Warned per 10 | 6.44 -> 6.44 | 5.71 -> 5.71 | 5.28 -> 5.28 | 4.72 -> 4.72 | 1.50 -> 1.90 | 1.25 -> 1.25 |
| Flag precision (header) | 47.2% -> 47.2% | 50.0% -> 50.0% | 36.8% -> 36.8% | 70.6% -> 70.6% | 3/3 -> 3/4 | 0/1 -> 0/1 |

**Cost:**
- One right entry on the four sets lost its patient: devb-sc17, where "Let me check the equipment bag" was heard as "Let me check the good man back".
- An order and its confirmation for the new person no longer merge, because both are Unassigned. The second one stands alone with `possible_duplicate` (N2).

**Known holes:**
- After patient one is named again, a return to the passenger with only a pronoun ("She needs morphine") is carried over to patient 1 **with no warning**.
- "Patient one, short of breath, her husband has collapsed" in one sentence is read as a description of patient one.
- A noun that is not in the list ("the security guard"), or one the recogniser garbles, is not seen.
- In the other direction, "His father had a heart attack at fifty" is a needless cue.

### New dev scenes

Committed before the fix, with the result of the old build (`6cc34cb`). Speech synthesis is not deterministic, so the audio hashes are in `results/r21/audio.csv`.

| Scene | Who is described | From the description to the first treatment | Wrong patient before (silent) | After |
|---|---|---|---|---|
| N1_the_passenger (the reproduction) | the passenger | 4.5 s | 1 (1) | 0 |
| N2_the_driver | the driver | 10.0 s | 1 (1) | 0 |
| N3_the_other_one | the other one | 3.3 s | 2 (1) | 0 |
| N4_her_husband | her husband | 4.1 s | 1 (1) | 0 |
| N5_the_child | the child | 2.4 s | 1 (1) | 0 |
| N6_named_again | an old man, then "Patient one" again | 6.0 s | 1 (1) | 0 |
| N7_said_with_the_drug | a woman; another passenger | same sentence | 3 (2) | 0 |
| N8_the_other_one_again | the other one | 2.0 s | 0: "Patient one" was misheard, so nothing could be carried over | 0 |
| N9_no_article | "Passenger is unconscious" | 4.8 s | 1 (1) | 0 |
| K1 to K4 (controls) | a wife who speaks, the crew's driver, patient one described again, a mother who speaks | | 0 | 0, and no patient lost |

## Part C: never guess a drug

**Cause: our sound match.** It was not the recogniser, and not the prompt. The raw ASR text in blind v2 C4 is right both times:

> "Injection, **tramadol** 50 mg, IV slow."
> "**Tramadol** 50, IV in."

Tramadol is not in the lexicon. Its spelling is 80% like "toradol", a brand name of ketorolac, so the spelling match (threshold 88) refused it. Then the sound match compared the consonants, `trmdl` with `trdl`, found 89% (threshold 84) and accepted it.

**The change:** in a hands-free session, a word that only sounds like a lexicon drug must also pass the existing spelling threshold of 88. If it does not, it is recorded as heard with `drug_not_in_lexicon`.

| On the four sets | dev-A | dev-B | blind v1 | blind v2 | All |
|---|---|---|---|---|---|
| Correct matches lost, the entry now has the heard word | 6 | 5 | 1 | 2 | 14 |
| Correct matches lost, a repeat that used to merge and now stands alone | 5 | 1 | 0 | 0 | 6 |
| Wrong guesses removed | 1 | 3 | 1 | 3 | 8 |

- **Lost:** metazolam (midazolam) and morphing (morphine, spelling 87.5 against 88) are the most common.
- **Removed:** tramadol twice and "Control" in radio talk twice (all four were ketorolac), Furospide (was midazolam), "dies upon" for diazepam (was aspirin), "at vision" (was lorazepam), "rungs" (was ringer lactate). The last two and "Control" are still false entries, now under the heard words.

## Part D: dose out of range

Six new scenes with about ten times the usual dose, each with an ordinary dose beside it. The dose was heard and recorded as spoken in all six, and no ordinary dose got a range warning.

| Scene | Said | Read | Warned before the change | After |
|---|---|---|---|---|
| D1 | ondansetron 40 mg IV | 40 mg IV | yes, `dose_out_of_range` | yes |
| D2 | morphine 50 mg IV | 50 mg, route lost | yes, `dose_out_of_range` | yes |
| **D3** | adrenaline 5 mg IM | 5 mg, route lost ("light and") | **no** | yes, `dose_out_of_range` |
| D4 | fentanyl 1000 mcg IN | 1000 mcg IN | yes, `dose_out_of_range` | yes |
| D5 | naloxone 20 mg, no route said | 20 mg | yes, `dose_out_of_range` | yes |
| D6 | adrenaline 10 mg IV | 10 mg IV | yes, but as `possible_mg_mcg_confusion` | the same |

**D3 was missed, so there is one change.** With no route heard, the dose was compared with every route, and 5 mg is right for nebulised adrenaline. Now an inhaled range does not vouch for a drug that is also injected. Adrenaline is the only such drug in the table. No limit was changed, and nothing changed on the four sets.

## Part E

**No dev recordings.** There is no S01, S02 or S03 dev recording on this machine, so the real-speech baseline was not run. No real-microphone test was run in this round.

## Tests and files

Full suite: 816 passed, 12 xfailed (round 20: 760 passed, 12 xfailed). New: `tests/test_new_person.py`, `tests/test_never_guess.py`, `tests/test_range_no_route.py`, and one case in `tests/test_one_patient.py`.

| Commit | What |
|---|---|
| `b4df2b8` | Part A |
| `6cc34cb` | Part B scenes and the "before" numbers |
| `099190d` | Part B change |
| `d0254cb` | Part D scenes |
| `030fc4f` | Part C change |
| `17ad09f` | Part D change |

System files changed: `jatayu/session/people.py` (new), `jatayu/session/attribution.py`, `jatayu/session/engine.py`, `jatayu/session/policy.py`, `jatayu/extract/rules.py`, `jatayu/api.py`, `jatayu/validate.py`. Nothing in `web/`.

`git diff --stat 16a5e51 HEAD -- eval/` (new files only):

```
 eval/r21.py                 | 135 +++++++++++++++++++++++++++++
 eval/r21_drugs.py           |  59 +++++++++++++
 eval/r21_why_c1.py          |  58 +++++++++++++
 eval/scenes_newperson.yaml  | 206 ++++++++++++++++++++++++++++++++++++++++++++
 eval/scenes_outofrange.yaml |  84 ++++++++++++++++++
 5 files changed, 542 insertions(+)
```
