"""python -m scripts.start_demo [--check-only] [--no-browser] [--port 8000] [--out results/<tag>/preflight.json]
(or ./start_demo.sh, which activates the ml env, the CUDA library path and the tools of scripts/setup_tools.sh first)

One command for the demo: a PRE-FLIGHT that fails loudly, then the server, then the browser.
Pre-flight (every item must pass; any FAIL prints in capitals and exits 1 without starting anything):
  gpu      nvidia-smi answers, torch sees CUDA, CTranslate2 (Whisper) sees a CUDA device. With under 4 GB of GPU memory
           free (measured before Whisper loads) it prints a warning, and the demo starts only after the user types "yes"
  models   the Whisper model, the LLM file (hybrid), the read-back voice, the lexicon, the word list, the built UI
  config   default extractor on the demo path (rules or hybrid), LLM-only experimental switch OFF, ASR device cuda
  offline  HF_HUB_OFFLINE / TRANSFORMERS_OFFLINE are 1, and the ASR + voice checks below run with outbound sockets blocked
  asr      Whisper loads on the GPU and transcribes the fixture clip ("adrenaline") — network blocked
  voice    the read-back voice speaks a test sentence — network blocked
  audit    the demo database's hash chain verifies (if the database exists)
  port     the port is free on 127.0.0.1
  remote   (round 14) the remote recording server and any tunnel (cloudflared, ngrok) are NOT running: a demo never runs
           with a tunnel open
  tools    (round 27) ffmpeg, node, Playwright and its Chromium exist at the versions of the "# tool:" lines of
           requirements.lock (install: bash scripts/setup_tools.sh)
  versions (round 27) torch and its CUDA runtime, llama-cpp-python, faster-whisper and CTranslate2 match requirements.lock
The server binds to 127.0.0.1 only. The LLM itself is not loaded here (it loads on the first hybrid utterance); its file
is checked, and scripts/setup_check.py remains the full G0 check that also runs it."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from jatayu import config

MIN_FREE_MIB = 4096  # round 27: below this, warn and ask before starting
FIXTURE = config.ROOT / "tests/fixtures/adrenaline.wav"
RED, GREEN, YELLOW, RESET = "\033[1;31m", "\033[32m", "\033[1;33m", "\033[0m"


@contextmanager
def no_network():
    real = socket.socket.connect

    def guard(self, addr):
        if self.family == socket.AF_UNIX or (isinstance(addr, tuple) and addr[0] in ("127.0.0.1", "localhost", "::1")):
            return real(self, addr)
        raise OSError("network blocked by the demo pre-flight")

    socket.socket.connect = guard
    try:
        yield
    finally:
        socket.socket.connect = real


def check_gpu() -> dict:
    if shutil.which("nvidia-smi") is None:
        return {"pass": False, "detail": "nvidia-smi not found: no NVIDIA driver visible"}
    smi = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,memory.free", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, timeout=20)
    if smi.returncode != 0:
        return {"pass": False, "detail": f"nvidia-smi failed: {smi.stderr.strip()[:200]}"}
    import ctranslate2
    import torch

    name, total, used, free = [x.strip() for x in smi.stdout.strip().splitlines()[0].split(",")]
    ok = torch.cuda.is_available() and ctranslate2.get_cuda_device_count() > 0
    result = {"pass": ok, "detail": f"{name}, {used}/{total} MiB used, {free} MiB free; torch CUDA {torch.cuda.is_available()}, "
                                    f"CTranslate2 CUDA devices {ctranslate2.get_cuda_device_count()}"}
    if int(free) < MIN_FREE_MIB:
        result["warning"] = (f"LOW GPU MEMORY: {free} MiB free, under {MIN_FREE_MIB} MiB (4 GB). Speech recognition or the language "
                             "model may not load, or may stop during the demo. Close other programs that use the GPU "
                             "(games, animated wallpaper, browsers), then run this again.")
    return result


def confirm(warnings: list[str]) -> bool:
    """Show the warnings again and start only if the user types yes. Without a terminal nobody can answer, so the answer is no."""
    for w in warnings:
        print(f"{YELLOW}WARNING  {w}{RESET}", flush=True)
    if not sys.stdin.isatty():
        print("No terminal to confirm in.", flush=True)
        return False
    try:
        return input('Start the demo anyway? Type "yes" to start: ').strip().lower() in ("yes", "y")
    except (EOFError, OSError):
        return False


def check_models() -> dict:
    need = {"whisper": config.ASR_MODEL_DIR / "model.bin", "llm (hybrid)": config.LLM_MODEL_PATH,
            "read-back voice": config.READBACK_VOICE, "voice config": Path(str(config.READBACK_VOICE) + ".json"),
            "word list": config.ROOT / "jatayu/lexicon/common_words.txt",
            "built UI": config.ROOT / "jatayu/web/dist/index.html", "fixture clip": FIXTURE}
    missing = [k for k, p in need.items() if not p.exists() or p.stat().st_size == 0]
    from jatayu.lexicon import Lexicon

    n = len(Lexicon.load().drug_names())
    return {"pass": not missing and n > 0, "detail": f"missing: {', '.join(missing)}" if missing else
            f"all present; lexicon {n} drugs", "files": {k: str(p.relative_to(config.ROOT)) for k, p in need.items()}}


def check_config() -> dict:
    problems = []
    if config.DEFAULT_EXTRACTOR not in config.DEMO_EXTRACTORS:
        problems.append(f"default extractor {config.DEFAULT_EXTRACTOR!r} is not on the demo path {config.DEMO_EXTRACTORS}")
    if config.EXPERIMENTAL:
        problems.append("JATAYU_EXPERIMENTAL=1: LLM-only would be offered; unset it for the demo")
    if config.ASR_DEVICE != "cuda":
        problems.append(f"JATAYU_ASR_DEVICE={config.ASR_DEVICE!r}, expected cuda")
    return {"pass": not problems, "detail": "; ".join(problems) or
            f"extractor {config.DEFAULT_EXTRACTOR}, LLM-only off, ASR {config.ASR_DEVICE}/{config.ASR_COMPUTE_TYPE}"}


def check_offline_env() -> dict:
    bad = [k for k in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE") if os.environ.get(k) != "1"]
    return {"pass": not bad, "detail": f"not set to 1: {', '.join(bad)}" if bad else
            "HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1; ASR and voice checks run with outbound sockets blocked"}


TOOLS_DIR = Path.home() / ".local/share/jatayu-tools"
LOCK = config.ROOT / "requirements.lock"


def lock_pins(lock: Path = LOCK) -> tuple[dict, dict]:
    """(python pins, tool pins) of requirements.lock; tool pins are its '# tool: name==version' lines."""
    pins, tools = {}, {}
    for line in lock.read_text().splitlines():
        if line.startswith("# tool: ") and "==" in line:
            n, v = line[len("# tool: "):].split("#")[0].strip().split("==", 1)
            tools[n] = v
        elif line.strip() and not line.startswith("#") and "==" in line:
            n, v = line.split("#")[0].strip().split("==", 1)
            pins[n.lower()] = v
    return pins, tools


def same_version(a: str, b: str) -> bool:
    """'9.1' and '9.1.0' are the same version (ffmpeg prints the first, conda calls it the second)."""
    def strip(v: str) -> list[str]:
        parts = v.split(".")
        while len(parts) > 1 and parts[-1] == "0":
            parts.pop()
        return parts

    return strip(a) == strip(b)


def _ffmpeg_version() -> str | None:
    exe = shutil.which("ffmpeg")
    if exe is None:
        return None
    first = subprocess.run([exe, "-version"], capture_output=True, text=True, timeout=20).stdout.split("\n", 1)[0]
    return first.split()[2] if first.startswith("ffmpeg version") else first


def _node_version() -> str | None:
    exe = shutil.which("node")
    return subprocess.run([exe, "-v"], capture_output=True, text=True, timeout=20).stdout.strip().lstrip("v") if exe else None


def check_tools(tools_dir: Path | None = None, lock: Path = LOCK) -> dict:
    """(round 27) ffmpeg and node on PATH, Playwright and its Chromium in the tools folder, each at the version of the
    '# tool:' lines of requirements.lock. Install or repair them with: bash scripts/setup_tools.sh"""
    tools_dir = tools_dir or TOOLS_DIR
    want = lock_pins(lock)[1]
    pw = tools_dir / "pw"
    pkg = pw / "node_modules/playwright/package.json"
    have = {"ffmpeg": _ffmpeg_version(), "node": _node_version(),
            "playwright": json.loads(pkg.read_text())["version"] if pkg.exists() else None,
            "chromium": want.get("chromium") if (pw / "browsers" / f"chromium-{want.get('chromium')}").is_dir() else None}
    bad = [f"{n} {'missing' if have[n] is None else have[n]} (lock {want.get(n)})" for n in have
           if have[n] is None or not same_version(have[n], want.get(n, ""))]
    if not (pw / "lib/libasound.so.2").exists():
        bad.append("libasound.so.2 for Chromium missing")
    return {"pass": not bad, "detail": ("; ".join(bad) + ": run bash scripts/setup_tools.sh") if bad else
            ", ".join(f"{n} {v}" for n, v in have.items()) + " as in requirements.lock"}


def check_versions(lock: Path = LOCK) -> dict:
    """(round 27) the packages that decide the numbers are at the versions of requirements.lock: torch and its CUDA
    runtime, llama-cpp-python, faster-whisper, CTranslate2."""
    from importlib import metadata

    import torch

    pins, tools = lock_pins(lock)
    have = {n: metadata.version(n) for n in ("torch", "llama-cpp-python", "faster-whisper", "ctranslate2")}
    have["torch-cuda"] = torch.version.cuda
    want = {n: pins.get(n) for n in ("torch", "llama-cpp-python", "faster-whisper", "ctranslate2")} | {"torch-cuda": tools.get("torch-cuda")}
    bad = [f"{n} {have[n]} (lock {want[n]})" for n in have if have[n] != want[n]]
    return {"pass": not bad, "detail": "; ".join(bad) if bad else ", ".join(f"{n} {v}" for n, v in have.items()) + " as in requirements.lock"}


def check_asr() -> dict:
    from jatayu.asr import Transcriber
    from jatayu.audio import decode_to_16k

    samples, _ = decode_to_16k(FIXTURE.read_bytes())
    t0 = time.perf_counter()
    res = Transcriber().transcribe(samples)
    ok = "adrenaline" in res.text.lower() and res.device == "cuda"
    return {"pass": ok, "detail": f"{res.device}: “{res.text.strip()}” ({time.perf_counter() - t0:.1f} s incl. load)"}


def check_voice() -> dict:
    import io
    import wave

    from jatayu.readback import synthesize_readback

    with wave.open(io.BytesIO(synthesize_readback("Epinephrine, zero point three milligrams. Confirm?"))) as w:
        seconds = w.getnframes() / w.getframerate()
    return {"pass": seconds > 1.0, "detail": f"{seconds:.1f} s of speech from {config.READBACK_VOICE.name}"}


def check_audit() -> dict:
    if not config.DB_PATH.exists():
        return {"pass": True, "detail": "no demo database yet (a new one is created)"}
    from jatayu.audit import AuditLog

    v = AuditLog(config.DB_PATH).verify()
    return {"pass": v.ok, "detail": f"chain verified, {v.checked} rows" if v.ok else
            f"CHAIN BROKEN at seq {v.first_bad_seq}: {v.reason}"}


TUNNELS = ("cloudflared", "ngrok")
REMOTE_PORT = 8020


def _processes() -> list[tuple[int, list[str]]]:
    """(pid, argv) of every Linux process, plus Windows-side tunnel processes seen from WSL (tasklist.exe)."""
    out = []
    for d in Path("/proc").iterdir():
        if d.name.isdigit() and int(d.name) != os.getpid():
            try:
                argv = (d / "cmdline").read_bytes().split(b"\0")
            except OSError:
                continue
            argv = [a.decode(errors="replace") for a in argv if a]
            if argv:
                out.append((int(d.name), argv))
    if shutil.which("tasklist.exe"):
        try:
            listing = subprocess.run(["tasklist.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=8).stdout
            for line in listing.splitlines():
                cells = [c.strip('"') for c in line.split('","')]
                if len(cells) > 1 and cells[0].lower().removesuffix(".exe") in TUNNELS:
                    out.append((int(cells[1]) if cells[1].isdigit() else -1, [f"windows:{cells[0]}"]))
        except (OSError, subprocess.SubprocessError):
            pass
    return out


def remote_offenders(procs) -> list[str]:
    """Processes that mean the remote recording server or a tunnel is up."""
    found = []
    for pid, argv in procs:
        names = [Path(a.replace("windows:", "")).name.lower().removesuffix(".exe") for a in argv[:1]]
        if any(n in TUNNELS for n in names):
            found.append(f"tunnel {names[0]} (pid {pid})")
        elif any("remote_record_server" in a for a in argv) and not any("pytest" in a for a in argv[:2]):
            found.append(f"remote recording server (pid {pid})")
    return found


def check_remote(procs=None) -> dict:
    found = remote_offenders(_processes() if procs is None else procs)
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", REMOTE_PORT)) == 0:
            found.append(f"something listens on 127.0.0.1:{REMOTE_PORT} (the remote recording port)")
    return {"pass": not found, "detail": "no remote recording server or tunnel running" if not found else
            "REMOTE COLLECTION IS OPEN — stop it before a demo: " + "; ".join(found)}


def check_port(port: int) -> dict:
    with socket.socket() as s:
        free = s.connect_ex(("127.0.0.1", port)) != 0
    return {"pass": free, "detail": f"127.0.0.1:{port} free" if free else f"something already listens on 127.0.0.1:{port}"}


def preflight(port: int) -> dict:
    results = {}
    plan = [("gpu", check_gpu), ("models", check_models), ("config", check_config), ("offline", check_offline_env),
            ("asr", check_asr), ("voice", check_voice), ("audit", check_audit), ("port", lambda: check_port(port)),
            ("remote", check_remote), ("tools", check_tools), ("versions", check_versions)]
    for name, fn in plan:
        try:
            if name in ("asr", "voice"):
                with no_network():
                    results[name] = fn()
            else:
                results[name] = fn()
        except Exception as exc:  # a crash is a FAIL with its reason
            results[name] = {"pass": False, "detail": f"{type(exc).__name__}: {exc}"}
        r = results[name]
        print(f"{GREEN}PASS{RESET}  {name:8s} {r['detail']}" if r["pass"] else
              f"{RED}FAIL  {name.upper():8s} {r['detail']}{RESET}", flush=True)
        if r["pass"] and r.get("warning"):
            print(f"{YELLOW}WARNING  {r['warning']}{RESET}", flush=True)
    return results


def open_browser(url: str) -> None:
    """Windows browser from WSL (wslview / explorer.exe), else the Python default."""
    for cmd in (["wslview", url], ["explorer.exe", url], ["xdg-open", url]):
        if shutil.which(cmd[0]):
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
    import webbrowser

    webbrowser.open(url)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--check-only", action="store_true", help="run the pre-flight only")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--out", type=Path, help="write the pre-flight result as JSON")
    args = ap.parse_args(argv)
    print(f"Scribe108 demo pre-flight — {config.DISCLAIMER}", flush=True)
    results = preflight(args.port)
    ok = all(r["pass"] for r in results.values())
    if args.out:
        from eval.runlog import commit

        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({"created": datetime.now().astimezone().isoformat(), "commit": commit(),
                                        "all_pass": ok, "checks": results}, indent=2) + "\n", encoding="utf-8")
    if not ok:
        print(f"{RED}PRE-FLIGHT FAILED: {', '.join(k for k, r in results.items() if not r['pass'])}. "
              f"The demo was NOT started.{RESET}", flush=True)
        return 1
    print(f"{GREEN}Pre-flight passed.{RESET}", flush=True)
    if args.check_only:
        return 0
    warnings = [r["warning"] for r in results.values() if r.get("warning")]
    if warnings and not confirm(warnings):
        print(f"{YELLOW}Not confirmed. The demo was NOT started.{RESET}", flush=True)
        return 1
    url = f"http://localhost:{args.port}"
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "jatayu.api:app", "--host", "127.0.0.1",
                               "--port", str(args.port)], cwd=config.ROOT)
    try:
        for _ in range(120):  # the app imports the model stack: allow up to a minute
            if server.poll() is not None:
                print(f"{RED}SERVER EXITED (code {server.returncode}){RESET}", flush=True)
                return 1
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{args.port}/api/health", timeout=1) as r:
                    if json.load(r).get("ok"):
                        break
            except OSError:
                time.sleep(0.5)
        else:
            print(f"{RED}SERVER DID NOT ANSWER /api/health{RESET}", flush=True)
            server.terminate()
            return 1
        print(f"Demo running at {url} (Ctrl-C to stop)", flush=True)
        if not args.no_browser:
            open_browser(url)
        return server.wait()
    except KeyboardInterrupt:
        server.terminate()
        server.wait(timeout=10)
        return 0


if __name__ == "__main__":
    sys.exit(main())
