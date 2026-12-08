# Real-speech baseline, test of the runner (`r23-real-runner-test`, commit `24846a7-dirty`)

**TEST OF THE RUNNER ON SYNTHETIC VOICES, not real speech.** Same prompts, same recogniser, same rules for both. Nothing was tuned. Not a headline number.

Import: S01: 0 new clips; S02: 0 new clips; S03: 0 new clips.

| | Clips | WER normalised / raw | Drug names heard | Entity F1 | Dangerous errors (wrong drug included) |
|---|---|---|---|---|---|
| Piper dev, same prompts | 60 | 0.432 / 0.652 (410 words) | 37 of 60 | 0.601 | 2 of 59 |
| **Synthetic stand-in, all** | 60 | 0.312 / 0.559 (410 words) | 35 of 60 | 0.751 | 1 of 59 |
| synthetic stand-in, accent in | 60 | 0.312 / 0.559 (410 words) | 35 of 60 | 0.751 | 1 of 59 |
| synthetic stand-in, device laptop (/record page) | 40 | 0.318 / 0.553 (280 words) | 23 of 40 | 0.726 | 1 of 40 |
| synthetic stand-in, device phone | 20 | 0.300 / 0.573 (130 words) | 12 of 20 | 0.800 | 0 of 19 |
| synthetic stand-in, noise fan | 10 | 0.240 / 0.481 (75 words) | 9 of 12 | 0.794 | 0 of 9 |
| synthetic stand-in, noise fast | 10 | 0.287 / 0.593 (80 words) | 9 of 13 | 0.805 | 0 of 10 |
| synthetic stand-in, noise mumbled | 10 | 0.510 / 0.673 (51 words) | 0 of 7 | 0.700 | 0 of 10 |
| synthetic stand-in, noise quiet | 10 | 0.343 / 0.592 (73 words) | 6 of 10 | 0.725 | 0 of 10 |
| synthetic stand-in, noise siren-playback | 10 | 0.297 / 0.543 (74 words) | 4 of 10 | 0.605 | 0 of 10 |
| synthetic stand-in, noise street | 10 | 0.246 / 0.491 (57 words) | 7 of 8 | 0.898 | 1 of 10 |
| synthetic stand-in, speaker S01 | 20 | 0.304 / 0.538 (138 words) | 12 of 20 | 0.719 | 0 of 20 |
| synthetic stand-in, speaker S02 | 20 | 0.331 / 0.568 (142 words) | 11 of 20 | 0.733 | 1 of 20 |
| synthetic stand-in, speaker S03 | 20 | 0.300 / 0.573 (130 words) | 12 of 20 | 0.800 | 0 of 19 |

| Field | Synthetic stand-in P / R / F1 (gold) | Piper P / R / F1 (gold) |
|---|---|---|
| drug | 0.940 / 0.783 / 0.855 (60) | 0.854 / 0.683 / 0.759 (60) |
| dose_value | 0.895 / 0.708 / 0.791 (48) | 0.697 / 0.479 / 0.568 (48) |
| dose_unit | 0.903 / 0.583 / 0.709 (48) | 0.692 / 0.375 / 0.486 (48) |
| route | 0.900 / 0.614 / 0.730 (44) | 0.792 / 0.432 / 0.559 (44) |
| time | 0.733 / 0.355 / 0.478 (31) | 0.833 / 0.323 / 0.465 (31) |
| procedure | 1.000 / 1.000 / 1.000 (5) | 1.000 / 0.800 / 0.889 (5) |

Entries with a wrong drug (synthetic stand-in): 3. Matched by sound and needing a tick: 0; another check to tick: 3; **nothing to tick: 0**.

Not stated (synthetic stand-in): drug 10 of 54, dose_value 1 of 39, dose_unit 8 of 39, route 7 of 37, time 9 of 23.

Latency, synthetic stand-in clips, decode to checked entries: median 0.2399 s, p95 0.3431 s (n = 60, cuda).

Piper dev entity F1 on all 480 saved transcripts: 0.6404 (0.6462 at freeze-r22, 0.6404 since the comma fix of round 23).

## The 15 worst prompts

