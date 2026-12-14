"""Round 27: the pre-flight checks that the tools and the key packages are at the versions of requirements.lock."""
from scripts import start_demo as sd


def lock(tmp_path, chromium="1259", torch="2.11.0+cu128"):
    p = tmp_path / "requirements.lock"
    p.write_text("# Generated\n# tool: ffmpeg==9.1.0  # conda-forge\n# tool: node==24.22.3\n# tool: playwright==1.66.0\n"
                 f"# tool: chromium=={chromium}\n# tool: torch-cuda==12.8\nfaster-whisper==1.2.1\ntorch=={torch}\n")
    return p


def test_the_lock_holds_python_pins_and_tool_pins(tmp_path):
    pins, tools = sd.lock_pins(lock(tmp_path))
    assert pins == {"faster-whisper": "1.2.1", "torch": "2.11.0+cu128"}
    assert tools == {"ffmpeg": "9.1.0", "node": "24.22.3", "playwright": "1.66.0", "chromium": "1259", "torch-cuda": "12.8"}


def test_the_real_lock_names_every_tool_the_setup_installs():
    tools = sd.lock_pins()[1]
    assert {"ffmpeg", "node", "playwright", "chromium", "cuda-toolkit", "nvidia-driver", "torch-cuda"} <= tools.keys()


def test_same_version_drops_only_trailing_zero_parts():
    assert sd.same_version("9.1", "9.1.0") and sd.same_version("24.22.3", "24.22.3")
    assert not sd.same_version("10.0", "1") and not sd.same_version("9.10", "9.1")


def test_missing_or_other_tools_fail_and_say_how_to_fix(tmp_path, monkeypatch):
    monkeypatch.setattr(sd, "_ffmpeg_version", lambda: "9.1")
    monkeypatch.setattr(sd, "_node_version", lambda: "20.20.2")
    r = sd.check_tools(tmp_path / "tools", lock(tmp_path))
    assert not r["pass"]
    assert "node 20.20.2 (lock 24.22.3)" in r["detail"] and "playwright missing" in r["detail"] and "chromium missing" in r["detail"]
    assert "ffmpeg" not in r["detail"].split(":")[0] and "setup_tools.sh" in r["detail"]


def test_tools_at_the_locked_versions_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(sd, "_ffmpeg_version", lambda: "9.1")
    monkeypatch.setattr(sd, "_node_version", lambda: "24.22.3")
    pw = tmp_path / "tools/pw"
    (pw / "node_modules/playwright").mkdir(parents=True)
    (pw / "node_modules/playwright/package.json").write_text('{"version": "1.66.0"}')
    (pw / "browsers/chromium-1259").mkdir(parents=True)
    (pw / "lib").mkdir()
    (pw / "lib/libasound.so.2").write_bytes(b"")
    assert sd.check_tools(tmp_path / "tools", lock(tmp_path))["pass"]
    assert not sd.check_tools(tmp_path / "tools", lock(tmp_path, chromium="1300"))["pass"]
