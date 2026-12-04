# Round 16 interim: milestone 1 (capture to timeline)

**Written late.** The work ran straight on into milestone 2, and this note was written afterwards. It describes milestone 1 only. Numbers are DEV (synthetic scenes) or DEV (synthetic demo scene).

| Item | State | Evidence |
|---|---|---|
| 1 Session: Start and Space, End, 30 s chunks written, hashed and chain-logged before processing; crash or reload resumes | done | `tests/test_session_engine.py`; browser run: reload at 37 s, resume, about 0.6 s of audio lost across the reload; SIGKILL recovery in `../../r16-scenes/recovery.json` |
| 2 VAD segments on the recording clock; clock source recorded; wrong device time documented | done | `session_start` row; `DESIGN.md`, "Clock" |
| 3 ASR queue, RTF and backlog, degrade and log, never drop | done | `../../r16-scenes/long.json`; the degrade switch did not trigger in the 60-minute GPU run and is covered by a test |
| 4 Per-segment extraction, time source, mismatch flag, chatter creates no entry | done | tests. Drug names inside chatter do create entries (see the final report) |
| 5 Per-incident timeline linked to audio and words | done | review screen and timeline PDF |

Known at this point: loss on reload is bounded by the 0.5 s buffer slice plus the time until Resume is pressed, during which nothing is recorded.
