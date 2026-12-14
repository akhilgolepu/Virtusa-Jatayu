# Scribe108: team handoff (updated 14 December 2026, after round 26: vitals, injuries and handover)

For the two teammates joining the build. Read this first, then `README.md` and `DECISIONS.md` in the repository.

> **What changed on 4 December:** the project moved to **Scribe108 v2, hands-free incident mode**. The plan is
> `Scribe108 v2 hands-free incident mode, plan.docx` in this bundle. Section 3 has the phases, section 7 the next
> steps. The old Field-to-Record Stage 3 list (S1-S8) is replaced by phases 0-7.

> **Where we are (6 December):** rounds 15 and 16 are built. The evaluator accepted their **mechanics** (gate, session
> engine, review screen, outputs) and did **not** accept their **quality** (wrong patients, false entries, route, merging).
> **Round 17** fixed those on dev data only; the packet is `results/packets/round17/README.md`. Result on synthetic
> scenes: silent wrong-patient entries 5 -> 0 (dev-A) and 6 -> 0 (held-out dev-B), false entries per chatter-minute
> 3.2 -> 0.2 and 4.0 -> 0.4, route accuracy 53% -> 71% and 67% -> 77%, repeated orders merged 28% -> 72% and 52% -> 74%.
> The wrong patients are flagged, not gone (patient recall is still about 60%, and only 20-27% of "patient assumed"
> flags are really wrong). **Not done:** the real-speech baseline (no dev recordings yet), a test with a real
> microphone, and Edge. These are synthetic numbers, not headlines.

> **Round 18 (6 December): the evaluator's blind scenes, first run.** 9 scenes, 32 truth entries, synthetic voices, current
> build, no tuning. 28 found, 23 correct, 9 false entries, 4 missed (IV access, recovery position, defibrillation,
> tourniquet), 0 wrong routes, 13 of 17 order-and-confirmation pairs merged, no false merge. **Silent dangerous errors:
> 0 on dev-A, 1 on dev-B (a hydrocortisone dose), 0 on blind v1,** but every entry on blind v1 carries a flag (flag
> precision 13-26%), so the flags do not help the reviewer choose. The blind set is now a dev set. A long-recording
> importer exists (`python -m eval.import_recording`), tested on a 106 s synthetic file only. Packet:
> `results/packets/round18/`. No real microphone, no real dev recordings yet.

