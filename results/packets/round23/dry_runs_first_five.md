# Demo dry runs (commit `9de4ef5`)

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
| Hands-free capture, no audio lost | pass | pass | pass | **FAIL** | pass |
| Named switch | pass | pass | pass | **FAIL** | pass |
| New person goes to Unassigned | pass | pass | pass | pass | pass |
| "Sounds like" chip | pass | pass | pass | pass | pass |
| Play button | pass | pass | pass | pass | pass |
| Review and confirm | pass | pass | pass | pass | pass |
| Per-patient export | pass | pass | pass | pass | pass |
| Audit chain after the kill | pass | pass | pass | pass | pass |
| No request left the laptop | pass | pass | pass | pass | pass |

| Time (s) | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|
| Cold start: command to server ready | 7.01 | 7.01 | 7.42 | 7.21 | 7.01 |
| Kill to server ready again | 12.99 | 12.98 | 13.57 | 13.47 | 13.19 |
| Kill to buffered audio sent | 14.13 | 14.12 | 14.09 | 14.09 | 14.12 |
| **End to review screen** | 0.22 | 0.32 | 0.22 | 0.22 | 0.22 |
| End to every entry on the screen | 2.25 | 2.33 | 2.2 | 2.24 | 2.23 |

Details of run 1:

| Step | What was seen |
|---|---|
| Network off | only a loopback interface, no route; a connect to 1.1.1.1 fails (OSError) |
| Cold start | pre-flight and server in 7.0 s, 9 checks passed |
| Mic check | Level is fine. Peak -0 dBFS, average -20 dBFS over 5.0 s. Fake Default Audio Input: 16000 Hz context, browser converts from the 48000 Hz device, no conversion here. |
| Start | consent accepted, recording |
| Forced kill | server process killed with SIGKILL at 24 s; the page goes on recording and says that the audio is kept |
| Recovery | server up again 13.0 s after the kill, buffered audio sent by 14.1 s |
| End, review screen | review screen after 0.22 s, every entry there after 2.25 s |
| Hands-free capture, no audio lost | 55.8 s stored, timer 0:55; Unassigned: morphine 5 mg IV (unassigned, given); P1: nitrostat 400 mcg SL (explicit, given); P1: aspirin 300 mg PO (explicit, given); P2: paracetamol 1 g IV (explicit, given) |
| Named switch | aspirin on P1, paracetamol on P2, both named |
| New person goes to Unassigned | Somebody new was described ("another woman") after patient 1 was named: this may be for them. Assign it in review (never assigned automatically). |
| "Sounds like" chip | main text "nitrostat", chip "sounds like nitroglycerin (nitro)" |
| Play button | 4.4 s played to the end |
| Review and confirm | 4 of 4 confirmed, 0 ticks, 0 routes entered by hand, 1 accepted suggestion |
| Per-patient export | PDF and JSON, P1: aspirin + nitroglycerin ; P2: morphine + paracetamol  |
| Audit chain after the kill | 18 rows verified |
| No request left the laptop | 0 requests to another host, 0 page errors  |

Failures: 
- run 4, Hands-free capture, no audio lost: 55.8 s stored, timer 0:55; Unassigned: morphine 5 mg IV (unassigned, given); P1: nitrostat 400 mcg SL (explicit, given); P1: aspirin 300 mg PO (explicit, given)
- run 4, Named switch: aspirin on P1, paracetamol on undefined, both named
