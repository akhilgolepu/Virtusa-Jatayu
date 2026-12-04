# Hands-free mode on dev scenes: **DEV (synthetic scenes)**, not a headline

24 scripted scenes (81.0 min), Piper voices, ESC-50 fold 4 siren and engine noise at 20/10/5 dB, seed 16. ASR faster-whisper small.en on cuda, rules extractor, no setting changed. Commit `89c002c`.

## Entries

| Measure | Value |
|---|---|
| Gold entries / predicted / matched | 188 / 256 / 156 |
| Recall | 83.0% |
| Precision (an unmerged repeat counts as false) | 60.9% |
| Precision with unmerged repeats set aside | 74.3% |
| Dose / unit / route correct (matched medications) | 95.8% / 88.7% / 52.8% |

Extra entries, by what was being said. “Confirmable as they stand” means no missing field, patient, intent or high flag stands between the entry and Confirm:

| Source | Entries | Confirmable as they stand |
|---|---|---|
| a repeat that did not merge | 46 | 0 |
| a drug named but not given | 34 | 0 |
| a clinical line misread | 17 | 0 |
| other chatter | 3 | 0 |

False entries per minute of chatter (chatter and distractor lines, 11.6 min): **3.19**.

## Attribution

| Basis the system used | Right patient | Wrong patient | Left unassigned |
|---|---|---|---|
| explicit | 54 | 1 | 0 |
| carry-over | 60 | 24 | 0 |
| unassigned | 0 | 0 | 17 |

| What the script did | Gold | Right | Wrong | Unassigned | Not read |
|---|---|---|---|---|---|
| patient named before the order | 73 | 45 | 8 | 2 | 18 |
| named after (“for patient two”) | 9 | 6 | 1 | 2 | 0 |
| not named, same patient as last named | 69 | 52 | 4 | 3 | 10 |
| crew switched patient without saying | 12 | 1 | 10 | 0 | 1 |
| nothing named for over 60 s | 11 | 0 | 0 | 9 | 2 |
| precedence case, first dose | 11 | 8 | 1 | 1 | 1 |
| precedence case, second dose | 3 | 2 | 1 | 0 | 0 |

**Wrong-patient records (dangerous): 39**, of which 5 carried no flag. This counts matched entries and extra copies of a real dose. An unflagged one shows only its basis (“carried over”) to the reviewer.

## Time, repeats and intent

| Time error | n | median s | p95 s |
|---|---|---|---|
| all matched | 156 | 0.14 | 12.0 |
| gold had no spoken time | 141 | 0.14 | 11.8 |
| gold had a spoken time (“five minutes ago”) | 15 | 0.15 | 299.9 |

Reading the tail: the matched entry of an unmerged repeat is the order, while the ground-truth time is the “given” line a few seconds later. A spoken “five minutes ago” that was not read leaves the recording clock, an error of 300 s; those entries carry only v1's low `time_not_stated` flag.

Closed-loop repeats: 16 of 57 became one entry (**28.1%**); false merges: 1. Where a second entry stayed, it differed from the first in: route 25, patient 5, same key outside window or patient between 5, dose unit 3, dose 2, unit route 2, dose route 1, patient route 1, patient unit route 1, unit 1.

| Gold intent → predicted | n |
|---|---|
| given → given | 58 |
| given → ordered | 25 |
| given → unclear | 41 |
| ordered → ordered | 11 |
| ordered → unclear | 2 |
| unclear → unclear | 19 |

Intent accuracy 56.4%; unclear (flagged) 43, wrong 25.

## 20 s merge against 60 s carry-over

Same drug and dose twice within 20 s with another patient named in between, as read by the system:

| Case | Kept and flagged | Kept, not flagged | Merged | Second line not read |
|---|---|---|---|---|
| really a second dose | 2 | 1 | 0 | 0 |
| really a repeat of the first | 7 | 1 | 0 | 0 |

None was merged across patients. The rule itself is tested on its own in `tests/test_session_rules.py`.

## By condition

Groups are small and mix scenes and voices, so differences between them are not evidence of an effect.

| Group | Scenes | Gold | Recall | Precision | Wrong patient | False/chatter min |
|---|---|---|---|---|---|---|
| noise engine | 12 | 116 | 83.6% | 58.4% | 30 | 3.08 |
| noise siren | 12 | 72 | 81.9% | 65.6% | 9 | 3.41 |
| patients 1 | 6 | 39 | 74.4% | 69.0% | 0 | 3.31 |
| patients 2 | 6 | 35 | 94.3% | 67.3% | 4 | 2.93 |
| patients 3 | 12 | 114 | 82.5% | 57.0% | 35 | 3.23 |
| snr 10 | 8 | 46 | 67.4% | 56.4% | 8 | 2.32 |
| snr 20 | 8 | 53 | 86.8% | 64.8% | 4 | 2.67 |
| snr 5 | 8 | 89 | 88.8% | 60.8% | 27 | 4.04 |
| speakers 2 | 8 | 41 | 75.6% | 58.5% | 7 | 2.92 |
| speakers 3 | 8 | 57 | 89.5% | 60.7% | 6 | 4.18 |
| speakers 4 | 8 | 90 | 82.2% | 62.2% | 26 | 2.54 |