> **Round 19 (6 December): fixes, each measured on dev-A, dev-B and blind v1.** The review screen now shows an **info label**
> on every entry (how the patient was found, the intent, what was not stated) and a **warning** only on entries that need a
> look. Flagged entries per 10 fell from 9.2, 8.9 and 10 to 7.6, 7.1 and 7.5 (the target of 5 is not met), and silent dangerous
> errors are 0 on all three sets. Procedures found: 14 -> 19 of 28, 19 -> 20 of 26, 3 -> 6 of 7, for a small loss in drug
> recall. The fixes were chosen on these sets, so the numbers are optimistic. Wrong patients are still warned about, not
> prevented. Packet: `results/packets/round19/`. Still no real microphone test and no real dev recordings.
>
> **Round 20 (7 December): the evaluator's second blind set, first run, then fewer warnings.** Blind v2: 10 scenes, 29 truth
> entries, synthetic voices that no earlier set used, build `1a70947`. **0 silent dangerous errors (4 with a warning), 24 of 29
> entries found, 14 fully correct, 8.06 warned entries per 10.** It is a dev set now. Then, on all four sets: an unassigned
> patient and unsure words are information and no longer warnings (7.47 to 5.92 warned per 10 over the four sets, still 0
> silent); one press confirms the patient of every carried-over entry when the session has exactly one patient; every entry
> plays its own audio with 1 s either side (checked in a headless browser only). **Known hole, not fixed:** a second person
> who is only described ("the passenger") a few seconds after "patient one" is recorded as patient 1 with no warning. Also
> open: tramadol is read as ketorolac (with a warning). Details: `results/packets/round20/README.md`.
>
> **Round 21 (7 December): the two open items of round 20.** All four sets are dev sets now, so these are dev numbers. (1) A newly
> described person ("the passenger", "her husband", "the other one") ends carry-over: later entries are Unassigned until a patient
> is named. On 9 new scenes silent wrong patients went from 9 to 0, and one right entry on the four sets lost its patient. Still open:
> after "patient one" is said again, "she needs morphine" meant for the passenger goes on patient 1 with no warning. (2) In hands-free
> sessions a drug that only sounds like one in the list is recorded as heard, never as the nearest drug. It removes 8 wrong guesses
> and loses 20 right ones. The one-utterance screen still proposes the nearest drug, with a tick, because the rule there would
> take Piper dev F1 from 0.646 to 0.597. (3) A ten times dose of adrenaline with the route misheard is now warned about. Silent dangerous
> errors are 0 on all four sets. No real microphone test and no real dev recordings. Packet: `results/packets/round21/README.md`.
>
> **Round 22 (8 December): the last feature round. The build is frozen at the tag `freeze-r22`.** Later rounds only fix bugs, run recordings
> and prepare the demo. Dev numbers, synthetic voices. (1) A drug that only sounds like one in the list needs 82% spelling similarity, not
> 88%: 37 of 43 correct matches are kept (19 before), still with no wrong guess. (2) For a drug that is not in the list, the review card asks
> "Did you mean X?". One tap takes it, and it is logged and counted as an accepted suggestion. **Listen before tapping: for tramadol it offers
> ketorolac, which is wrong.** (3) The single-utterance screen marks weak matches. (4) "She needs morphine" after "patient one" is said again is now
> Unassigned. **Known limit (scene R2):** if no word points to the passenger ("Ondansetron four milligrams IV given"), the drug still goes on
> patient 1 with no warning. That is the one silent dangerous error on the dev scenes. All limits: `docs/KNOWN_LIMITS.md`. No real microphone
> test and no real dev recordings. Packet: `results/packets/round22/README.md`.
>
> **Round 23 (8 December): the demo and the evidence.** `docs/DEMO_SCRIPT.md` is a 3-minute demo for three people with the exact words to say.
> It ran 5 of 5 times from a cold start with no network and a forced kill in the middle, **with synthetic voices in a headless browser. Nobody has
> done it with a real microphone yet: that is the next thing to do.** Expect misheard lines: only 11 of 30 synthetic voice pairs were
> understood completely, and the script says what to do then. `docs/RESULTS.md` has all results on one page; quote only its first
> table. On the review card, an unknown drug now shows the heard word with a small "sounds like X" chip. Three bugs were fixed: an unknown drug before
> a comma was dropped, the mic check called normal speech "too loud", and the review screen could miss the last drug. When S01 to S03 have
> recorded, run `python -m scripts.run_real_baseline`. Packet: `results/packets/round23/README.md`.
>
> **Round 24 (8 December): bug fixes and a new demo line.** (1) Two equal doses are no longer joined if a second dose was spoken of ("another",
> "again", "second", "repeat", "more") or if a patient's name was misheard between them. Both are kept, the later one with the warning "possible
> duplicate". (2) "GTN spray 400 micrograms" is no longer recorded as a drug called "spray". (3) Line 3 of the demo is now "GTN spray, four hundred
> micrograms, under the tongue." **Use the new `docs/DEMO_SCRIPT.md`.** It has a new step: play every number before you confirm, because a misheard
> number can have no warning (aspirin 300 read as 200). With synthetic voices the new line is understood less often than the old one (10 of 30 pairs
> against 18 of 30), so rehearse it. Still no real microphone test and no dev recordings. Packet: `results/packets/round24/README.md`.
>
> **Round 25 (8 December): the demo says Nitrostat again.** Line 3 is "We gave patient one Nitrostat, four hundred micrograms, under the tongue.", **not
> the GTN line of round 24.** The step that plays every number before confirming stays. No app code changed. 4 of 5 dry runs passed every step; in one
> the route of morphine was misheard and had to be entered by hand. Practise that too. Packet: `results/packets/round25/README.md`.
>
> **Round 26 (14 December): vitals, injuries and the ATMIST handover.** The app now reads heart rate, blood pressure, resp rate, SpO2, temperature,
> glucose, GCS and pain score, and age, sex, complaint, mechanism and injuries, each with patient, time and words. They are never entries and stay
> unconfirmed until the reviewer confirms them. Each patient has a read-only handover (screen, JSON, PDF); Treatment lists confirmed entries only.
> **A misheard number in a vital can be wrong with no warning** (4 of 51 on the dev scenes), so play it. The demo has one more line (patient two's
> pressure and sats) and a handover step: 5 of 5 dry runs passed. Drug numbers did not change on any set. The work now runs on the conda env `ml`.
> Packet: `results/packets/round26/README.md`.

