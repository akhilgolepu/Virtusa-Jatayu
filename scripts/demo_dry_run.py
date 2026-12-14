"""Dry runs of the scripted hands-free demo (docs/DEMO_SCRIPT.md), each from a cold start and with no network.

    python -m scripts.demo_dry_run build                               # the synthetic audio (round 23: data/scenes/demo23, git-ignored), made once
    python -m scripts.demo_dry_run extend                              # round 26: data/scenes/demo26 = the round 23 audio + the vitals line, made once
    python -m scripts.demo_dry_run run --runs 5 --playwright <folder>  # results/<tag>/report.md, per step and run

A cold start here is: a fresh copy of the COMMITTED code in an empty folder (git archive of HEAD, the models linked), so a new database and no
session; new processes, so no model is in memory; a new browser profile. The operating system's file cache is not cleared.
Each run is inside a network namespace with only a loopback interface (unshare -rn), as in scripts/wifi_off_proof.py. The app is started with
./start_demo.sh, with its pre-flight, as the presenter does. The browser is headless Chromium with the WAV file as its microphone.
<folder> is one with node_modules/playwright and, in browsers/, its Chromium; by default the one bash scripts/setup_tools.sh
installs (~/.local/share/jatayu-tools/pw, with Chromium's libasound in lib/)."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
YAML, SCENE, ID = ROOT / "docs/demo/two_patients.yaml", ROOT / "data/scenes/demo26", "demo_two_patients"
BASE = ROOT / "data/scenes/demo23"  # round 26: the audio of round 23, unchanged; demo26 adds the vitals line after it
PORT = 8031
KILL_AT = 24  # seconds after Start: after the second drug, before the first 30 s of audio are sent


def read_back(wav: Path, asr) -> list[list]:
    """[patient, drug or suggested drug, dose, unit, route, intent] of every entry the session engine makes of the file, in order."""
    from datetime import datetime, timedelta

    from fastapi.testclient import TestClient

    from eval import r20
    from eval import scenes as es
    from jatayu.session.engine import Settings

    pcm = es.np.frombuffer(wav.read_bytes()[44:], "<i2")
    app = es.app_at(Path(tempfile.mkdtemp()), asr)
    engine, t0 = app.state.session_engine, datetime.now().astimezone()
    sid = engine.start(consent=True, settings=Settings(), started_at=t0)["session_id"]
    for i in range((len(pcm) + es.CHUNK - 1) // es.CHUNK):
        part = pcm[i * es.CHUNK:(i + 1) * es.CHUNK]
        engine.add_chunk(sid, i, es.wav_bytes(part), t0 + timedelta(seconds=30 * i), partial=len(part) < es.CHUNK)
    es.finish(engine, sid, [])
    out = []
    for e in sorted(r20.all_entries(TestClient(app).get(f"/api/sessions/{sid}").json()), key=lambda e: e["segment"]["start_sample"]):
        x = e["entry"]
        name = f"suggested: {e['suggestion']['drug']}" if e["suggestion"] else (x.get("drug") or x.get("procedure"))["value"]
        out.append([e["patient"], name, *((x.get(f) or {}).get("value") for f in ("dose_value", "dose_unit", "route")), e["intent"]])
    return out


def build() -> int:
    """Pairs of synthetic voices in a fixed order (the seed), until one recording is read without a mistake. The number of tries is kept: it says
    how likely it is that a speaker is understood in every line."""
    import random

    import numpy as np
    import yaml

    from datagen.scenes import _noise_track, _speech, write_wav
    from eval import blind2_scenes as b2
    from jatayu.asr import Transcriber
    from jatayu.lexicon import Lexicon

    wav = SCENE / f"{ID}.wav"
    if wav.exists():
        raise SystemExit(f"{wav} exists: the speech synthesis is not deterministic, so the audio is made once")
    sc, rng, asr = yaml.safe_load(YAML.read_text(encoding="utf-8")), random.Random(23), Transcriber(lexicon=Lexicon.load())
    want = [[e["patient"], *e["read"], "given"] for e in sc["entries"]]
    SCENE.mkdir(parents=True, exist_ok=True)
    for n in range(1, 61):
        who = {"lead": rng.choice(b2.INDIAN), "assist": rng.choice(b2.US + b2.gb_voices())}
        parts = [(int(t * b2.RATE), _speech(who[r], text)) for t, r, text in sc["lines"]]
        length = max(at + len(x) for at, x in parts) + 2 * b2.RATE
        y = np.zeros(length, np.float32)
        for at, x in parts:
            y[at:at + len(x)] += x
        kinds, snr = b2.parse_noise(sc["noise"])
        track = _noise_track(kinds[0], length, rng)
        speech = float(np.mean(np.concatenate([x for _, x in parts]) ** 2))
        y = y + track * np.sqrt(speech / (float(np.mean(track ** 2)) * 10 ** (snr / 10)))
        y *= 0.35 / float(np.abs(y).max())  # as loud as a speaker near the microphone; the browser's own gain control comes on top
        trial = Path(tempfile.mkdtemp()) / "trial.wav"
        write_wav(trial, y.astype(np.float32))
        got = read_back(trial, asr)
        print(f"try {n}: {who['lead'].id} + {who['assist'].id}: {'all right' if got == want else [g for g in got if g not in want]}", flush=True)
        if got == want:
            break
    else:
        raise SystemExit("no pair of voices is read without a mistake")
    shutil.copy(trial, wav)
    meta = {"duration_s": round(length / b2.RATE, 1), "voices": {k: v.id for k, v in who.items()}, "tries": n, "entries": sc["entries"], "wav_sha256": b2.sha256(wav), "yaml_sha256": b2.sha256(YAML)}
    (SCENE / f"{ID}.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(meta)
    return 0


def read_vitals_back(wav: Path, asr) -> list[dict]:
    """[{patient, type, value, value2}] of every vital the session engine reads from the file."""
    from datetime import datetime, timedelta

    from fastapi.testclient import TestClient

    from eval import scenes as es
    from jatayu.session.engine import Settings

    pcm = es.np.frombuffer(wav.read_bytes()[44:], "<i2")
    app = es.app_at(Path(tempfile.mkdtemp()), asr)
    engine, t0 = app.state.session_engine, datetime.now().astimezone()
    sid = engine.start(consent=True, settings=Settings(), started_at=t0)["session_id"]
    for i in range((len(pcm) + es.CHUNK - 1) // es.CHUNK):
        part = pcm[i * es.CHUNK:(i + 1) * es.CHUNK]
        engine.add_chunk(sid, i, es.wav_bytes(part), t0 + timedelta(seconds=30 * i), partial=len(part) < es.CHUNK)
    es.finish(engine, sid, [])
    v = TestClient(app).get(f"/api/sessions/{sid}").json()
    return [{"patient": f["patient"], "type": f["type"], "value": f["value"], **({"value2": f["value2"]} if f["value2"] is not None else {})}
            for f in [*v["unassigned_findings"], *[x for p in v["patients"] for x in p["findings"]]] if f["kind"] == "vital"]


def extend() -> int:
    """Round 26: the recording of round 23 (data/scenes/demo23, not changed and not re-made) followed by the lines added to the script since,
    said by the same two voices over the same noise. Tried until the whole file is read without a mistake (entries and vitals); the
    number of tries is kept."""
    import random

    import numpy as np
    import yaml

    from datagen.scenes import _noise_track, _speech, write_wav
    from eval import blind2_scenes as b2
    from jatayu.asr import Transcriber
    from jatayu.lexicon import Lexicon

    wav = SCENE / f"{ID}.wav"
    if wav.exists():
        raise SystemExit(f"{wav} exists: the speech synthesis is not deterministic, so the audio is made once")
    base = json.loads((BASE / f"{ID}.json").read_text())
    if b2.sha256(BASE / f"{ID}.wav") != base["wav_sha256"]:
        raise SystemExit("the round 23 audio differs from its hash")
    sc, rng, asr = yaml.safe_load(YAML.read_text(encoding="utf-8")), random.Random(26), Transcriber(lexicon=Lexicon.load())
    new = [ln for ln in sc["lines"] if ln[0] >= base["duration_s"]]
    voices = {v.id: v for v in b2.INDIAN + b2.US + b2.gb_voices()}
    who = {role: voices[vid] for role, vid in base["voices"].items()}
    old = np.frombuffer((BASE / f"{ID}.wav").read_bytes()[44:], "<i2").astype(np.float32) / 32768.0
    want = [[e["patient"], *e["read"], "given"] for e in sc["entries"]]
    want_v = sorted(json.dumps(x, sort_keys=True) for x in sc["vitals"])
    SCENE.mkdir(parents=True, exist_ok=True)
    for n in range(1, 31):
        parts = [(int(t * b2.RATE) - len(old), _speech(who[r], text)) for t, r, text in new]
        length = max(at + len(x) for at, x in parts) + 2 * b2.RATE
        y = np.zeros(length, np.float32)
        for at, x in parts:
            y[at:at + len(x)] += x
        kinds, snr = b2.parse_noise(sc["noise"])
        track = _noise_track(kinds[0], length, rng)
        speech = float(np.mean(np.concatenate([x for _, x in parts]) ** 2))
        y = y + track * np.sqrt(speech / (float(np.mean(track ** 2)) * 10 ** (snr / 10)))
        y *= float(np.abs(old).max()) / float(np.abs(y).max())  # as loud as the round 23 part
        trial = Path(tempfile.mkdtemp()) / "trial.wav"
        write_wav(trial, np.concatenate([old, y]).astype(np.float32))
        got, got_v = read_back(trial, asr), sorted(json.dumps({k: (float(v) if isinstance(v, (int, float)) else v) for k, v in x.items()}, sort_keys=True)
                                                   for x in read_vitals_back(trial, asr))
        want_vf = sorted(json.dumps({k: (float(v) if isinstance(v, (int, float)) else v) for k, v in json.loads(x).items()}, sort_keys=True) for x in want_v)
        ok = got == want and got_v == want_vf
        print(f"try {n}: {'all right' if ok else [g for g in got if g not in want] + [g for g in got_v if g not in want_vf]}", flush=True)
        if ok:
            break
    else:
        raise SystemExit("the added line is not read without a mistake")
    shutil.copy(trial, wav)
    meta = {"duration_s": round((len(old) + length) / b2.RATE, 1), "voices": base["voices"], "tries": n, "entries": sc["entries"],
            "vitals": sc["vitals"], "added_lines": new, "base": {"scene": "data/scenes/demo23", "wav_sha256": base["wav_sha256"]},
            "wav_sha256": b2.sha256(wav), "yaml_sha256": b2.sha256(YAML)}
    (SCENE / f"{ID}.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(meta)
    return 0


def processes(tree: Path) -> list[int]:
    out = []
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                if os.readlink(d / "cwd") == str(tree) and int(d.name) != os.getpid():
                    out.append(int(d.name))
            except OSError:
                pass
    return out


def one(n: int, out: Path, playwright: Path) -> int:
    """One run, already inside the namespace."""
    subprocess.run(["ip", "link", "set", "lo", "up"], check=True)
    links = subprocess.run(["ip", "-o", "link"], capture_output=True, text=True).stdout.strip().splitlines()
    routes = subprocess.run(["ip", "route"], capture_output=True, text=True).stdout.strip()
    try:
        socket.create_connection(("1.1.1.1", 443), timeout=3).close()
        offline = "CONNECTED"
    except OSError as exc:
        offline = f"{type(exc).__name__}"
    steps = [{"step": "Network off", "pass": len(links) == 1 and not routes and offline != "CONNECTED",
              "detail": f"only a loopback interface, no route; a connect to 1.1.1.1 fails ({offline})"}]
    tree = Path(tempfile.mkdtemp(prefix="demo-")).resolve()
    tar = subprocess.run(["git", "archive", "HEAD"], cwd=ROOT, capture_output=True, check=True).stdout
    subprocess.run(["tar", "x", "-C", str(tree)], input=tar, check=True)
    (tree / "models").symlink_to(ROOT / "models")
    scene = json.loads((SCENE / f"{ID}.json").read_text())
    out.mkdir(parents=True, exist_ok=True)
    log = out / "start.log"
    t0 = time.perf_counter()
    with log.open("w") as fh:
        subprocess.Popen(["bash", "start_demo.sh", "--no-browser", "--port", str(PORT)], cwd=tree, stdout=fh, stderr=fh, start_new_session=True)
    while "Demo running" not in log.read_text() and "FAILED" not in log.read_text() and time.perf_counter() - t0 < 120:
        time.sleep(0.2)
    started, text = time.perf_counter() - t0, log.read_text()
    steps.append({"step": "Cold start", "pass": "Demo running" in text and "FAIL" not in text, "detail": f"pre-flight and server in {started:.1f} s, {text.count('PASS')} checks passed"})
    times = {"cold_start_s": started}
    if steps[-1]["pass"]:
        shutil.copy(ROOT / "web/e2e/hands_free_demo.mjs", playwright / "hands_free_demo.mjs")
        arg = {"base": f"http://127.0.0.1:{PORT}", "tree": str(tree), "wav": str(SCENE / f"{ID}.wav"), "seconds": scene["duration_s"] + 1, "killAt": KILL_AT, "out": str(out),
               "log": str(out / "restart.log"), "python": sys.executable, "described": scene["entries"][2]["name"], "second": scene["entries"][3]["name"],
               "vitals": scene.get("vitals", [])}
        subprocess.run(["node", "hands_free_demo.mjs", json.dumps(arg)], cwd=playwright, timeout=400,
                       env={**os.environ, "PLAYWRIGHT_BROWSERS_PATH": str(playwright / "browsers"),  # round 27: Chromium's libasound
                            "LD_LIBRARY_PATH": ":".join(x for x in (str(playwright / "lib"), os.environ.get("LD_LIBRARY_PATH", "")) if x)})
        if (out / "browser.json").exists():
            b = json.loads((out / "browser.json").read_text())
            steps += b["steps"]
            times |= b["times"]
            (out / "browser.json").unlink()
    for pid in processes(tree):
        os.kill(pid, signal.SIGKILL)
    (out / "run.json").write_text(json.dumps({"run": n, "seconds": round(time.perf_counter() - t0, 1), "steps": steps, "times": {k: round(v, 2) for k, v in times.items()}}, indent=1) + "\n")
    time.sleep(1)
    shutil.rmtree(tree, ignore_errors=True)
    return 0


def report(out: Path, commit: str) -> str:
    runs = [json.loads(p.read_text()) for p in sorted(out.glob("run*/run.json"))]
    names = list(dict.fromkeys(s["step"] for r in runs for s in r["steps"]))
    cell = lambda r, n: next(("pass" if s["pass"] else "**FAIL**" for s in r["steps"] if s["step"] == n), "not reached")  # noqa: E731
    heads = " | ".join(f"Run {r['run']}" for r in runs)
    L = [f"# Demo dry runs (commit `{commit}`)", "", "Synthetic voices as the microphone, headless Chromium, no network. Not a test with a real microphone.", "",
         f"| Step | {heads} |", "|---|" + "---|" * len(runs)] + [f"| {n} | " + " | ".join(cell(r, n) for r in runs) + " |" for n in names if n != "stopped" or any(cell(r, n) != "not reached" for r in runs)]
    L += ["", f"| Time (s) | {heads} |", "|---|" + "---|" * len(runs)]
    for k, label in (("cold_start_s", "Cold start: command to server ready"), ("restart_s", "Kill to server ready again"), ("kill_to_recovered_s", "Kill to buffered audio sent"),
                     ("end_to_review_s", "**End to review screen**"), ("end_to_all_entries_s", "End to every entry on the screen")):
        L.append(f"| {label} | " + " | ".join(str(r["times"].get(k, "-")) for r in runs) + " |")
    L += ["", f"Details of run {runs[0]['run']}:", "", "| Step | What was seen |", "|---|---|"] + [f"| {s['step']} | {s['detail']} |" for s in runs[0]["steps"]]
    bad = [(r["run"], s) for r in runs for s in r["steps"] if not s["pass"]]
    L += ["", "Failures: " + ("none" if not bad else "")] + [f"- run {n}, {s['step']}: {s['detail']}" for n, s in bad]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("part", choices=["build", "extend", "run"])
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--playwright", type=Path, default=Path.home() / ".local/share/jatayu-tools/pw")  # scripts/setup_tools.sh
    ap.add_argument("--tag", default="r26-demo")
    ap.add_argument("--inside", type=int, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.part == "build":
        return build()
    if a.part == "extend":
        return extend()
    out = ROOT / "results" / a.tag
    if a.inside:
        return one(a.inside, out / f"run{a.inside}", a.playwright.resolve())
    from eval.runlog import log_run

    if any(out.glob("run*")):
        raise SystemExit(f"{out} has runs already: use another --tag")
    start = log_run(ROOT / "results", runner="scripts.demo_dry_run", split="demo, synthetic", tag=a.tag, n=a.runs)
    for n in range(1, a.runs + 1):
        print(f"== run {n}", flush=True)
        subprocess.run(["unshare", "-rn", sys.executable, "-m", "scripts.demo_dry_run", "run", "--inside", str(n), "--tag", a.tag, "--playwright", str(a.playwright)], cwd=ROOT,
                       env={**os.environ, "TZ": os.environ.get("TZ", "Asia/Kolkata")})
    (out / "report.md").write_text(report(out, start["commit"]), encoding="utf-8")
    print((out / "report.md").read_text())
    return 0 if "FAIL" not in (out / "report.md").read_text() else 1


if __name__ == "__main__":
    sys.exit(main())