## 60-minute session: speed, backlog, memory

Chunks fed as fast as processed; lag is what live capture would have seen, from each chunk's measured time.

| Device | RTF | RTF 1st/2nd half | Max lag s | Chunk p95 s | Beam switches | RSS MB | GPU MB (whole card) | Segments | Entries | Review view s | Chain |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cuda | 0.0403 | 0.0388 / 0.0418 | 2.34 | 1.74 | 0 | 1256 → 1293 (peak 1297) | 1074 | 506 | 172 | 0.03 | ok |
| cpu | 0.2197 | 0.2107 / 0.2286 | 14.86 | 10.26 | 0 | 723 → 807 (peak 1393) | — | 506 | 170 | 0.03 | ok |

## Crash recovery (SIGKILL), scene dev-sc04

Control, two uninterrupted runs: {'bounds_identical': True, 'transcripts_differing': 0, 'entries_identical': True}.

| Killed | Audio identical | Segment bounds identical | Transcripts differing | Entries | Duplicate segment | Chain |
|---|---|---|---|---|---|---|
| after segment 2 | yes | yes | 0 | 9/9 | no | ok |
| after segment 9 | yes | yes | 0 | 9/9 | no | ok |
| after segment 17 | yes | yes | 0 | 9/9 | no | ok |
| chunk 3 written, not yet logged | yes | yes | 0 | 9/9 | no | ok |

## What changed after the first scoring run

The first run led to two flag-only rules (an unreadable patient number stops carry-over; a same-drug near-repeat that cannot merge is flagged `possible_duplicate`) and one segmentation fix for recovery. No extractor, lexicon, validator, threshold or ASR setting changed. The scenes were not changed. These numbers are therefore tuned on dev and are optimistic for anything unseen.

| Run | Recall | Precision | Wrong patient | …unflagged | False/chatter min | Merge | Intent |
|---|---|---|---|---|---|---|---|
| first (`9a8adf8-dirty`) | 81.9% | 61.1% | 44 | 7 | 3.19 | 35.7% | 59.1% |
| final (`89c002c`) | 83.0% | 60.9% | 39 | 5 | 3.19 | 28.1% | 56.4% |

## Scenes

| Scene | s | Patients | Speakers | Noise | SNR | Gold | Matched | Predicted | Wrong patient |
|---|---|---|---|---|---|---|---|---|---|
| dev-sc01 | 133.7 | 1 | 2 | siren | 20 | 5 | 5 | 6 | 0 |
| dev-sc02 | 138.9 | 2 | 3 | engine | 20 | 6 | 6 | 9 | 0 |
| dev-sc03 | 150.7 | 3 | 4 | siren | 10 | 4 | 4 | 7 | 1 |
| dev-sc04 | 259.2 | 3 | 2 | engine | 10 | 8 | 3 | 9 | 2 |
| dev-sc05 | 142.5 | 1 | 3 | siren | 5 | 8 | 7 | 11 | 0 |
| dev-sc06 | 172.4 | 2 | 4 | engine | 5 | 9 | 9 | 14 | 2 |
| dev-sc07 | 232.2 | 3 | 2 | siren | 20 | 5 | 5 | 8 | 1 |
| dev-sc08 | 259.5 | 3 | 3 | engine | 20 | 10 | 9 | 15 | 0 |
| dev-sc09 | 156.7 | 1 | 4 | siren | 10 | 11 | 5 | 8 | 0 |
| dev-sc10 | 145.9 | 2 | 2 | engine | 10 | 3 | 3 | 5 | 1 |
| dev-sc11 | 139.9 | 3 | 3 | siren | 5 | 9 | 9 | 10 | 2 |
| dev-sc12 | 497.6 | 3 | 4 | engine | 5 | 22 | 20 | 33 | 6 |
| dev-sc13 | 151.8 | 1 | 2 | siren | 20 | 4 | 3 | 5 | 0 |
| dev-sc14 | 141.1 | 2 | 3 | engine | 20 | 4 | 2 | 4 | 0 |
| dev-sc15 | 155.0 | 3 | 4 | siren | 10 | 4 | 3 | 6 | 1 |
| dev-sc16 | 252.9 | 3 | 2 | engine | 10 | 4 | 2 | 8 | 0 |
| dev-sc17 | 221.0 | 1 | 3 | siren | 5 | 4 | 3 | 6 | 0 |
| dev-sc18 | 148.3 | 2 | 4 | engine | 5 | 8 | 8 | 11 | 0 |
| dev-sc19 | 152.0 | 3 | 2 | siren | 20 | 7 | 5 | 6 | 0 |
| dev-sc20 | 260.0 | 3 | 3 | engine | 20 | 12 | 11 | 18 | 0 |
| dev-sc21 | 136.2 | 1 | 4 | siren | 10 | 7 | 6 | 6 | 0 |
| dev-sc22 | 145.3 | 2 | 2 | engine | 10 | 5 | 5 | 6 | 0 |
| dev-sc23 | 147.9 | 3 | 3 | siren | 5 | 4 | 4 | 11 | 1 |
| dev-sc24 | 519.3 | 3 | 4 | engine | 5 | 25 | 19 | 34 | 8 |

Per-scene wrong-patient counts are matched entries only.
