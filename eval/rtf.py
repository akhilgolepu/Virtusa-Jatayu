"""python -m eval.rtf --device cuda --tag r15-rtf-gpu      (GPU: faster-whisper small.en, int8_float16)
python -m eval.rtf --device cpu  --tag r15-rtf-cpu      (CPU only: int8, all cores)
python -m eval.rtf --summary r15-rtf r15-rtf-gpu r15-rtf-cpu

Real-time factor (evaluator round 15, item 5). RTF = processing time / clip duration (below 1 = faster than real time).
The same 20 clips on every device: Piper DEV clips (data/audio/tts/dev), picked with a fixed seed. Never a test clip.

For each clip, two times are recorded through a real HTTP server on localhost (the app's POST /api/utterances with
the clip's audio, default extractor rules):
  end_to_end  upload leaves the client -> confirm-screen payload back (decode, ASR, extraction, validation, FHIR-lite,
              audit append);
  asr         the transcriber's own timing of that request (Transcriber.transcribe), as returned in the payload.
Cold: each clip is the FIRST request of a fresh process, so the model load is inside its time (20 processes per
device). Warm: one process, one warm-up request not counted, then the 20 clips x --runs passes.
Not included: the browser's audio encoding and the screen paint. Writes timings.csv, metrics.json, report.md."""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPUTE = {"cuda": "int8_float16", "cpu": "int8"}


def clips(n: int = 20, seed: int = 15) -> list[dict]:
    """n Piper dev clips, fixed seed, sorted by utterance id (same on every device)."""
    rows = [json.loads(line) for line in (ROOT / "data/audio/tts/dev.jsonl").read_text().splitlines() if line.strip()]
    assert all(r["path"].startswith("dev/") for r in rows)
    pick = random.Random(seed).sample(rows, n)
    return sorted(pick, key=lambda r: r["utt_id"])


