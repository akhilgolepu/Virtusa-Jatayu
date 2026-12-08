# Wi-Fi-off checklist for the on-camera run

The recorded proof that the demo needs no network is `results/r15-wifi-off/`. It was made with
`python -m scripts.wifi_off_proof`, which runs the whole demo flow inside a network namespace with only a loopback
interface. It logs every socket the app opens and the kernel's packet counters. This checklist is for showing the
same thing on camera, on the real laptop.

## Before recording

| # | Step | Check |
|---|---|---|
| 1 | Run `python -m scripts.wifi_off_proof` once on the demo laptop. | It prints **PASS**, "Outbound attempts during the flow 0", and the control connect fails. |
| 2 | Stop anything that opens a tunnel or a second server: no `cloudflared`, `ngrok` or `remote_record_server`. | `./start_demo.sh --check-only` has no FAIL line. Its REMOTE check fails while any of these runs. |
| 3 | Close the browser tabs except the app. Pause cloud sync (OneDrive, Google Drive), Windows Update and chat apps. | Nothing else blinks or notifies during the take. |
| 4 | Plug in the external microphone. Set the speaker volume so the read-back is audible. | Recording and playback are both heard in a test take. |

## On camera, in this order

| # | Show | Say |
|---|---|---|
| 1 | Windows quick settings: switch **Wi-Fi off**, then **Airplane mode on**. Unplug any network cable. | "No network from here on." |
| 2 | The taskbar network icon (no connection). In a terminal, run `ping -c 2 1.1.1.1`. | It fails: "Network is unreachable". |
| 3 | `./start_demo.sh`: the pre-flight PASS lines, including `offline … sockets blocked`. | "Speech, extraction and the voice were just checked with the network blocked." |
| 4 | The app header: "offline · asr cuda". | |
| 5 | The demo flow from `docs/demo_script_single_utterance.md`: speak, check the entries, a high flag and its tick, mark a missing field unknown, confirm, PDF, audit verify. | |
| 6 | Again, `ping -c 2 1.1.1.1` still fails. Then open `results/r15-wifi-off/report.md` with its 0 outbound attempts. | "The same flow was also run with a socket log: zero attempts to reach the network." |

## After

- Turn Wi-Fi back on only after closing the app.
- Keep the demo database: it is the audit trail of the take.
- If Wi-Fi cannot be switched off (locked settings), use airplane mode or unplug the cable. If neither works, say so,
  and show step 6 instead.
