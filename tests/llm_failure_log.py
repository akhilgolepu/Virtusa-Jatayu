"""Round 22, part D2: what the language model was given and what it answered, written to a file when a test that used it fails.

test_api.py::test_llm_only_needs_the_experimental_switch failed once in a full run in round 21; the cause was not known, so the next
failure had to leave enough to find it. It did: on 14 December 2026 (round 27) the same test failed because the model could not load with the GPU
nearly full (7692 to 7799 of 8151 MiB used by other programs). That test now uses a stub model; whether round 21 had the same cause cannot be
checked. Other tests still load the real model, so the recorder stays. conftest.py records the calls of every test and writes
out/test-failures/<time>-<test>.json (git-ignored) if the test fails. A test is never retried or excused because of this."""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path

from jatayu import config


def folder() -> Path:
    return Path(os.environ.get("JATAYU_TEST_FAILURES", config.ROOT / "out" / "test-failures"))


class Recorder:
    """The loaded model, with each call kept in `calls`: seed, inputs, raw output or error."""

    def __init__(self, llm, calls: list[dict]):
        self._llm, self._calls = llm, calls

    def __getattr__(self, name):
        return getattr(self._llm, name)

    def create_chat_completion(self, **kw):
        call, t0 = {"inputs": kw}, time.perf_counter()
        self._calls.append(call)
        try:
            out = self._llm.create_chat_completion(**kw)
            call["output"] = out
            return out
        except BaseException as exc:
            call["error"] = repr(exc)
            raise
        finally:
            call["seconds"] = round(time.perf_counter() - t0, 3)
            call["seed"] = getattr(self._llm, "_seed", None)  # in effect for this call; at temperature 0 the decoding is greedy and does not use it


def record(monkeypatch, calls: list[dict]) -> None:
    from jatayu.llm import LlmRunner

    real = LlmRunner._load

    def load(self):
        try:
            return Recorder(real(self), calls)
        except Exception as exc:
            calls.append({"load_error": repr(exc), "cause": repr(exc.__cause__), "model": str(self.model_path), "gpu": _gpu()})
            raise

    monkeypatch.setattr(LlmRunner, "_load", load)


def _gpu() -> str:
    try:
        return subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu", "--format=csv,noheader"], capture_output=True, text=True,
                              timeout=10).stdout.strip() or "no answer from nvidia-smi"
    except (OSError, subprocess.SubprocessError) as exc:
        return repr(exc)


def write(nodeid: str, report, calls: list[dict]) -> Path:
    now = datetime.now().astimezone()
    path = folder() / f"{now:%Y%m%dT%H%M%S}-{re.sub(r'[^A-Za-z0-9]+', '-', nodeid).strip('-')[-90:]}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"test": nodeid, "phase": report.when, "time": now.isoformat(), "failure": report.longreprtext,
                                "captured": dict(report.sections), "gpu_after": _gpu(), "calls": calls}, indent=1, default=repr), encoding="utf-8")
    return path
