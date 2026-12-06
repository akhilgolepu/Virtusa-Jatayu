# Round 17 packet: hands-free extraction and attribution, on dev data only

Written 2026-12-06. Branch `f2r-evidence`. Every number is **DEV-A synthetic** (24 scenes, seed 16, the set the fixes were tuned on) or **DEV-B synthetic** (24 new scenes, seed 17, new wording, held out). Synthetic Piper voices, ESC-50 fold 4 noise at 20/10/5 dB. **No headline. No real speech, no real microphone, no sealed data was used.** Full tables, per-field precision/recall and per-scene tables (denominators included): `results_tables.md`. Per-scene CSVs: `results/r17-scenes/{devA_before,devA_after,devB_first,devB_after}/per_scene.csv`.

## How the held-out rule was kept

| Step | What | Commit |
|---|---|---|
| 1 | dev-B generated (24 scenes, 83.7 min, 164 gold entries, 1/2/3 patients 8/8/8, siren/engine 12/12, SNR 5/10/20 x8) | `a517b43` |
| 2 | **Unchanged round-16 system scored on dev-B and frozen** ("dev-B first run", `interim_01_devB_first_run.md`, sha256 in it) | `a517b43` (jatayu/ untouched) |
| 3 | All fixes tuned on dev-A only (dev-B per-entry detail was not read) | `d444bf6`, `f6b7aac`, ... |
| 4 | dev-A before (round-16 code, new scorer) and dev-A after | `9d872f4`, `dfa190f` |
| 5 | **dev-B scored once after the fixes** | `b7fb2a1` |

The recogniser's output is cached (git-ignored) so the "after" runs change only the rules, not recogniser variation. The dev-A "before" metrics file carries the label `a517b43-dirty` because the scorer was uncommitted then; `jatayu/` was the unchanged round-16 code, and the run reproduces the round-16 numbers (39 wrong-patient, 5 silent, 28.1% merged).

## Before / after (headline-free)

| Measure | dev-A before | dev-A after | **dev-B first run** | **dev-B after** |
|---|---|---|---|---|
| Entry recall | 83.0% | 81.9% | 82.3% | 81.7% |
| Entry precision | 60.9% | 81.9% | 62.8% | 78.8% |
| False entries per chatter-minute | 3.19 | 0.17 | 3.96 | 0.43 |
| Wrong-patient records | 39 | 32 | 21 | 14 |
| ...flagged / **silent** | 34 / **5** | 32 / **0** | 15 / **6** | 14 / **0** |
| Route accuracy (matched meds) | 52.8% | 71.4% | 67.2% | 77.4% |
| Repeats merged (merge recall) | 28.1% (16/57) | 71.9% (41/57) | 52.2% (24/46) | 73.9% (34/46) |
| Merge precision | 95.8% | 98.0% | 100% | 100% |
| False merges | 1 | 1 | 0 | 0 |
| Flag precision, `patient_assumed` | n/a | 27.2% (22 of 81) | n/a | 20.3% (12 of 59) |
| Flag precision, any flag | 69.2% | 47.1% | 49.0% | 42.2% |
| Error rate in matched entries with no flag | 33.3% | 12.5% | 35.5% | 16.7% |
| Intent accuracy | 56.4% | 66.2% | 56.3% | 62.7% |

Read honestly:
- **Silent wrong-patient is 0 on both sets**, but only because every carry-over entry is now flagged. The wrong patients did not go away: 32 (dev-A) and 14 (dev-B) are still wrong, now visible. Entry-level patient precision is 70.4% (dev-A) and 76.6% (dev-B), recall 60.6% / 57.9%.
- **The flag is a blunt tool.** Only 27% (dev-A) and 20% (dev-B) of "patient assumed" entries are really wrong, so the reviewer confirms roughly three to four right ones for each wrong one. More than half of matched entries carry some flag. This is flag fatigue and it is the main cost of the 0-silent target.
- **Recall did not improve** (about 82%). The entry gate costs a few real orders (below). Precision improved because mentions and unmerged repeats no longer count as entries.
- Dose accuracy barely moved (97.1% / 92.2%); route is the field that moved.
- dev-B improved less than dev-A on route (+10 vs +19 points) and intent, as expected for tuned vs held-out. dev-B merge recall (73.9%) ended close to dev-A (71.9%).

