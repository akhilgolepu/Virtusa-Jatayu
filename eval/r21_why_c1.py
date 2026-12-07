"""Round 21, part A3: why did blind v2 scene C1 have no silent wrong patient, when the reproduction did? (metrics only)

    python -m eval.r21_why_c1

The scene is run again with the two safeguards that could have stopped the carry-over switched off in turn, through the
session's own settings (no code is changed): the pause rule (a silence of more than 30 s) and the carry-over window (60 s)."""
from __future__ import annotations

import shutil
import tempfile
from datetime import timedelta
from pathlib import Path

from eval import blind_scenes as bs
from eval import r20
from eval import scenes as es
from jatayu.session.engine import Settings
from jatayu.session.view import session_view

CASES = {"as run (pause 30 s, window 60 s)": {}, "no pause rule": {"pause_s": 600.0}, "no window": {"carry_over_s": 600.0},
         "neither": {"pause_s": 600.0, "carry_over_s": 600.0}}


def run(sid: str, asr, root: Path, **kw) -> dict:
    scene, audio = es.read_scene(sid, root)
    t0, work = bs.scene_start(scene), Path(tempfile.mkdtemp(prefix="r21-"))
    try:
        engine = es.app_at(work, asr).state.session_engine
        s = engine.start(consent=True, settings=Settings(**kw), started_at=t0)["session_id"]
        for i in range((len(audio) + es.CHUNK - 1) // es.CHUNK):
            part = audio[i * es.CHUNK:(i + 1) * es.CHUNK]
            engine.add_chunk(s, i, es.wav_bytes(part), t0 + timedelta(seconds=30 * i), partial=len(part) < es.CHUNK)
        es.finish(engine, s, [])
        return session_view(engine.audit, s)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main() -> int:
    root, base = r20.ROOTS["blind2"], es.transcriber(None)[0]
    asr = es.CachedASR(base, root / r20.CACHE["blind2"])
    v = run("C1_unnamed_second_patient", asr, root)
    prev = 0.0
    for g in v["segments"]:
        a, b = g["start_sample"] / es.RATE, g["end_sample"] / es.RATE
        print(f"{a:6.1f} s (silence before: {a - prev:4.1f} s)  {g['transcript']}")
        prev = b
    for name, kw in CASES.items():
        print(f"\n{name}")
        for e in r20.all_entries(run("C1_unnamed_second_patient", asr, root, **kw)):
            x = e["entry"]
            print(f"  {(x.get('drug') or x.get('procedure'))['value']:<18} patient {e['patient']} ({e['basis']}, "
                  f"{(e['carry_over'] or {}).get('gap_s')} s after the tag) warnings {e['attention']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
