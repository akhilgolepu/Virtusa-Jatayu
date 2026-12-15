"""Round 9 launcher: the pre-flight fails loudly and nothing is started when any check fails."""
import subprocess

import pytest

from scripts import start_demo


def _all_pass(monkeypatch, **fail):
    for name in ("check_gpu", "check_models", "check_config", "check_offline_env", "check_asr", "check_voice",
                 "check_audit"):
        monkeypatch.setattr(start_demo, name, lambda n=name: {"pass": n not in fail, "detail": fail.get(n, "ok")})
    monkeypatch.setattr(start_demo, "check_port", lambda port: {"pass": True, "detail": "free"})
    monkeypatch.setattr(start_demo, "check_remote", lambda: {"pass": "check_remote" not in fail,
                                                             "detail": fail.get("check_remote", "ok")})


def test_a_failing_check_stops_the_demo(monkeypatch, capsys):
    _all_pass(monkeypatch, check_asr="whisper not on the GPU")
    started = []
    real = subprocess.Popen
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: started.append(a) if "uvicorn" in str(a) else real(*a, **k))
    assert start_demo.main(["--no-browser"]) == 1
    out = capsys.readouterr().out
    assert "FAIL  ASR" in out and "PRE-FLIGHT FAILED: asr" in out and "NOT started" in out
    assert started == []  # no server, no browser


def test_check_only_passes_without_starting(monkeypatch, capsys, tmp_path):
    _all_pass(monkeypatch)
    real = subprocess.Popen

    def popen(*a, **k):
        assert "uvicorn" not in str(a), "server started"
        return real(*a, **k)

    monkeypatch.setattr(subprocess, "Popen", popen)
    assert start_demo.main(["--check-only", "--out", str(tmp_path / "p.json")]) == 0
    assert '"all_pass": true' in (tmp_path / "p.json").read_text()


def test_config_check_refuses_llm_only_and_offline_check_needs_env(monkeypatch):
    from jatayu import config
    monkeypatch.setattr(config, "EXPERIMENTAL", True)
    assert not start_demo.check_config()["pass"]
    monkeypatch.setenv("HF_HUB_OFFLINE", "0")
    assert not start_demo.check_offline_env()["pass"]


def test_network_is_blocked_inside_the_checks():
    import socket
    with start_demo.no_network():
        with pytest.raises(OSError, match="blocked"):
            socket.create_connection(("1.1.1.1", 443), timeout=2)


# Round 27: under 4 GB of free GPU memory the launcher warns and asks; on 14 Dec 2026 the model could not load with the GPU nearly full.

def _smi(monkeypatch, free: int):
    import ctranslate2
    import torch
    real = subprocess.run
    monkeypatch.setattr(start_demo.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(subprocess, "run", lambda cmd, *a, **k: subprocess.CompletedProcess(cmd, 0, f"GPU X, 8151, {8151 - free}, {free}\n", "")
                        if cmd[0] == "nvidia-smi" else real(cmd, *a, **k))
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(ctranslate2, "get_cuda_device_count", lambda: 1)


def test_gpu_check_warns_only_under_4_gb_free(monkeypatch):
    _smi(monkeypatch, 4095)
    r = start_demo.check_gpu()
    assert r["pass"] and "4095 MiB free" in r["warning"]
    _smi(monkeypatch, 4096)
    r = start_demo.check_gpu()
    assert r["pass"] and "warning" not in r


def _low_gpu(monkeypatch, tty: bool, answer):
    """Every check passes, the GPU check with a warning. Returns the lists of questions asked and of servers started."""
    _all_pass(monkeypatch)
    for name in ("check_tools", "check_versions"):
        monkeypatch.setattr(start_demo, name, lambda: {"pass": True, "detail": "ok"})
    monkeypatch.setattr(start_demo, "check_gpu", lambda: {"pass": True, "detail": "ok", "warning": "LOW GPU MEMORY: 352 MiB free"})
    monkeypatch.setattr(start_demo.sys, "stdin", type("Stdin", (), {"isatty": lambda self: tty})())
    asked, started = [], []

    def ask(prompt):
        asked.append(prompt)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    class Server:
        returncode = 7

        def __init__(self, *a, **k):
            started.append(a)

        def poll(self):
            return 7  # exits at once: main() returns without waiting for a real server

    monkeypatch.setattr("builtins.input", ask)
    monkeypatch.setattr(start_demo.subprocess, "Popen", Server)
    return asked, started


@pytest.mark.parametrize("answer", ["no", "", EOFError(), OSError(5, "no controlling terminal")])
def test_low_gpu_memory_does_not_start_without_a_yes(monkeypatch, capsys, answer):
    asked, started = _low_gpu(monkeypatch, True, answer)
    assert start_demo.main(["--no-browser"]) == 1
    out = capsys.readouterr().out
    assert len(asked) == 1 and started == []
    assert "WARNING  LOW GPU MEMORY: 352 MiB free" in out and "NOT started" in out


def test_low_gpu_memory_starts_after_a_yes(monkeypatch):
    asked, started = _low_gpu(monkeypatch, True, "yes")
    start_demo.main(["--no-browser"])
    assert len(asked) == 1 and len(started) == 1


def test_low_gpu_memory_without_a_terminal_does_not_start(monkeypatch, capsys):
    asked, started = _low_gpu(monkeypatch, False, "yes")
    assert start_demo.main(["--no-browser"]) == 1
    assert asked == [] and started == [] and "No terminal" in capsys.readouterr().out


def test_check_only_shows_the_warning_and_does_not_ask(monkeypatch, capsys):
    asked, started = _low_gpu(monkeypatch, True, "yes")
    assert start_demo.main(["--check-only"]) == 0
    assert asked == [] and started == [] and "LOW GPU MEMORY" in capsys.readouterr().out


def test_enough_gpu_memory_is_not_asked_about(monkeypatch):
    asked, started = _low_gpu(monkeypatch, True, "no")
    monkeypatch.setattr(start_demo, "check_gpu", lambda: {"pass": True, "detail": "ok"})
    start_demo.main(["--no-browser"])
    assert asked == [] and len(started) == 1
