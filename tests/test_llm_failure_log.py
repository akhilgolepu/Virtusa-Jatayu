"""Round 22, part D2: a failing test that used the language model leaves the seed, the inputs and the output in a file."""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
CODE = '''
from jatayu.llm import LlmRunner

class Model:
    _seed = 1234
    def create_chat_completion(self, **kw):
        return {"choices": [{"finish_reason": "stop", "message": {"content": '{"entries": []}'}}]}

def ask(tmp_path):
    r = LlmRunner(tmp_path / "m.gguf")
    r._llm = Model()
    return r.complete_json("the system text", "aspirin 300 mg PO", {"type": "object"})

def test_bad(tmp_path):
    assert ask(tmp_path)["entries"], "no entry"

def test_good(tmp_path):
    assert ask(tmp_path) == {"entries": []}

def test_no_model(tmp_path):
    LlmRunner(tmp_path / "missing.gguf").complete_json("s", "u", {})

def test_without_the_model():
    assert False
'''


def test_the_log_of_a_failure(tmp_path):
    (tmp_path / "test_x.py").write_text(CODE)
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(HERE), str(HERE.parent)]), "JATAYU_TEST_FAILURES": str(tmp_path / "log")}
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "conftest", "-p", "no:cacheprovider", "test_x.py"], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert "3 failed, 1 passed" in r.stdout, r.stdout + r.stderr  # still failures: nothing is retried or excused
    logs = {json.loads(p.read_text())["test"].split("::")[1]: json.loads(p.read_text()) for p in (tmp_path / "log").iterdir()}
    assert set(logs) == {"test_bad", "test_no_model"} and "written to" in r.stdout
    (call,) = logs["test_bad"]["calls"]
    assert call["seed"] == 1234 and call["inputs"]["messages"][1]["content"] == "aspirin 300 mg PO" and call["inputs"]["temperature"] == 0.0
    assert call["output"]["choices"][0]["message"]["content"] == '{"entries": []}' and "no entry" in logs["test_bad"]["failure"]
    assert "model not found" in logs["test_no_model"]["calls"][0]["load_error"]
