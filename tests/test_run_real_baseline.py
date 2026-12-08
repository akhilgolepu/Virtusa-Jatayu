"""Round 23, part E: the one-command real-speech baseline imports S01 to S03 as dev only, and says so when there is nothing."""
import json
import wave

import numpy as np
import pytest

from scripts import run_real_baseline as rb


def tone(path, hz):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
        w.writeframes((np.sin(np.arange(16000) * hz / 16000 * 6.283) * 8000).astype("<i2").tobytes())
    return path


@pytest.fixture
def root(tmp_path):
    """Three dev prompts (parts 1, 2, 3) and one sealed test prompt, all recorded on the /record page, except the second."""
    rec = tmp_path / "recordings"
    prompts = [{"prompt_id": f"d{i}", "split": "dev", "text": f"aspirin {i} mg", "condition_hint": "quiet", "lang": "en", "entries": []} for i in (1, 2, 3)]
    prompts.append({"prompt_id": "t1", "split": "test", "text": "sealed", "condition_hint": "quiet", "lang": "en", "entries": []})
    takes = [{"take_id": p["prompt_id"], "prompt_id": p["prompt_id"], "path": str(tone(rec / "audio" / f"{p['prompt_id']}.wav", 200 + 50 * i).relative_to(rec)),
              "condition": "quiet", "gold_text": p["text"], "entries": [], "status": "sealed" if p["split"] == "test" else "ok"} for i, p in enumerate(prompts) if p["prompt_id"] != "d2"]
    (rec / "prompts.jsonl").write_text("".join(json.dumps(p) + "\n" for p in prompts))
    (rec / "manifest.jsonl").write_text("".join(json.dumps(t) + "\n" for t in takes))
    return tmp_path


def rows(root):
    p = root / "real/dev/manifest.jsonl"
    return [(r["speaker"], r["prompt_id"], r["device"]) for r in map(json.loads, p.read_text().splitlines())] if p.exists() else []


def test_each_speaker_gets_their_own_part_and_the_test_take_is_not_touched(root, tmp_path):
    phone = tone(tmp_path / "phone.wav", 700)
    refs = tmp_path / "refs.tsv"
    refs.write_text(f"{phone}\td2\n{phone}\tt1\n{tmp_path / 'gone.wav'}\td2\n")
    got = rb.import_dev(root, {"S02": refs})
    assert [got[s]["added"] for s in ("S01", "S02", "S03")] == [1, 1, 1]
    assert rows(root) == [("S01", "d1", "laptop (/record page)"), ("S02", "d2", "phone"), ("S03", "d3", "laptop (/record page)")]
    assert len(got["S02"]["rejected"]) == 2 and "not a dev prompt" in got["S02"]["rejected"][0]
    assert not (root / "real/test").exists()
    assert sum(v["added"] for v in rb.import_dev(root, {"S02": refs}).values()) == 0  # again: nothing twice


def test_no_recordings_is_said_and_nothing_is_written(tmp_path, capsys):
    assert rb.main(["--root", str(tmp_path / "data"), "--out", str(tmp_path / "results")]) == 0
    assert "no dev recordings" in capsys.readouterr().out and not (tmp_path / "results").exists()


def test_only_the_three_dev_speakers(tmp_path):
    with pytest.raises(SystemExit):
        rb.main(["--root", str(tmp_path), "--refs", "S04=x.tsv"])
