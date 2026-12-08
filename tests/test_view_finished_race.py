"""Round 23: the review screen stops refreshing when the view says "finished", so a finished view must hold every entry.

Found in demo dry run 4 of 5: the last segment was stored between reading the entries and reading the status, and the last drug was not on the screen."""
from jatayu.session import router
from test_session_engine import _stream, entries, make, send, start, wav_bytes


def test_a_view_that_says_finished_has_the_last_entry(tmp_path, monkeypatch):
    _, c, engine = make(tmp_path, ["Patient one, gave aspirin 300 mg PO."])
    sid = start(c)
    x = _stream(1)
    x = x[:max(i for i in range(0, len(x), 160) if abs(x[i:i + 160]).max() > 0.01)]  # the audio ends with the last word: the segment closes at End
    send(c, sid, 0, wav_bytes(x))
    assert not entries(c.get(f"/api/sessions/{sid}").json())
    real, ended = router.session_view, []

    def view_then_the_last_segment(*a):
        v = real(*a)
        if not ended:  # the worst moment: the processing ends just after the rows were read
            ended.append(engine.end(sid))
        return v

    monkeypatch.setattr(router, "session_view", view_then_the_last_segment)
    v = c.get(f"/api/sessions/{sid}").json()
    assert not v["status"]["finished"] or len(entries(v)) == 1
    v = c.get(f"/api/sessions/{sid}").json()  # the screen asks again
    assert v["status"]["finished"] and len(entries(v)) == 1