| Clip | Fields lost | WER | Said | Heard |
|---|---|---|---|---|
| real-dev-S02-cdce3e85 | drug 1, dose_value 1, dose_unit 1, route 1, time 2 | 0.312 | pcm eight hundred mg i.v. right now then Naloxone zero point six milligram in the nose five mins ago | PCM-800MG-IV right now then naloxone 0.6 mg in the nose five minutes ago. |
| real-dev-S02-b12dc425 | drug 1, dose_value 1, dose_unit 1, route 1, time 1 | 0.429 | o2, one lpm, inhaled, ten minutes ago | Out to 1 LBM, inhaled 10 minutes ago. |
| real-dev-S02-e93eb726 | drug 1, dose_value 1, dose_unit 1, route 1, time 1 | 0.4 | Lorazepam one mgs given under the tongue a minute ago | Lorazepam1NGS given unto the tongue a minute ago. |
| real-dev-S01-51aaa24e | drug 1, dose_value 1, dose_unit 1, route 1, time 1 | 0.286 | medrol, 100 milligrams, iv, five mins ago | Maydol 100 milligrams, IV, five minutes ago. |
| real-dev-S03-3b610fbe | drug 1, dose_value 1, dose_unit 1, time 1 | 0.714 | ativan 1 milligram chadhaya at 10 12 | Add a van 1 milligram chat here at 10-12. |
| real-dev-S01-ab1eb745 | drug 1, dose_value 1, dose_unit 1, route 1 | 0.571 | five hundred cc Ringer lactate iv de diya | 500 cc vinger lactate, irididia. |
| real-dev-S03-089efa9b | drug 1, dose_value 1, dose_unit 1, route 1 | 0.5 | epipen 15 micrograms i.v. de diya | Epipin 15 micrograms, IV to dear. |
| real-dev-S01-6cdde169 | drug 1, dose_value 1, dose_unit 1, route 1 | 0.429 | 15 milligramme Ketorol into the vein chadhaya | 15 milligram ketoal into the vein chad hair. |
| real-dev-S01-d740be0d | drug 1, dose_value 1, dose_unit 1, route 1 | 0.375 | um 25 milligrams uh Ketalar up the nose | Arm 25 milligrams of keto up the nose. |
| real-dev-S03-4521bbd3 | drug 1, dose_value 1, dose_unit 1, route 1 | 0.167 | Epi 5, no, fifty mgs nebs | Happy 5, no 50 MGS nebs. |
| real-dev-S01-9c7ba8d5 | drug 1, dose_value 1, dose_unit 1 | 0.8 | on home Versed five mg | On-home West Fight MG. |
| real-dev-S02-3cbc48cb | drug 1, dose_value 1, dose_unit 1 | 0.5 | on home Ringer lactate five hundred milliliter | Unholing a lactate 500 milliliter. |
| real-dev-S02-957a9b1e | dose_value 1, dose_unit 1, time 1 | 0.357 | 1 min ago fentanil sixty mcg intranasally, at 10 10 Ketorol 15 milligrams iv | 1 minute ago, fentanyl-60, MCG intranasally, at 1010, ketorol, 15 milligrams, IV. |
| real-dev-S01-9522f35a | drug 1, route 1 | 0.667 | efcorlin intramuscularly given | Have quarreline intramuscularly given. |
| real-dev-S03-e7cf0c1f | route 1, time 1 | 0.429 | Nacl 2500 millilitre intraosseous at 10 43 | NaCl 2500 milliliter intrasease at 1043. |

## The 5 largest causes

Counted by the runner: a field that is read from the sentence as written but not from the transcript is put on the recogniser. The fix is a candidate and is not applied.

| Cause | Fields lost | Candidate fix |
|---|---|---|
| recogniser: dose_unit | 20 | add the misheard unit words to the normaliser |
| recogniser: time | 20 | nothing: the device clock is used and shown |
| recogniser: route | 17 | add the misheard route words to the normaliser |
| recogniser: dose_value | 14 | ask the speaker to repeat the dose, or a larger model |
| recogniser: drug | 13 | add the misheard names to the recogniser's drug prompt, or a larger model |
