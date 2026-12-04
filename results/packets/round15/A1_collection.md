# Round 15, item A1: collection status (counts only)

Collection: **open** (no `data/remote/CLOSED`; `close_collection.py` NOT run: the dev speaker S01 has not recorded). Closed: False.

| Speaker | Split | Invite | Clips / assigned | Imported into the manifest |
|---|---|---|---|---|
| S01 | dev | live until 2026-12-07T10:32 | 0 / 60 | no |
| S04 | test | live until 2026-12-04T17:10 | 90 / 90 | yes |
| S05 | test | live until 2026-12-04T17:10 | 90 / 90 | yes |

- **Imported:** test 180 clips from S04, S05; dev 0 clips (none).
- **Missing:** S01, all 60 dev prompts (0 recorded). The in-person speakers S02 and S03 have no dev recordings either. There are **no real dev clips at all**.
- **Test prompts covered by fewer than 2 speakers: 180 of 180** (0 with none). This is the three-person split the project owner chose on 1 December (`--min-coverage 1`: S04 and S05 read 90 different prompts each), below the evaluator's 2x target. It was flagged for the round-14 packet. IDs: `test_prompts_below_2_speakers.txt`.
- Clips per test speaker: {'S04': 90, 'S05': 90}.

| Check | Result |
|---|---|
| Remote server and tunnel not running | yes (stopped on 2026-12-04; the S01 link can be reopened with a new tunnel address) |
| Invite mapping and real audio git-ignored | yes (`data/` is ignored: data/remote/invites.json, data/remote/invite_links.txt, data/real/test/manifest.jsonl, data/real/dev) |
| Audio-type files ever in git history | 2: docs/demo/demo_typed_flow.webm, tests/fixtures/adrenaline.wav. Neither is a voice: `tests/fixtures/adrenaline.wav` is Piper-made (`scripts/make_fixture_wav.py`, phase 1 plan) and `docs/demo/demo_typed_flow.webm` has a video track only (ffprobe). |
| Dev and test speaker IDs disjoint | yes (dev: ['S01', 'S02', 'S03']; test: ['S04', 'S05']) |
