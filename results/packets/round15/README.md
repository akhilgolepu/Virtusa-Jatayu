# Round 15 packet (Part A, phase 0)

Branch `f2r-evidence`; nothing merged to main. `eval/real_test.py` was not run, no release file exists, and no test-split clip or sealed scene was read, played or processed. No number below is a headline.

| Item | Status |
|---|---|
| A1 collection status | Done: `A1_collection.md`. Collection open; test 180 clips imported (S04, S05); dev 0 |
| A2 import dev recordings | **Skipped: there are none.** Missing: S01 all 60 dev prompts; no recordings from S02 or S03 |
| A3 real-speech baseline | **Skipped: no real dev clips.** There is no DEV (real) number in this packet |
| A4 required-field confirm gate | Done |
| A5 real-time factor | Done: DEV (Piper) |
| A6 Wi-Fi-off proof and checklist | Done: PASS |
| A7 blind file hash and full suite | Done |
| A8 team handoff updated to the v2 plan | Done (git-ignored planning doc and its copy in `out/handoff/`) |

## A4: required-field gate

- Required: medication drug, dose value, dose unit, route, time; procedure name, time.
- Confirm and export (JSON bundle, PDF) return 409 `missing_required` while a standing entry has an empty required field.
- Only drug, dose value, dose unit and route can be marked unknown. It is its own chain event (`mark_unknown`); a value entered later replaces "unknown". Time and procedure name cannot be marked unknown: edit or reject.
- FHIR provenance lists `unknown_fields`; the PDF prints "unknown (marked)"; the UI shows Mark unknown buttons, disables Confirm and gives the reason in place of the PDF link.
- Tests: `tests/test_required_fields_confirm.py` (10). The round-12 strict xfails for this are now plain tests.

## A5: real-time factor, DEV (Piper), 20 dev clips (seed 15)

RTF = processing time / clip duration, p50 / p95. Raw timings: `results/r15-rtf-gpu`, `results/r15-rtf-cpu`; report: `results/r15-rtf/report.md`.

| Device | Phase | End-to-end RTF | ASR-only RTF |
|---|---|---|---|
| GPU RTX 5060 (int8_float16) | cold | 0.594 / 0.956 | 0.096 / 0.148 |
| GPU RTX 5060 (int8_float16) | warm | 0.090 / 0.131 | 0.074 / 0.109 |
| CPU i5-14400F (int8) | cold | 0.765 / 1.187 | 0.548 / 0.803 |
| CPU i5-14400F (int8) | warm | 0.563 / 0.793 | 0.548 / 0.771 |

- Clips are short and Whisper pads each to a 30 s window, so these RTFs are worse than long audio would give.
- The CPU run was logged at `ce4dafb-dirty`; the uncommitted paths were the new Wi-Fi files only.
- No phone was measured.

## A6: Wi-Fi-off proof, **PASS**

`results/r15-wifi-off`: the demo flow ran in a network namespace with only a loopback interface. 0 outbound attempts, no growth in OutNoRoutes or UDP datagrams; the control connect to 1.1.1.1 failed and was logged. Checklist for the hardware demo: `docs/wifi_off_checklist.md`. The run was logged at `e0637f1-dirty` (`jatayu/asr.py` had an uncommitted adapter: an optional per-call beam size and word times, defaults unchanged). The hardware Wi-Fi switch test is the checklist, not this run.

## A7: blind file and suite

- `eval/offtemplate_blind_v1.yaml` is present, SHA-256 `863faa603889bbf9c12de578852b9c0456519fdc7c2c84fcd04b0b5514c4f0c5`.
- Full suite at the end of Part A: 512 passed, 12 xfailed. After Part B's backend: 568 passed, 12 xfailed.

## Conservative readings and deviations

- The gate also applies to entries read as not given or as a reading, not only to given ones.
- The collection was left **open**: `close_collection.py` was not run because the dev speaker has not recorded.
- The remote server and tunnel were stopped for A1 and A6. The S01 link (expires 2026-12-07 10:32) needs a new tunnel address.
- Test prompts: 180 of 180 are covered by one speaker, below the 2x target (three-person split; IDs in `test_prompts_below_2_speakers.txt`).
- Two small collection fixes: the per-link upload cap rose from 60 to 240 an hour (a 90-sentence list hit it), and `make_invites --discard` sets aside a take submitted by mistake.
- `../round14/DEVIATIONS.md`: on 2026-12-04 the app was once started without the pre-flight while the collection tunnel was open (the tunnel exposed only the collection server).

## Changed files (6cd915f..7a8a156)

`jatayu/required.py`, `jatayu/api.py`, `jatayu/incident.py`, `jatayu/output/{fhir,pdf}.py`, `web/src/{api.ts,components/EntryCard.tsx,screens/Capture.tsx}` and the built bundle; `eval/rtf.py`; `scripts/{wifi_off_proof,make_invites,remote_record_server}.py`; `docs/{wifi_off_checklist,remote_collection}.md`; `results/r15-rtf*`, `results/r15-wifi-off`, `results/run_log.jsonl`; tests `test_required_fields_confirm.py`, `test_fhir_safety.py`, `test_pdf.py`, `test_incident.py`, `test_remote_collection.py`.