## 1. The 5 silent wrong-patient entries (dev-A, round-16 system)

All five had basis `carry_over` and no flag. All now carry `patient_assumed`.

| Scene / gold | Entry | Cause |
|---|---|---|
| dev-sc03 G4 | naloxone | Crew turned to patient 1 **without naming them**; the entry was carried over from patient 2 (silent switch) |
| dev-sc04 G3 | aspirin, second dose | The tag "patient three" was misheard as "Patient treatise ..." and not recognised as an unreadable tag; carried from an earlier patient |
| dev-sc11 G5 | morphine | Silent switch to patient 3 after "Patient two, CPR started" |
| dev-sc15 G4 | salbutamol | Closed-loop repeat after "Patient one is complaining..." named another patient in between; first line "Patient treat" garbled; carried patient 1 |
| dev-sc24 G15 | CPR | "Patient read, start CPR" is "patient three" misheard |

On dev-B first run: 6 silent, all `carry_over` (list in `results/r17-scenes/devB_first/silent_wrong_patient.json`). dev-B after: 0.

Fixes: every carry-over entry is flagged `patient_assumed` with confidence = max(0, 1 - gap/window) and the reviewer must pick the patient (quick pick) before confirming, unless the patient is named in the same segment. Staleness: a pause over `pause_s` (default 30 s, a setting) since the last tag makes later entries Unassigned. Unreadable tags still stop carry-over. "Patient II / III" are read.
Not fixed: a silent switch or a misheard tag still gives the wrong patient. It is now flagged, not prevented.

## 2. Entry creation

A drug alone makes no entry. A medication needs a dose, a route or an action word (give, gave, given, administered, pushed, drawing up...) in the same sentence. Others go to a **mentions list** (flag `mention_only`), kept separate from the log. Precision 60.9% -> 81.9% (dev-A), 62.8% -> 78.8% (dev-B); recall 83.0% -> 81.9% and 82.3% -> 81.7%. Mentions: dev-A 43 (8 on a real but garbled order, 34 on distractors, 1 other); dev-B 36 (3 on a real order, 20 distractors, 13 other chatter). So 11 real orders were demoted to the list, where the reviewer can promote them. Per-field precision/recall before and after: `results_tables.md`.

## 3. Route

Spoken and recogniser spellings of IV, IM, IO, IN, PO, SL, ET are read by an adapter before the rules extractor ("eye vee", "I V", "ivy", "high-V", "eye em", "I am" after a dose, "intra venous", "nebulize"...). Words are read as a route only straight after a dose unit; ordinary uses ("already given", "I am giving") are not read. The original words are kept as the field's evidence. Route is **never taken from the drug**. A `route_uncertain` flag is set for sound-alike variants and for plain IN (IM/IN confusable). Accuracy among matched meds: dev-A 52.8% -> 71.4%, dev-B 67.2% -> 77.4%. **Real dev clips: none exist yet, so no real-speech route number.** `route_uncertain` flag precision on dev-A (iteration run before plain IM was un-flagged): 31 right, 1 wrong, 8 unmatched; low and not re-measured with the final rule.

## 4. Merge: why only 28% merged

On dev-A before (46 repeats left as a second entry of 57 read): **route differs because one copy did not read the route 25**; patient differs 5; same order but a patient named in between or over 20 s 5; dose/unit/route combinations 11. Fix inside the precedence rule: the key includes the patient; an unread field no longer contradicts, provided dose or route positively agrees; a conflict keeps both with "possible duplicate"; never across patients; a newly named patient in between prevents the merge. After: 41 of 57 (dev-A), 34 of 46 (dev-B). Remaining dev-A causes: patient differs 4, patient named in between or over 20 s 5, route not read 3, dose+route 2, other 4. Merge precision 98.0% / 100%; one false merge on dev-A (before and after).

## 5-6. Manual add and start-screen reminder

