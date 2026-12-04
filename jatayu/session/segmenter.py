"""Streaming voice segmentation for hands-free mode (round 16, item 2).

faster-whisper's own voice detector (Silero VAD, `faster_whisper.vad`) runs over a rolling buffer of the incident's
16 kHz audio. A speech region is emitted once enough silence has followed it (or the session ended), with its start
and end as sample positions in the whole incident stream (the recording clock). Emitted audio is dropped from the
buffer; silence before speech is trimmed, so the buffer stays small over a long session. A region longer than
`max_speech_s` is split by the detector itself.

Positions are global: sample n of the incident is n / 16000 s after its first sample, which the session maps to
device-clock time through the chunk it falls in."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

RATE = 16000


@dataclass
class Segment:
    start: int  # global sample position (inclusive)
    end: int  # exclusive
    samples: np.ndarray


class StreamSegmenter:
    def __init__(self, start_sample: int = 0, min_silence_ms: int = 700, pad_ms: int = 200, max_speech_s: float = 25.0,
                 threshold: float = 0.5, min_speech_ms: int = 250):
        from faster_whisper.vad import VadOptions

        self.opts = VadOptions(threshold=threshold, min_silence_duration_ms=min_silence_ms, speech_pad_ms=pad_ms,
                               max_speech_duration_s=max_speech_s, min_speech_duration_ms=min_speech_ms)
        self.need_silence = int((min_silence_ms + pad_ms) / 1000 * RATE)
        self.buf = np.zeros(0, dtype=np.float32)
        self.buf_start = start_sample  # global position of buf[0]

    @property
    def position(self) -> int:
        """Global position just after the last sample fed."""
        return self.buf_start + len(self.buf)

    def feed(self, samples: np.ndarray) -> list[Segment]:
        self.buf = np.concatenate([self.buf, samples.astype(np.float32, copy=False)])
        return self._emit(final=False)

    def flush(self) -> list[Segment]:
        return self._emit(final=True)

    def _emit(self, final: bool) -> list[Segment]:
        """One segment per detector pass, then the buffer restarts at that segment's end. So what follows a segment
        depends only on the audio after it and where the chunks end: a restart from the last written segment cuts
        exactly where an uninterrupted run does."""
        from faster_whisper.vad import get_speech_timestamps

        out: list[Segment] = []
        while True:
            n = len(self.buf)
            if n == 0 or (n < RATE // 2 and not final):
                return out
            regions = get_speech_timestamps(self.buf, self.opts) if n >= RATE // 10 else []
            if not regions or (not final and regions[0]["end"] > n - self.need_silence):
                break  # nothing closed yet
            r = regions[0]
            out.append(Segment(self.buf_start + r["start"], self.buf_start + r["end"], self.buf[r["start"]:r["end"]].copy()))
            self._drop(r["end"])
        if final:
            self._drop(n)
        elif regions:  # speech still open: keep it, with a little before it
            self._drop(max(0, min(regions[0]["start"] - RATE // 4, n - RATE)))
        else:  # silence: keep one second of context
            self._drop(max(0, n - RATE))
        return out

    def _drop(self, k: int) -> None:
        self.buf_start += k
        self.buf = self.buf[k:]
