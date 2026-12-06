# Real-microphone checklist (one page) and log template

For the person running hands-free mode with a real microphone. **Nothing here has been observed with a real microphone yet.** The browser tests so far used Chromium's fake capture device (a recording played as the microphone) and simulated refusals; see `results/r17-mic/`. Do not write any result below as "worked" unless you saw it.

**Before you start:** Chrome or Edge (current), Scribe108 open at `http://localhost:<port>` (or https), Wi-Fi off if you are also doing the offline check, the laptop on mains power, input volume at about 70%.

| # | Do this | Expect | Write down |
|---|---|---|---|
| 1 | Open **Hands-free**. Read the line under the Start button. | "Say the patient, the drug, the dose, the route, and “given”." | yes / no |
| 2 | Press **Check microphone**. Allow the microphone when the browser asks. | A line "Microphone open: <your device>. Audio path: …". The bar moves when you talk. | device name; audio-path line as shown |
| 3 | Open the device list. Pick each microphone you will really use (laptop, headset, USB). | Each opens; the bar moves. | which ones moved the bar |
| 4 | Press **Record 5 s test**. Say "Patient one, adrenaline one milligram IV given." | It counts down, plays your voice back, then shows peak and average level and "played back and then discarded". | verdict line; was playback clear? |
| 5 | Repeat with the room noise on (siren recording or engine). | Level still "fine", not "silence". | verdict; noise source and loudness |
| 6 | **Refuse** the permission once (browser site settings → Microphone → Block), press Check. | A message saying permission was denied and how to allow it. Start must not create a session. | the exact message |
| 7 | Allow again. Unplug the microphone, press Check. | A "no microphone found" message. | the exact message |
| 8 | Start a session (Space, "I understand"). Say a few lines. **Unplug the microphone** (or switch the default input). | Recording stops with "The microphone was unplugged, turned off or changed… press Resume recording". Nothing said before is lost. | time you unplugged; what was shown |
| 9 | Plug it back in, pick it, press **Resume recording**, say a line, press **End**. | Review screen opens; both parts are in the transcript. | missing words around the gap |
| 10 | In the review: are "assumed patient" entries marked, and does Confirm stay off until you pick the patient? | Yes. | yes / no |
| 11 | Audio sample rate: note the "Audio path" line (for example "16000 Hz context, browser converts from the 48000 Hz device", or "converted from 44100 Hz … in the browser"). | Any of these is acceptable. | the line |
| 12 | Close the lid or let the laptop sleep for 10 s during a session. | Recording stops; on wake, use Resume. Say what happened. | what happened |

**Rules for the log.** Write what the screen said, word for word. If a step did not behave as expected, say so and stop there; do not retry until it works and report only the last try. Do not include patient or crew names.

## Log template (copy one per run)

```
Date/time:
Run by:
Computer / OS:
Browser and version (Chrome or Edge, from About):
Microphone(s) tested (name as listed):
Room / noise (quiet, siren, engine; how loud):
Scribe108 commit shown in About or `git log -1`:

Step 1  reminder line shown?            yes / no
Step 2  audio path line:                "......................................."
Step 3  devices that moved the bar:
Step 4  5 s test verdict:               "......................................."   playback clear? yes / no
Step 5  noisy-room verdict:             "......................................."
Step 6  permission-denied message:      "......................................."   session created? yes / no
Step 7  no-device message:              "......................................."
Step 8  unplug mid-session: what the screen showed, word for word:
Step 9  after Resume: words missing around the gap? (how long, what)
Step 10 assumed-patient entries marked and Confirm blocked? yes / no
Step 11 audio path line during the session:
Step 12 sleep: what happened:

Anything that did not work (write it exactly; do not omit):

Anything surprising:
```