def _pct(xs: list[float], q: float) -> float:
    s = sorted(xs)
    return s[max(0, int(-(-q * len(s) // 1)) - 1)]  # nearest rank


def _post(client, inc: str, clip: dict) -> dict:
    wav = (ROOT / "data/audio/tts" / clip["path"]).read_bytes()
    t0 = time.perf_counter()
    r = client.post("/api/utterances", data={"incident_id": inc}, files={"audio": ("clip.wav", wav, "audio/wav")})
    dt = time.perf_counter() - t0
    r.raise_for_status()
    p = r.json()
    return {"utt_id": clip["utt_id"], "duration_s": clip["duration_s"], "end_to_end_s": round(dt, 4),
            "asr_s": round(p["asr"]["latency_s"], 4), "entries": len(p["entries"])}


def _app_client():
    """The real app behind a real uvicorn server on a free localhost port (as scripts/e2e_latency.py does)."""
    import socket
    import threading

    import httpx
    import uvicorn

    from jatayu.api import create_app

    tmp = Path(tempfile.mkdtemp())
    app = create_app(db_path=tmp / "j.sqlite", audio_dir=tmp / "audio", recordings_dir=tmp / "rec")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.02)
    client = httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=300)
    inc = client.post("/api/incidents", json={"label": "rtf"}).json()["id"]
    return client, inc, server


def _env(device: str) -> dict:
    return {**os.environ, "JATAYU_ASR_DEVICE": device, "JATAYU_ASR_COMPUTE": COMPUTE[device]}


def cold_one(index: int, n: int, seed: int) -> None:
    client, inc, server = _app_client()
    row = _post(client, inc, clips(n, seed)[index])
    server.should_exit = True
    print("COLD " + json.dumps(row), flush=True)


def hardware(device: str) -> dict:
    import ctranslate2

    cpu = next((l.split(":", 1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines()
                if l.startswith("model name")), platform.processor())
    gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
                         capture_output=True, text=True).stdout.strip() if device == "cuda" else None
    return {"device": device, "compute_type": COMPUTE[device], "cpu": cpu, "logical_cpus": os.cpu_count(),
            "gpu": gpu, "ctranslate2": ctranslate2.__version__, "asr_model": "faster-whisper-small.en",
            "extractor": "rules", "python": platform.python_version()}


def measure(device: str, tag: str, n: int, seed: int, runs: int, out: Path) -> dict:
    from eval.runlog import log_run

    start = log_run(out, runner="eval.rtf", split="dev (Piper clips)", tag=tag, device=device, clips=n, runs=runs)
    chosen = clips(n, seed)
    rows = []
    for i in range(n):  # cold: fresh process per clip
        p = subprocess.run([sys.executable, "-m", "eval.rtf", "--cold-one", str(i), "--clips", str(n), "--seed", str(seed)],
                           cwd=ROOT, env=_env(device), capture_output=True, text=True, timeout=600)
        line = next((l for l in p.stdout.splitlines() if l.startswith("COLD ")), None)
        if line is None:
            raise RuntimeError(f"cold run {i} failed: {p.stderr[-2000:]}")
        rows.append({"phase": "cold", "run": 0, **json.loads(line[5:])})
    p = subprocess.run([sys.executable, "-m", "eval.rtf", "--warm", "--clips", str(n), "--seed", str(seed),
                        "--runs", str(runs)], cwd=ROOT, env=_env(device), capture_output=True, text=True, timeout=3600)
    warm = [json.loads(l[5:]) for l in p.stdout.splitlines() if l.startswith("WARM ")]
    if len(warm) != n * runs:
        raise RuntimeError(f"warm runs failed: {p.stderr[-2000:]}")
    rows += [{"phase": "warm", **r} for r in warm]
    for r in rows:
        r["rtf_end_to_end"] = round(r["end_to_end_s"] / r["duration_s"], 4)
        r["rtf_asr"] = round(r["asr_s"] / r["duration_s"], 4)
    d = out / tag
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "timings.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    m = {"commit": start["commit"], "label": "DEV (Piper clips)", "hardware": hardware(device),
         "clips": [c["utt_id"] for c in chosen], "clip_seconds_total": round(sum(c["duration_s"] for c in chosen), 2),
         "clip_seconds_median": round(statistics.median(c["duration_s"] for c in chosen), 2), "warm_runs_per_clip": runs}
    for phase in ("cold", "warm"):
        sel = [r for r in rows if r["phase"] == phase]
        m[phase] = {"n": len(sel), **{f"{k}_{s}": round(f([r[k] for r in sel]), 4)
                                       for k in ("rtf_end_to_end", "rtf_asr", "end_to_end_s", "asr_s")
                                       for s, f in (("p50", statistics.median), ("p95", lambda xs: _pct(xs, 0.95)))}}
    (d / "metrics.json").write_text(json.dumps(m, indent=2) + "\n")
    return m


def warm(n: int, seed: int, runs: int) -> None:
    client, inc, server = _app_client()
    chosen = clips(n, seed)
    _post(client, inc, chosen[0])  # warm-up: model load, not counted
    for run in range(1, runs + 1):
        for c in chosen:
            print("WARM " + json.dumps({"run": run, **_post(client, inc, c)}), flush=True)
    server.should_exit = True


def summary(tag: str, parts: list[str], out: Path) -> None:
    ms = {p: json.loads((out / p / "metrics.json").read_text()) for p in parts}
    first = next(iter(ms.values()))
    L = [f"# Real-time factor (`{tag}`): DEV (Piper clips)", "",
         f"The same {len(first['clips'])} Piper **dev** clips on every device ({first['clip_seconds_total']} s of audio, "
         f"median {first['clip_seconds_median']} s per clip), faster-whisper small.en, extractor rules, through a real "
         "HTTP server on localhost. RTF = processing time / clip duration (lower is faster; below 1 = faster than "
         "real time). **Cold** = the clip is the first request of a fresh process (model load included; one process per "
         f"clip). **Warm** = one process after a warm-up request, {first['warm_runs_per_clip']} passes over the clips. "
         "Browser audio encoding and screen paint are not included. Not a headline: synthetic voices, dev split.", "",
         "| Device (compute type) | Phase | n | RTF end-to-end p50 / p95 | RTF ASR-only p50 / p95 | End-to-end s p50 / p95 | ASR s p50 / p95 |",
         "|---|---|---|---|---|---|---|"]
    for p, m in ms.items():
        h = m["hardware"]
        dev = f"{'GPU ' + (h['gpu'] or '') if h['device'] == 'cuda' else 'CPU only, ' + h['cpu']} ({h['compute_type']})"
        for phase in ("cold", "warm"):
            x = m[phase]
            L.append(f"| {dev} | {phase} | {x['n']} | {x['rtf_end_to_end_p50']:.3f} / {x['rtf_end_to_end_p95']:.3f} | "
                     f"{x['rtf_asr_p50']:.3f} / {x['rtf_asr_p95']:.3f} | {x['end_to_end_s_p50']:.3f} / "
                     f"{x['end_to_end_s_p95']:.3f} | {x['asr_s_p50']:.3f} / {x['asr_s_p95']:.3f} |")
    L += ["", "Hardware: " + "; ".join(f"`{p}`: {json.dumps(m['hardware'])}" for p, m in ms.items()), "",
          "Clips: " + ", ".join(first["clips"]), "", "Raw: `timings.csv` in each part's folder; commits: "
          + ", ".join(f"{p} {m['commit']}" for p, m in ms.items()) + "."]
    d = out / tag
    d.mkdir(parents=True, exist_ok=True)
    (d / "report.md").write_text("\n".join(L) + "\n")
    (d / "metrics.json").write_text(json.dumps({p: {k: m[k] for k in ("hardware", "cold", "warm", "commit")}
                                                for p, m in ms.items()}, indent=2) + "\n")
    print("\n".join(L))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--device", choices=sorted(COMPUTE))
    ap.add_argument("--tag")
    ap.add_argument("--clips", type=int, default=20)
    ap.add_argument("--seed", type=int, default=15)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    ap.add_argument("--cold-one", type=int, help=argparse.SUPPRESS)
    ap.add_argument("--warm", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--summary", nargs="+", metavar=("TAG", "PART"))
    a = ap.parse_args(argv)
    if a.cold_one is not None:
        cold_one(a.cold_one, a.clips, a.seed)
    elif a.warm:
        warm(a.clips, a.seed, a.runs)
    elif a.summary:
        summary(a.summary[0], a.summary[1:], a.out)
    else:
        if not (a.device and a.tag):
            ap.error("--device and --tag are required")
        m = measure(a.device, a.tag, a.clips, a.seed, a.runs, a.out)
        print(json.dumps({k: m[k] for k in ("cold", "warm")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
