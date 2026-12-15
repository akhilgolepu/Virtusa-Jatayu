# Environment proof (part B)

## The restart (B4)

**Result: the demo starts and runs after a WSL restart.**

- WSL last booted on 15 December 2026 at 09:48 UTC (15:18 IST), after every part B commit. **I did not restart it:** restarting WSL ends the session I work in. This boot is the restart the check ran on.
- The GPU was mostly free: 925 of 8151 MiB in use.

| Check on this boot, commit `d416a91` | Result |
|---|---|
| `./start_demo.sh --no-browser` from a clean login shell (no ml env active, no ffmpeg on the path before it) | **11 of 11 pre-flight checks pass**, server up in 8 s, `/api/health` ok, the page loads |
| 1 scripted dry run, network off, server killed in the middle | **Every step passes.** Cold start 6.2 s, 63.8 s of audio stored |

Evidence: `results/r27-after-restart/` (`real_start.log`, `boot.txt`, `report.md`, `run1/`).

Not checked: a real microphone, the Windows browser, Edge.

## What is fixed in the lock

| Tool or package | Version |
|---|---|
| ffmpeg, node | 9.1.0, 24.22.3 (`scripts/setup_tools.sh`, once, no sudo) |
| Playwright, its Chromium | 1.66.0, build 1259 |
| torch, its CUDA runtime | 2.11.0+cu128, 12.8 |
| faster-whisper, CTranslate2 | 1.2.1, 4.8.4 |
| llama-cpp-python | 0.3.36 |

`./start_demo.sh` compares these with `requirements.lock` at every start and does not start if one differs. **The environment was recorded, not rebuilt from the lock on a clean machine.**

## GPU memory

- **The problem:** on 14 December other programs had filled the GPU (up to 7799 of 8151 MiB). The language model could not load and one test failed.
- **The pre-flight now warns under 4 GB free** and starts only after "yes" is typed. With no terminal to answer in, it does not start. `--check-only` only warns.
- **Tried for real** with the threshold raised: "no" and no terminal both stop before the server starts. "Yes" is covered by a unit test only.
- **`test_api::test_llm_only_needs_the_experimental_switch` no longer loads the model.** Other tests still load the real speech and language models, so the suite still needs free GPU memory.
