"""Round 18: the long-recording importer (split=dev only, validated truth, no overwrite)."""
import json
import wave

import numpy as np
import pytest

from eval import import_recording as ir

YAML = """
id: T1
start_clock: "09:00"
lines:
  - [1, 0, lead, "Patient one, aspirin three hundred milligrams by mouth."]
  - [2, 10, assist, "Aspirin three hundred by mouth, given."]
truth:
  - {patient: P1, kind: drug, name: aspirin, dose: 300, unit: mg, route: PO, intent: given, lines: [1, 2]}
no_entry: []
"""


def _wav(path, seconds=30):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)  # noqa: E702
        w.writeframes((np.random.default_rng(0).normal(0, 300, seconds * 16000)).astype("<i2").tobytes())


def test_import_writes_a_dev_scene_and_refuses_to_overwrite_or_to_take_test(tmp_path):
    audio, truth = tmp_path / "a.wav", tmp_path / "t.yaml"
    _wav(audio)
    truth.write_text(YAML)
    root = tmp_path / "scenes"
    wav = ir.import_recording(audio, truth, root=root)
    scene = json.loads((root / "T1.json").read_text())
    assert wav.exists() and scene["split"] == "dev" and scene["estimated_ends"] and scene["lines"][1]["start_s"] == 10
    assert json.loads((root / "index.json").read_text())[0]["id"] == "T1"
    with pytest.raises(ir.ImportError_, match="already imported"):
        ir.import_recording(audio, truth, root=root)
    with pytest.raises(ir.ImportError_, match="sealed"):
        ir.import_recording(audio, truth, split="test", scene_id="T2", root=root)


@pytest.mark.parametrize("bad,why", [
    (YAML.replace("lines: [1, 2]", "lines: [1, 9]"), "do not exist"),
    (YAML.replace("[2, 10,", "[2, 99,"), "recording is"),
    (YAML.replace("kind: drug", "kind: potion"), "kind must be"),
    (YAML.replace('"09:00"', '"25:99"'), "HH:MM"),
])
def test_a_bad_truth_file_is_refused(tmp_path, bad, why):
    audio, truth = tmp_path / "a.wav", tmp_path / "t.yaml"
    _wav(audio)
    truth.write_text(bad)
    with pytest.raises(ir.ImportError_, match=why):
        ir.import_recording(audio, truth, root=tmp_path / "s")