## 1. What the project is

Scribe108 is an offline voice scribe for ambulance notes, with drugs, doses, routes, times and procedures.

**Version 1 (built):** the responder taps record and says one entry, such as "gave 0.3 mg adrenaline IM two minutes
ago". On the laptop, with no network, the app:
1. transcribes it (faster-whisper small.en, on the GPU or the CPU);
2. extracts the values with a rules-first clinical NER (lexicon and patterns);
3. checks the dose against a cited adult range;
4. shows each value with the words it came from, reads the entry back and asks for confirmation;
5. writes a FHIR-lite record and a PDF, and appends every step to a hash-chained audit log.

**Version 2 (now being built): hands-free incident mode.** A crew treating several patients cannot tap, speak and
confirm one entry at a time. In v2:
- **Capture:** one press of Start at the scene and one press of End at the hospital. The device records everything in
  between.
- **Background processing:** it cuts the recording into spoken segments, transcribes them on a queue, and extracts
  entries with the same rules.
- **Patients:** it files each entry under a patient by what the crew says ("patient two").
- **Review afterwards:** the crew reviews one timeline per patient, flagged items first, with the audio beside each
  entry.
- **Nothing is guessed:** an unclear patient, intent or time is flagged for review, never filled in silently.

It is a decision-support demo, not a clinical device. The Python package is still called `jatayu`.

## 2. How the work is run

- **The evaluator:** an outside evaluator sets each round and never runs code. For each round we send an evidence
  packet:
  - the commit hash;
  - the result files the scripts wrote;
  - the test output;
  - a demo script;
  - the known limits;
  - a list of changes nobody asked for.

  Packets are in `results/packets/roundN/`.
- **Numbers:** only numbers that a script wrote into `results/` count. Every number carries a label for what it was
  measured on: **DEV (Piper)**, **DEV (real)** or **DEV (synthetic scenes)**. Nothing measured in these rounds is a
  headline.
- **`DECISIONS.md`** records every decision with its reason. Add to it when you decide something.

## 3. The v2 plan: eight phases, each with a gate

