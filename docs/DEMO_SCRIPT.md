# Scribe108: 3-minute hands-free demo

**Decision-support demo, not a clinical device. The incident is invented. No real patient.**

One incident with two patients: a driver with chest pain, and a woman who is first only described and later becomes patient two. The network is off from the first second.

> **Not yet done with a real microphone.** With these lines it was run 5 times with synthetic voices in headless Chromium (`results/packets/round24/README.md`). Rehearse it at least twice on the demo laptop, with the people who will speak, and fill in `results/packets/round17/mic_checklist.md`.

## People

| Who | Does |
|---|---|
| **A**, crew lead | Says lines 1, 2, 4 and 6. Reviews at the screen afterwards. |
| **B**, crew partner | Says lines 3, 5 and 7. |
| **C**, operator | Sits at the laptop: presses Start and End, kills the server and starts it again. |

**From Start to End nobody says anything except the seven lines.** The app records everything. All explaining is done before Start and after End.

## Before the audience comes in

1. Laptop on mains power. Close other programs that use the graphics card.
2. Microphone plugged in, about 50 cm from A and B.
3. Turn Wi-Fi off, turn airplane mode on, unplug any network cable.
4. Open two terminals, both in the project folder:
   - **Terminal 1:** `export TZ=Asia/Kolkata && ./start_demo.sh`. Wait for nine PASS lines and "Demo running". It takes about 10 seconds. The browser opens.
   - **Terminal 2:** type the kill command and do not press Enter yet: `pkill -9 -f "uvicorn jatayu.api"`
5. In the browser (Chrome) open **Hands-free** and allow the microphone once.

## The script

| Clock | Who | Do | Say | The screen shows |
|---|---|---|---|---|
| 0:00 | C | Terminal 2 is not used yet. Show the taskbar with no network, and the app header. | "The network is off. Everything runs on this laptop." | "offline · asr cuda" |
| 0:10 | C, A | Press **Record 5 s test**. A talks for 5 seconds. | A: "Checking the microphone. One, two, three, four, five." | "Level is fine", then the test is played back and thrown away |
| 0:25 | C | Press **● Start**, then **I understand, start recording**. | nothing | The red dot and the timer run |
| **Start + 1 s** | **A** | | **"Patient one is the driver, with chest pain."** | |
| **+ 7 s** | **A** | | **"We gave patient one aspirin orally, three hundred milligrams."** | |
| **+ 16 s** | **B** | | **"GTN spray, four hundred micrograms, under the tongue."** | |
| + 24 s | C | **Forced kill.** Terminal 2: press Enter on the kill command. | nothing | The timer goes on. At 30 s: "Upload is waiting for the local server. Audio is kept on this device." |
| **+ 28 s** | **A** | | **"There is another woman in the car. She has a broken leg."** | |
| + 31 s | C | Terminal 1: `./start_demo.sh --no-browser` | nothing | Nine PASS lines. After about 8 seconds the red message goes away and "1 chunk stored" appears |
| **+ 36 s** | **B** | | **"I gave morphine, five milligrams, intravenous."** | |
| **+ 44 s** | **A** | | **"Patient two is the woman in the car."** | |
| **+ 50 s** | **B** | | **"We gave patient two paracetamol, one gram, intravenous."** | |
| + 56 s | C | Press **■ End**. | nothing | The review screen at once, every entry after about 2 seconds |
| 1:25 | A | Point at the four entries. | "We killed the server in the middle. Nothing that was said is lost." | Unassigned (1), patient 1 (2 entries), patient 2 (1 entry) |
| **1:32** | **A** | **Check each number with the play button.** On each of the four cards press **▶ Hear it** and compare the number you hear with the number on the card: morphine **5 mg**, aspirin **300 mg**, nitroglycerin **400 mcg**, paracetamol **1 g**. Confirm nothing before all four are checked. | "A misheard number can look normal and have no warning. So we listen to every number before we confirm." | Each card plays its own words, about 6 seconds |
| 2:00 | A | **Unassigned**, morphine: read the note aloud. Choose **Patient 2**. Press **Confirm**. | "A new person was described, so the app did not guess whose morphine this was." | "Somebody new was described ("another woman") after patient 1 was named". Then morphine is under patient 2 |
| 2:12 | A | **Patient 1**, NITROGLYCERIN: press **✓ Patient 1: confirm**. Press **given**. Press **Confirm**, and tick the box if one is shown. | "Nobody said who got the GTN, or that it was given. So it asks, and it will not confirm before I answer." | "Patient assumed, and more than one patient may be present." Confirm is off until both are set |
| 2:27 | A | Confirm aspirin. Confirm paracetamol. | "Patient two was named, so this one was filed by itself." | Four entries confirmed |
| 2:35 | A | Beside patient 1 press **PDF ↗**. Go back. Beside patient 2 press **PDF ↗**. | "One record per patient." | Patient 1: aspirin and nitroglycerin. Patient 2: morphine and paracetamol |
| 2:48 | A | Open **Audit**, press **Verify chain**. | "Every step is in the log, also the part before the kill. This is a demo of decision support, not a clinical device. So far it is measured on synthetic voices only." | "chain verified" |
| 3:00 | | End | | |

