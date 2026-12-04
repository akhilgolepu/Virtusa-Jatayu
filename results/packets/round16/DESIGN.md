# Hands-free mode: design note (round 16)

## What runs where (one device, no network)

| Part | Where | What it does |
|---|---|---|
| Capture | Browser (`web/src/session/capture.ts`) | 16 kHz mono PCM; every 0.5 s written to IndexedDB; 30 s WAV chunks uploaded to localhost; a chunk leaves the browser buffer only after the server has stored, hashed and logged it |
| Ingest | `jatayu/session/engine.py` | chunk written and fsynced, SHA-256, `chunk` row in the hash chain, then queued. Same index and audio again: accepted once; a gap or different audio: refused |
| Segmentation | `session/segmenter.py` | faster-whisper's Silero VAD over a rolling buffer; one segment per pass, so cut points do not depend on restarts |
| ASR | one worker thread | the same faster-whisper small.en and settings as v1. Backlog over 30 s: beam 5 → 1; under 10 s: back to 5; each switch is a chain row. Audio is never dropped |
| Extraction | existing rules extractor and validators | per segment; validator history is the same patient's earlier entries |
| Attribution, intent, repeats, time | `session/attribution.py` | text rules only (below) |
| Record | existing append-only chain | one `draft` row per segment (transcript, entries, session metadata). Session events are `edit` rows with a payload type: the chain's three event types are unchanged |
| Review and outputs | `session/view.py`, `router.py`, `outputs.py`, `web/src/screens/Review.tsx` | per-patient timeline folded from the chain; FHIR-lite JSON and PDF per patient, incident timeline PDF |

## The rules

- **Patients.** "patient one/two/three" (to six), "patient A/B". An entry takes a tag said before it in the same segment, or "for/to/on patient X" just after it (explicit); else the last tag within 60 s (carry-over); else Unassigned. "Both/all patients" is Unassigned. A tag heard as "patient to / tool / tube / won / tree" names nobody and stops carry-over. Unassigned is never auto-assigned.
- **Repeats.** Same patient, drug, dose, unit and route within 20 s: one entry, both utterances kept. A different or newly named patient between the two prevents the merge; a tag resets carry-over. Ambiguous patient, or the same drug with a different or unread dose or route: both kept, flagged `possible_duplicate` (high: needs a tick). A procedure also needs the same side and body site.
- **Intent.** Nearest cue in the sentence: give / draw up / prepare / push / administer / start = ordered; given / gave / pushed / administered / started = given; neither or a tie = unclear. Confirm is blocked until a reviewer sets it. An entry only ever ordered is exported `in-progress`, never as administered.
- **Time.** A spoken time if the extractor reads one, else the recording clock of the "given" utterance. More than 60 s after or 2 h before its segment: `time_mismatch`. "at 0930", "eight o'clock": `time_unclear`.
- **Review gate.** Unassigned and unclear intent block confirm, in addition to the required-field gate and the high-flag ticks.

## Clock

Recording-clock time = the device time the browser stamped on the chunk's first sample + sample offset / 16000 (without a stamp: session start + position). **A wrong device time shifts every recording-clock time by the same amount and nothing can detect it from audio alone.** Spoken clock times then disagree and are flagged `time_mismatch`; entries with no spoken time carry the wrong time unflagged. A clock change during a session affects the chunks after it. Chain row timestamps come from the same machine, so they are not an independent check.

## Privacy

Consent notice before each Start, recorded in the session's first row. Audio and transcript stay on the device. Retention: keep, or delete the audio after review (only once every entry is confirmed or rejected); chunk SHA-256 hashes stay in the chain. Transcripts are kept either way. The browser's buffer is cleared chunk by chunk after upload.

## Assumed

- The browser and the server are the same machine (the microphone needs localhost or HTTPS).
- The page stays open and the machine awake; one session records at a time; one microphone hears everyone. There is no speaker separation.
- The crew says patient numbers when it matters. A silent change of patient cannot be detected.
- The reviewer reads the entry's basis ("carried over") and listens where unsure.

## Choices made without asking (conservative reading)

- Space only starts; ending needs the End button.
- The window and merge times are measured from segment and tag times on the recording clock.
- Review cannot be completed while an Unassigned entry is neither assigned and confirmed nor rejected.
- The silent dose alert (off by default) shows only the existing validator's dose flags.
- Thin adapters outside the new package: an optional per-call beam size and word times in `asr.py`; review rows in the incident fold; a session check in confirm; session fields in the PDF. v1 behaviour and defaults are unchanged.