Review has **Add entry** (patient, drug, dose, unit, route, time linked to audio position; only after End). It is appended to the hash chain as a `draft` row with `reviewer_added`, labelled "ADDED BY REVIEWER", counted separately in the view, bundle (`urn:jatayu:origin` tags) and PDF, and confirmed like any entry. Mentions can be promoted the same way. The start screen shows: "Say the patient, the drug, the dose, the route, and 'given'."

## 7. Microphone readiness (see `mic_checklist.md`)

Built: device picker, live level meter, 5 s test recording played back and discarded, messages for permission denied / no device / device lost mid-session (the session is marked interrupted), AudioWorklet capture with a streaming windowed-sinc resampler when the browser refuses a 16 kHz context. Resampler unit test: 19 checks pass at 44.1, 48, 32, 22.05 and 16 kHz (`npm run test:resample`). Browser pre-flight in headless **Chromium** with a fake capture device: `results/r17-mic/browser_preflight.json` and screenshots. **Not observed:** any real microphone, Edge (not installed here), real permission denial, unplugging a device; those were simulated with the DOMException names and are labelled so. The checklist and log template are for the team to run and fill in.

## 8. Scene scripts

Six dev-B scenes exported as read-aloud scripts (roles, lines, clock times, silences and talking-over cues, noise note) with ground truth in separate `.truth.json`: `scene_scripts/devb-sc{01,09,11,12,16,24}.txt`.

## 9. Round-15 leftover: real-speech baseline

**Not done, and cannot be.** `data/real` has test clips only; no S01-S03 recordings with split=dev have been imported. Nothing was tuned on real speech. The remote collection and tunnel were not reopened.

## 10. Handoff

`out/handoff/TEAM_HANDOFF.md` (git-ignored, local) updated with rounds 15-17 and the evaluator verdicts (mechanics of 15 and 16 accepted, quality not).

## 11. Tests

Full suite: **622 passed, 12 xfailed** (`pytest -q`, 102 s). New: `tests/test_round17.py`. Two old-behaviour tests were updated on purpose (merge rule; confirming a carried-over entry now needs the patient confirmed first). The 12 expected failures are all `tests/test_offtemplate.py::test_offtemplate_rules`, extractor gaps unchanged since before round 17:

| Case | Why |
|---|---|
| ot-m1-02 | "mg per kg" is not modelled |
| ot-m1-05 | a dose placed before a second drug attaches to the first |
| ot-neg-06 | an abandoned intent has no negation cue |
| ot-neg-07 | negation cues are searched only before the drug |
| ot-cor-02 | route corrections are not handled |
| ot-cor-05 | route corrections are not handled |
| ot-hi-02 | Hindi "muh se" is not a route |
| ot-hi-03 | Hindi relative times are not parsed |
| ot-hi-04 | Hindi number "ek" is not read |
| ot-hi-06 | "nahi" / "allergic" after the drug is not a negation |
| ot-fil-05 | the filler "at like 10 32" stops the time parser |
| ot-tim-03 | "chewed" is not a PO synonym |

## Changed files (round 17, `8381f70..HEAD`)

- System: `jatayu/session/{attribution,engine,routes(new),view,router,outputs}.py`, `jatayu/api.py`
- Web: `web/src/session/{mic(new),resample(new),capture,api}.ts`, `web/src/screens/{Session,Review}.tsx`, `web/src/app.css`, `web/test/resample.test.mjs`, built bundle `jatayu/web/dist`
- Evaluation: `datagen/{scenes,scene_scripts(new)}.py`, `eval/{scenes,r17_report(new)}.py`
- Tests: `tests/{test_round17(new),test_session_rules,test_session_engine}.py`
- Results: `results/r17-scenes/*`, `results/r17-mic/*`, `results/packets/round17/*`

## Limits

Tuned on dev-A; dev-B is the only held-out check and it was run once after. Both are synthetic Piper voices with a fixed noise set, so none of this predicts real speech. dev-B "after" used the cached recogniser output of its first run. Patient recall stays near 60%: wrong patients are flagged, not removed. Flag precision is low. The gate demoted 11 garbled real orders to the mentions list. No real microphone, Edge, or real-speech result exists.
