# Demo dry runs (commit `8838484-dirty`)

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
| "Sounds like" chip | pass | pass | pass | pass | pass |
| Check each number: play button on every entry | pass | pass | pass | pass | pass |
| Review and confirm | pass | pass | pass | pass | pass |
| Vitals line | pass | pass | pass | pass | pass |
| Confirm the vitals and findings | pass | pass | pass | pass | pass |
| Handover screen | **FAIL** | **FAIL** | **FAIL** | **FAIL** | **FAIL** |
| Per-patient export | pass | pass | pass | pass | pass |
| Audit chain after the kill | pass | pass | pass | pass | pass |
| No request left the laptop | pass | pass | pass | pass | pass |

| Time (s) | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 |
|---|---|---|---|---|---|
| Cold start: command to server ready | 9.61 | 7.01 | 7.01 | 7.01 | 7.22 |
| Kill to server ready again | 13.59 | 13.17 | 13.18 | 13.38 | 13.56 |
| Kill to buffered audio sent | 14.1 | 14.09 | 14.1 | 14.11 | 14.08 |
| **End to review screen** | 0.23 | 0.23 | 0.23 | 0.24 | 0.24 |
| End to every entry on the screen | 2.23 | 2.24 | 2.26 | 2.26 | 2.23 |

Details of run 1:

| Step | What was seen |
|---|---|
| Network off | only a loopback interface, no route; a connect to 1.1.1.1 fails (OSError) |
| Cold start | pre-flight and server in 9.6 s, 9 checks passed |
| Mic check | Level is fine. Peak -0 dBFS, average -19 dBFS over 5.0 s. Fake Default Audio Input: 16000 Hz context, browser converts from the 48000 Hz device, no conversion here. |
| Start | consent accepted, recording |
| Forced kill | server process killed with SIGKILL at 24 s; the page goes on recording and says that the audio is kept |
| Recovery | server up again 13.6 s after the kill, buffered audio sent by 14.1 s |
| End, review screen | review screen after 0.23 s, every entry there after 2.23 s |
| Hands-free capture, no audio lost | 63.9 s stored, timer 1:03; Unassigned: morphine 5 mg IV (unassigned, given); P1: nitrostat 400 mcg SL (explicit, given); P1: aspirin 300 mg PO (explicit, given); P2: paracetamol 1 g IV (explicit, given) |
| Named switch | aspirin on P1, paracetamol on P2, both named |
| New person goes to Unassigned | Somebody new was described ("another woman") after patient 1 was named: this may be for them. Assign it in review (never assigned automatically). |
| "Sounds like" chip | main text "nitrostat", chip "sounds like nitroglycerin (nitro)" |
| Check each number: play button on every entry | 4.4 + 5.5 + 5.7 + 4.9 s played to the end |
| Review and confirm | 4 of 4 confirmed, 0 ticks, 0 routes entered by hand, 1 accepted suggestion |
| Vitals line | P2: Blood pressure 110/70 mmHg ("pressure 110 over 70", explicit); P2: SpO2 96 % ("SATs 96", explicit) |
| Confirm the vitals and findings | 6 confirmed (2 of them put on patient 2 first): P1: chest pain; P2: female; P2: broken leg; P2: female; P2: Blood pressure 110/70 mmHg; P2: SpO2 96 % |
| Handover screen | A: sex: female · M: — · I: broken leg (site: leg) · S: blood pressure 110/70 mmhg, spo2 96 % · T: morphine 5 mg iv, paracetamol 1 g iv |
| Per-patient export | PDF and JSON, P1: aspirin + nitroglycerin ; P2: morphine + paracetamol  |
| Audit chain after the kill | 28 rows verified |
| No request left the laptop | 0 requests to another host, 0 page errors  |

Failures: 
- run 1, Handover screen: A: sex: female · M: — · I: broken leg (site: leg) · S: blood pressure 110/70 mmhg, spo2 96 % · T: morphine 5 mg iv, paracetamol 1 g iv
- run 2, Handover screen: A: sex: female · M: — · I: broken leg (site: leg) · S: blood pressure 110/70 mmhg, spo2 96 % · T: morphine 5 mg iv, paracetamol 1 g iv
- run 3, Handover screen: A: sex: female · M: — · I: broken leg (site: leg) · S: blood pressure 110/70 mmhg, spo2 96 % · T: morphine 5 mg iv, paracetamol 1 g iv
- run 4, Handover screen: A: sex: female · M: — · I: broken leg (site: leg) · S: blood pressure 110/70 mmhg, spo2 96 % · T: morphine 5 mg iv, paracetamol 1 g iv
- run 5, Handover screen: A: sex: female · M: — · I: broken leg (site: leg) · S: blood pressure 110/70 mmhg, spo2 96 % · T: morphine 5 mg iv, paracetamol 1 g iv
