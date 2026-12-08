# Demo dry runs (commit `087783f`)

Synthetic voices as the microphone, headless Chromium, no network. Not a test with a real microphone.

| Step | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|
| Network off | pass | pass | pass | pass | pass |
| Cold start | pass | pass | pass | pass | pass |
| Mic check | pass | pass | pass | pass | pass |
| Start | pass | pass | pass | pass | pass |
| Forced kill | pass | pass | pass | pass | pass |
| Recovery | pass | pass | pass | pass | pass |
| End, review screen | pass | pass | pass | pass | pass |
| Hands-free capture, no audio lost | pass | pass | pass | pass | pass |
| Named switch | pass | pass | pass | pass | pass |
| New person goes to Unassigned | pass | pass | pass | pass | pass |
| GTN: the app asks for patient and given | pass | pass | pass | pass | pass |
| Check each number: play button on every entry | pass | pass | pass | pass | pass |
| Review and confirm | pass | pass | pass | pass | pass |
| Per-patient export | pass | pass | pass | pass | pass |
| Audit chain after the kill | pass | pass | pass | pass | pass |
| No request left the laptop | pass | pass | pass | pass | pass |
| Silent dangerous errors | 0 | 0 | 0 | 0 | 0 |

| Time (s) | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|
| Cold start: command to server ready | 7.82 | 7.22 | 7.21 | 6.81 | 7.21 |
| Kill to server ready again | 13.49 | 13.0 | 12.66 | 13.02 | 13.41 |
| Kill to buffered audio sent | 14.11 | 14.05 | 14.11 | 14.04 | 14.03 |
| **End to review screen** | 0.22 | 0.21 | 0.22 | 0.22 | 0.22 |
| End to every entry on the screen | 2.29 | 2.24 | 2.26 | 2.2 | 2.22 |

Details of run 1:

| Step | What was seen |
|---|---|
| Network off | only a loopback interface, no route; a connect to 1.1.1.1 fails (OSError) |
| Cold start | pre-flight and server in 7.8 s, 9 checks passed |
| Mic check | Level is fine. Peak 0 dBFS, average -19 dBFS over 5.0 s. Fake Default Audio Input: 16000 Hz context, browser converts from the 48000 Hz device, no conversion here. |
| Start | consent accepted, recording |
| Forced kill | server process killed with SIGKILL at 24 s; the page goes on recording and says that the audio is kept |
| Recovery | server up again 13.5 s after the kill, buffered audio sent by 14.1 s |
| End, review screen | review screen after 0.22 s, every entry there after 2.29 s |
| Hands-free capture, no audio lost | 57.1 s stored, timer 0:57; Unassigned: morphine 5 mg IV (unassigned, given); P1: nitroglycerin 400 mcg SL (carry_over, unclear); P1: aspirin 300 mg PO (explicit, given); P2: paracetamol 1 g IV (explicit, given) |
| Named switch | aspirin on P1, paracetamol on P2, both named |
| New person goes to Unassigned | Somebody new was described ("another woman") after patient 1 was named: this may be for them. Assign it in review (never assigned automatically). |
| GTN: the app asks for patient and given | P1, carry_over, intent unclear, warning patient_assumed; Confirm is off until both are set |
| Check each number: play button on every entry | 5.5 + 6.2 + 6.2 + 6.1 s played to the end |
| Review and confirm | 4 of 4 confirmed, 0 ticks, 0 routes entered by hand |
| Per-patient export | PDF and JSON, P1: aspirin + nitroglycerin ; P2: morphine + paracetamol  |
| Audit chain after the kill | 19 rows verified |
| No request left the laptop | 0 requests to another host, 0 page errors  |

Failures: none

## Silent dangerous errors on the demo lines

A wrong patient, drug, dose, unit or route with no warning. The five runs above all use one recording, of a voice pair that is understood. The voice pairs below are the fairer test.

| Run | Recordings | Silent dangerous errors |
|---|---|---|
| Round 23, the ten dry runs (one recording) | 1 | 0 |
| **Round 23, 30 voice pairs, Nitrostat line** | 30 | **1: aspirin 300 mg read as 200 mg (pair 24, vctk-p236 + vctk-p251)** |
| Round 24, the five dry runs (one recording) | 1 | 0 |
| Round 24, 30 voice pairs, first run: old line / GTN line | 30 / 30 | 0 / 0 |
| Round 24, 30 voice pairs, kept recordings: old line / GTN line | 30 / 30 | 0 / 0 |

The round 23 packet mentioned the aspirin case but did not count it as a silent dangerous error. It is one.