| Phase | What it covers | Gate: done when | State |
|---|---|---|---|
| 0 Lock the foundation | The real-speech baseline on single sentences; the required-field confirm gate | Baseline reviewed; gate enforced and tested | Round 15: gate built and accepted. **Baseline still waits for real dev recordings** (none imported). |
| 1 Capture and segmentation | Incident session; 30 s chunks hashed into the chain; voice detection; speech-to-text queue | A 60-minute synthetic session: no audio lost, resumes after a crash, keeps up with real time | Round 16, milestone 1: mechanics accepted. Round 17 reworked entry creation (drug alone makes no entry) and routes. |
| 2 Timeline entries | Entries from segments, timed by the recording clock, linked to audio and source words | Time error and false entries per minute reported on dev scenes | Round 16, milestone 1 |
| 3 Patients and intent | Patient tags, carry-over, the Unassigned list, merging repeated orders, ordered vs given | Wrong-patient entries counted; unassigned entries never assigned automatically (tested) | Round 16 milestone 2: mechanics accepted, quality not. Round 17: every carried-over patient is flagged and must be confirmed; merge 72-74%. |
| 4 Review and outputs | Review screen, confirm gate, JSON and PDF per patient, "unconfirmed" labels, audio retention | A reviewer clears a full scene end to end | Round 16 milestone 2; round 17 added manual add, the mentions list and a mic check. Needs a real person to try it. |
| 5 Scenes and honest evaluation | Dev scenes; mock scenes with real people; sealed scenes written by the evaluator; usability test | Mock scenes recorded; usability test run | Later |
| 6 Freeze and sealed run | Code freeze, the evaluator's release file, one sealed run, Wi-Fi-off proof | The result published as it comes out, good or bad | Later |
| 7 Package and story | Deck, architecture figure, speech, README, demo video, GitHub merge | Every number labelled by what it was measured on | Later |

**Paused or moved:**
- **Read-back human test:** paused. It becomes the usability test of the review screen in phase 5.
- **Code freeze and the sealed test:** moved to phase 6. The sealed test uses scenes written by the evaluator.
- **Deck, architecture figure and speech:** redone in phase 7, after the results.

## 4. Getting set up

```bash
git clone https://github.com/akhilgolepu/Virtusa-Jatayu.git
cd Virtusa-Jatayu
git checkout f2r-evidence          # all current work is here; main is older (merged only in phase 7)
```

1. **Python environment** (round 27). The conda env is named **`ml`** (Python 3.12). It was `anpr` until round 26.
   `requirements.lock` holds the exact versions of everything, recorded from the demo laptop:
   ```bash
   conda create -n ml python=3.12 && conda activate ml
   pip install --extra-index-url https://download.pytorch.org/whl/cu128 -r requirements.lock
   ```
   - torch is 2.11.0+cu128 (CUDA 12.8 runtime). Windows NVIDIA driver 621.47 or later; WSL has no Linux driver of its own.
   - `llama-cpp-python` is only for the optional LLM. It is built from source for the RTX 5060 (sm_120) with the CUDA 13.3
     toolkit in `/usr/local/cuda`:
     `CUDACXX=/usr/local/cuda/bin/nvcc CMAKE_ARGS="-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=120" pip install --no-binary llama-cpp-python llama-cpp-python==0.3.36`.
     Skip it without that GPU.
   - Every shell: `conda activate ml && source scripts/env.sh` (CUDA library path, and the tools below on PATH).
2. **Tools outside Python, one command:** `bash scripts/setup_tools.sh`.
   - It installs ffmpeg 9.1.0, node 24.22.3, Playwright 1.66.0 and its Chromium 1259 into `~/.local/share/jatayu-tools`, without sudo.
   - The versions are the `# tool:` lines of `requirements.lock`.
   - ffmpeg is needed by the recording-import tests. Chromium is only for the scripted dry runs.
3. **Models** (about 11 GB, needs internet once): `bash scripts/download_assets.sh`.
4. **Data:** unzip `scribe108-dev-data.zip` from this bundle at the repository root.
5. **Check:** run `python -m scripts.setup_check`. Every line must say PASS.
   - Without an NVIDIA GPU, run with `JATAYU_ASR_DEVICE=cpu JATAYU_ASR_COMPUTE=int8`. Speech is slower but still
     faster than real time (`results/r15-rtf/`).
6. **Run:** `export TZ=Asia/Kolkata && ./start_demo.sh`, then open `http://localhost:8000`.
   - The pre-flight now also checks that the tools and the key packages (torch and its CUDA, llama-cpp-python,
     faster-whisper, CTranslate2) match `requirements.lock`. It starts nothing if they do not.