## The seven lines, for the speakers

Speak at a normal speed, as if to each other. Leave a short pause at each comma, and a clear gap before the next line.

1. **A:** Patient one is the driver, with chest pain.
2. **A:** We gave patient one aspirin orally, three hundred milligrams.
3. **B:** GTN spray, four hundred micrograms, under the tongue.
4. **A:** There is another woman in the car. She has a broken leg.
5. **B:** I gave morphine, five milligrams, intravenous.
6. **A:** Patient two is the woman in the car.
7. **B:** We gave patient two paracetamol, one gram, intravenous.

Say the letters of line 3 one by one: **G, T, N**. GTN is nitroglycerin and is in our drug list, so the card says NITROGLYCERIN. The line does not say who got it or that it was given. That is why the app asks for both.

**There is no "sounds like" chip in this version of the demo.** It appeared for Nitrostat, which is not in the list. It can still appear if a drug is misheard.

**Do not change the words.** "By mouth" was heard as "by Mao", "IV given" as "I've be given", and "the passenger" as "the messenger".

## If a line is misheard

Expect this. With 30 random pairs of synthetic voices all four drug lines were completely right in 6. Line 3 is the weakest: right with 10 of 30, no route with 9 ("under the tone"), no entry with 6, and a drug called "spray" with 5.

| What you see | Do | Say |
|---|---|---|
| "Route: not stated" | **Edit**, choose the route, **Save edit**, then confirm | "It will not confirm with an empty field, and it does not fill it in." |
| A wrong dose or unit | **▶ Hear it**, then **Edit** | "That is what the play button is for." |
| SPRAY, or another heard word that is wrong | **Reject** it. Open **Add an entry the system missed** and enter nitroglycerin, 400, mcg, SL | "It kept what it heard and did not guess." |
| GTN has no entry at all | Open **Full transcript**, show the line, then **Add an entry the system missed** | "It missed this one. The reviewer adds it, and it is marked as added by the reviewer." |
| Paracetamol is under Unassigned | Choose Patient 2 | "The number was not understood, so it asks." |
| The server does not come back | Go on talking, the audio is kept in the browser. Run `./start_demo.sh --no-browser` again. If a line says FAIL, read it and fix that first | |
| The page was closed or reloaded | Open **Hands-free**, press **Resume recording** | "It continues where the browser stopped. What was said while it was closed is not recorded." |

**Never skip the check of the numbers at 1:32.** With one voice pair in round 23 aspirin 300 mg was read as 200 mg with no warning. That is a silent dangerous error: only listening finds it.

## Dry run without people

```bash
python -m scripts.demo_dry_run build      # once: synthetic voices say the seven lines
python -m scripts.demo_dry_run run --runs 5 --tag <new tag> --playwright <folder with playwright>
```

The older demo of the single-sentence screen is `docs/demo_script_single_utterance.md`.
