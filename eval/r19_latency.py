"""Round 19, part C: what does the number-confidence check cost in time?   python -m eval.r19_latency   -> results/r19/latency.md

200 segments of dev-A (synthetic) (the cuts of a saved run) are transcribed with word probabilities on and off, alternating the
order, after a warm-up. The threshold check itself is timed on the same segments."""
from __future__ import annotations

import statistics as st
import time
from datetime import datetime

import numpy as np

from eval import r19
from eval import scenes as es
from jatayu.asr import Transcriber
from jatayu.asr_confidence import flag_low_confidence
from jatayu.extract.rules import RulesExtractor
from jatayu.lexicon import Lexicon

N = 200


def main() -> int:
    segs = []
    for scene, view in r19.load_views("D-merge")["devA"]:
        _, audio = es.read_scene(scene["id"], r19.ROOTS["devA"])
        segs += [audio[g["start_sample"]:g["end_sample"]].astype(np.float32) / 32768.0 for g in view["segments"]]
    segs = segs[:: max(1, len(segs) // N)][:N]
    t, lex = Transcriber(), Lexicon.load()
    x, now = RulesExtractor(lex), datetime.fromisoformat("2026-12-06T10:00:00+05:30")
    for s in segs[:10]:
        t.transcribe(s)
    on, off, check = [], [], []
    for i, s in enumerate(segs):
        for mode in ((True, False) if i % 2 else (False, True)):
            t.word_confidence = mode
            r = t.transcribe(s)
            (on if mode else off).append(r.latency_s)
            if mode:
                entries = x.extract(r.text, now)
                a = time.perf_counter()
                flag_low_confidence(entries, r.words)
                check.append(time.perf_counter() - a)
    ms = lambda v: f"{1000 * st.mean(v):.1f} | {1000 * st.median(v):.1f} | {1000 * np.percentile(v, 95):.1f}"  # noqa: E731
    L = [f"{len(segs)} dev-A segments, {sum(map(len, segs)) / es.RATE / len(segs):.1f} s long on average, device {t.device}, beam 5.", "",
         "| | Mean ms | Median ms | 95th percentile ms |", "|---|---|---|---|",
         f"| Recogniser, word probabilities on (as shipped since round 4) | {ms(on)} |", f"| Recogniser, word probabilities off | {ms(off)} |",
         f"| The threshold check on one segment | {1000 * st.mean(check):.3f} | {1000 * st.median(check):.3f} | {1000 * np.percentile(check, 95):.3f} |"]
    (r19.OUT / "latency.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