7. **Tests:** `python -m pytest -q`. All should pass; the xfails are expected.
8. **Pushing:** the GitHub CLI is not installed in WSL, so the HTTPS remote cannot log in from there. Push over SSH with
   your key, without changing the remote: `git push git@github.com:akhilgolepu/Virtusa-Jatayu.git f2r-evidence`.
   Then `git fetch git@github.com:akhilgolepu/Virtusa-Jatayu.git f2r-evidence:refs/remotes/origin/f2r-evidence` keeps
   `origin/f2r-evidence` up to date.

## 5. Rules everyone follows

These come from the evaluator. Breaking one can cost a gate.

1. **Rules mode stays the default.** Do not change the extractor, lexicon, validators, thresholds, speech settings or
   drug-name prompt unless a round authorises it.
2. **Sealed means sealed.** Nobody reads, listens to, transcribes or runs the pipeline on any **test** clip or
   **sealed** scene. Work on **dev** only. Test and dev speakers are always different people.
3. **Nothing is guessed silently.** An unclear patient, intent or time is flagged, never filled in.
4. **No audio in git, and nothing under `data/`.** No personal planning documents either.
5. **Never create `eval/real_test_release.json` and never run `eval/real_test.py`.** Both belong to the evaluator.
6. **Git:**
   - Push to `f2r-evidence` only. No merge to `main` until the evaluator clears it.
   - No force pushes, no history rewrites.
   - Work on your own branch and hand it to Akhil.
7. **Real voice recordings stay on Akhil's laptop.** The consent screen promised it.
8. **No scope creep.** Build what the round asks for, and list anything extra in the packet.

## 6. What is in this bundle

| Item | What it is |
|---|---|
| `TEAM_HANDOFF.md` | This file. |
| `Scribe108 v2 hands-free incident mode, plan.docx` | **The current plan** (4 December). |
| `Field-to-Record ... .docx` | The earlier plan: milestones M1-M5 and the evaluator's way of working. Its Stage 3 is replaced by v2. |
| `imp_docs/` | The Virtusa programme documents. |
| `background/2026-10-31-...-design.md` | The original design spec, now mostly history. |
| `scribe108-dev-data.zip` | Synthetic train and dev data with its audio. Unzip it at the repository root. |

**Left out on purpose:**
- the sealed test sets and real voice recordings;
- invite links;
- Akhil's audit database;
- the models, because `download_assets.sh` fetches them.

## 7. Next steps, in order

1. **Round 15 (phase 0):** the confirm gate, RTF, Wi-Fi-off proof are done (mechanics accepted). **Still waiting:** real
   dev recordings. Once they exist: import them, run `python -m eval.real_wer`, and re-score route accuracy on them.
   Do not tune on those numbers before the evaluator reviews them.
2. **Rounds 16-22 (phases 1-4):** built and frozen (`freeze-r22`); quality not yet accepted. Results: `results/packets/round17/` to `round23/`.
   **Waiting on the evaluator's verdict on round 23.** No new features: bug fixes, recordings and the demo only. Open limits, each with its
   scene: `docs/KNOWN_LIMITS.md`. The 139 procedure synonyms we wrote still need a clinician to check them.
3. **Real microphone test:** rehearse `docs/DEMO_SCRIPT.md` on the demo laptop, and follow `results/packets/round17/mic_checklist.md` in Chrome and Edge on a real device and
   fill in the log. No real-microphone result exists yet.
4. **Phase 5:** mock scenes recorded by real people (team and friends, different from the dev speakers), using the
   remote-collection server. The usability test of the review screen.
5. **Phases 6-7:** the evaluator's sealed scenes run once, then the deck, video and README.

**Good first tasks for teammates:**
- **Recording:** you can't record dev sentences or dev scenes if you will also read mock or sealed material. Ask
  Akhil which role you have before recording anything.
- **Mock-scene scripts** (phase 5): realistic two- and three-patient scenes, with Akhil.
- **A fresh-clone run on your machine.** Write down every step that fails.
- **Reviewing the review screen** once round 16 has a first version: is it usable with gloves, at a glance?

Talk to Akhil before starting any of these, so two people do not build the same thing.
