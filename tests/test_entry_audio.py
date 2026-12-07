"""Round 20, part C3: the audio of one entry, with a second either side, so a reviewer can check a number by ear."""
import io
import wave

import numpy as np

from test_session_engine import RATE, _stream, entries, make, send, start, wav_bytes

TEXTS = ["patient one, adrenaline 0.5 mg IM given", "gave aspirin 300 mg PO", "gave ondansetron 4 mg IV", "x", "y"]


def _pcm(data: bytes) -> np.ndarray:
    with wave.open(io.BytesIO(data)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2)
        return np.frombuffer(w.readframes(w.getnframes()), "<i2")


def test_an_entry_plays_its_own_words_with_one_second_either_side(tmp_path):
    _, c, _ = make(tmp_path, TEXTS)
    x = _stream(3)
    sid = start(c)
    send(c, sid, 0, wav_bytes(x))
    c.post(f"/api/sessions/{sid}/end")
    whole = np.frombuffer(wav_bytes(x)[44:], "<i2")
    es = entries(c.get(f"/api/sessions/{sid}").json())
    assert len(es) == 3
    for e in es:
        a, b = e["segment"]["start_sample"], e["segment"]["end_sample"]
        url = f"/api/sessions/{sid}/audio?start={a}&end={b}"
        lo, hi = max(0, a - RATE), min(len(whole), b + RATE)
        padded = _pcm(c.get(url + "&pad_s=1").content)
        assert len(padded) == hi - lo and np.abs(padded.astype(int) - whole[lo:hi]).max() <= 1  # the right samples, not just the right length
        assert len(_pcm(c.get(url).content)) == b - a
    assert c.get(url + "&pad_s=6").status_code == 422 and c.get(url + "&pad_s=-1").status_code == 422


def test_the_second_either_side_stops_at_the_ends_of_the_recording(tmp_path):
    _, c, _ = make(tmp_path, TEXTS)
    x = _stream(3)
    sid = start(c)
    send(c, sid, 0, wav_bytes(x))
    c.post(f"/api/sessions/{sid}/end")
    assert len(_pcm(c.get(f"/api/sessions/{sid}/audio?start=8000&end=16000&pad_s=1").content)) == 32000
    assert len(_pcm(c.get(f"/api/sessions/{sid}/audio?start={len(x) - 8000}&end={len(x)}&pad_s=1").content)) == 24000
