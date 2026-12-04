"""python -m scripts.wifi_off_proof [--tag r15-wifi-off]

Wi-Fi-off proof (evaluator round 15, item 6). Runs the demo flow inside a network namespace that has NO network: only
a loopback interface, no routes off the machine (`unshare -rn`, unprivileged user + network namespace). The flow uses
the real app behind a real HTTP server on 127.0.0.1, the GPU speech model, Piper read-back and the PDF:

  health -> new incident -> speech utterance (Piper dev clip) -> typed utterance -> read-back audio -> mark a missing
  field unknown -> confirm with the ticks -> FHIR-lite bundle -> PDF -> audit chain verify

Evidence, written to results/<tag>/:
  1. the namespace: its interfaces and routes (only lo; no default route);
  2. the kernel's own counters (/proc/net/snmp) before and after the flow: Ip OutNoRoutes (packets with nowhere to
     go) and Udp OutDatagrams (e.g. DNS) must not grow; Tcp ActiveOpens grows only by the flow's own localhost
     connections;
  3. a Python audit hook that logs every socket.connect / sendto / getaddrinfo with its address (connect_log.jsonl):
     every address must be 127.0.0.1;
  4. a control AFTER the flow: one deliberate connect to 1.1.1.1:443, which must fail and must show up in both the
     hook log and OutNoRoutes, so the evidence above is shown to be able to see an attempt.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ("socket.connect", "socket.sendto", "socket.sendmsg", "socket.getaddrinfo", "socket.gethostbyname")


def snmp() -> dict[str, dict[str, int]]:
    lines = Path("/proc/net/snmp").read_text().splitlines()
    out = {}
    for head, vals in zip(lines[0::2], lines[1::2]):
        proto, *keys = head.split()
        out[proto.rstrip(":")] = dict(zip(keys, map(int, vals.split()[1:])))
    return out


def _addr(args) -> str:
    for a in args:
        if isinstance(a, tuple) and a and isinstance(a[0], str):
            return f"{a[0]}:{a[1]}" if len(a) > 1 else a[0]
        if isinstance(a, str):
            return a
        if isinstance(a, bytes):
            return a.decode(errors="replace")
    return repr(args)[:80]


def session_flow(c, step) -> tuple:
    """Round 16: a whole hands-free session on the two-patient dev demo scene (python -m datagen.scenes --demo)."""
    import io
    import wave

    from jatayu.session.engine import _wav16
    import numpy as np

    with wave.open(str(ROOT / "data/scenes/dev/demo-two-patients.wav")) as w:
        audio = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    sid = step("start session (consent)", lambda: c.post("/api/sessions", json={"consent": True})).json()["session_id"]
    for i in range(0, len(audio), 16000 * 30):
        part = _wav16(audio[i:i + 16000 * 30])
        step(f"chunk {i // 480000}", lambda: c.post(f"/api/sessions/{sid}/chunks/{i // 480000}",
                                                    files={"audio": ("c.wav", io.BytesIO(part), "audio/wav")}))
    step("end session", lambda: c.post(f"/api/sessions/{sid}/end"))
    while not c.get(f"/api/sessions/{sid}/status").json()["finished"]:
        time.sleep(0.2)
    view = step("review view", lambda: c.get(f"/api/sessions/{sid}")).json()
    first = view["patients"][0]
    for e in first["entries"]:
        if e["missing_required"]:
            c.post(f"/api/incidents/{sid}/entries/{e['entry']['id']}/unknown", json={"fields": e["missing_required"]})
    step("segment audio", lambda: c.get(f"/api/sessions/{sid}/audio?start=0&end=160000"))
    step("incident timeline PDF", lambda: c.get(f"/api/sessions/{sid}/timeline.pdf"))
    step("patient bundle", lambda: c.get(f"/api/sessions/{sid}/patients/{first['patient']}/bundle"))
    pdf = step("patient PDF", lambda: c.get(f"/api/sessions/{sid}/patients/{first['patient']}/note.pdf"))
    verify = step("audit chain verify", lambda: c.get("/api/audit/verify")).json()
    return pdf, verify, sum(len(p["entries"]) for p in view["patients"]) + len(view["unassigned"])


def inside(out: Path, flow: str = "demo") -> int:
    log: list[dict] = []

    def hook(event, args):
        if event in EVENTS:
            sock = args[0] if event.startswith("socket.send") or event == "socket.connect" else None
            fam = getattr(sock, "family", None)
            if fam is not None and int(fam) == 1:  # AF_UNIX: local IPC, not network
                return
            log.append({"t": round(time.time(), 3), "event": event, "address": _addr(args[1:] if sock is not None else args)})

    subprocess.run(["ip", "link", "set", "lo", "up"], check=True)
    ns = {"links": subprocess.run(["ip", "-o", "link"], capture_output=True, text=True).stdout.strip().splitlines(),
          "routes_v4": subprocess.run(["ip", "-4", "route"], capture_output=True, text=True).stdout.strip().splitlines(),
          "routes_v6": subprocess.run(["ip", "-6", "route"], capture_output=True, text=True).stdout.strip().splitlines()}
    before = snmp()
    sys.addaudithook(hook)

    import socket
    import tempfile
    import threading

    import httpx
    import uvicorn

    from jatayu.api import create_app

    steps = []

    def step(name, fn):
        t0 = time.perf_counter()
        r = fn()
        steps.append({"step": name, "status": getattr(r, "status_code", None), "s": round(time.perf_counter() - t0, 3)})
        return r

    tmp = Path(tempfile.mkdtemp())
    app = create_app(db_path=tmp / "demo.sqlite", audio_dir=tmp / "audio", recordings_dir=tmp / "rec")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.02)
    clip = ROOT / "data/audio/tts/dev" / json.loads((ROOT / "data/audio/tts/dev.jsonl").read_text().splitlines()[0])["path"].split("/", 1)[1]
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=300) as c:
        health = step("health", lambda: c.get("/api/health")).json()
        if flow == "session":
            pdf, verify, n_entries = session_flow(c, step)
        else:
            inc = step("new incident", lambda: c.post("/api/incidents", json={"label": "Wi-Fi off"})).json()["id"]
            sp = step("speech utterance (Piper dev clip, GPU ASR)", lambda: c.post(
                "/api/utterances", data={"incident_id": inc}, files={"audio": ("a.wav", clip.read_bytes(), "audio/wav")})).json()
            ty = step("typed utterance", lambda: c.post("/api/utterances", data={"incident_id": inc,
                                                                                "text": "gave aspirin 300 PO"})).json()
            e = ty["entries"][0]
            step("read-back audio (Piper)", lambda: c.get(f"/api/incidents/{inc}/entries/{e['id']}/readback.wav"))
            step("mark unit unknown", lambda: c.post(f"/api/incidents/{inc}/entries/{e['id']}/unknown",
                                                      json={"fields": ["dose_unit"]}))
            state = c.get(f"/api/incidents/{inc}").json()
            for s in state["entries"]:
                if s["missing_required"]:
                    c.post(f"/api/incidents/{inc}/entries/{s['entry']['id']}/unknown", json={"fields": s["missing_required"]})
            for s in c.get(f"/api/incidents/{inc}").json()["entries"]:
                high = [f["code"] for f in s["entry"]["flags"] if f["severity"] == "high"]
                step(f"confirm {s['entry'].get('drug', {}).get('value') or s['entry']['kind']}",
                     lambda s=s, high=high: c.post(f"/api/incidents/{inc}/confirm",
                                                   json={"entry_ids": [s["entry"]["id"]], "acknowledged": high}))
            step("FHIR-lite bundle", lambda: c.get(f"/api/incidents/{inc}/bundle"))
            pdf = step("PDF note", lambda: c.get(f"/api/incidents/{inc}/note.pdf"))
            verify = step("audit chain verify", lambda: c.get("/api/audit/verify")).json()
            n_entries = len(sp["entries"])
    server.should_exit = True
    time.sleep(0.3)
    after = snmp()
    flow_log = list(log)

    control = {"target": "1.1.1.1:443"}  # after the flow: shows the evidence can see an attempt
    try:
        socket.create_connection(("1.1.1.1", 443), timeout=3).close()
        control["result"] = "CONNECTED (the namespace is NOT offline)"
    except OSError as exc:
        control["result"] = f"failed: {exc.__class__.__name__}: {exc}"
    after_control = snmp()
    control["hook_logged"] = any(r["address"].startswith("1.1.1.1") for r in log[len(flow_log):])
    control["out_no_routes_delta"] = after_control["Ip"]["OutNoRoutes"] - after["Ip"]["OutNoRoutes"]

    delta = {k: after[p][k] - before[p][k] for p, k in (("Ip", "OutNoRoutes"), ("Ip", "OutRequests"),
                                                        ("Tcp", "ActiveOpens"), ("Udp", "OutDatagrams"))}
    off_box = [r for r in flow_log if not r["address"].startswith(("127.0.0.1", "localhost"))]
    ok = (not off_box and delta["OutNoRoutes"] == 0 and delta["OutDatagrams"] == 0 and pdf.status_code == 200
          and verify["ok"] and all(s["status"] in (200, None) for s in steps) and not ns["routes_v4"]
          and "CONNECTED" not in control["result"] and control["hook_logged"] and control["out_no_routes_delta"] > 0)
    proof = {"pass": ok, "namespace": ns, "asr_device": health["asr_device"], "steps": steps,
             "flow": flow, "speech_transcript_entries": n_entries, "flow_socket_events": len(flow_log),
             "flow_outbound_attempts": len(off_box), "snmp_delta_during_flow": delta, "control": control,
             "pdf_bytes": len(pdf.content), "chain": verify}
    out.mkdir(parents=True, exist_ok=True)
    (out / "connect_log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
    (out / "proof.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(json.dumps({k: proof[k] for k in ("pass", "asr_device", "flow_socket_events", "flow_outbound_attempts",
                                            "snmp_delta_during_flow", "control")}, indent=1))
    return 0 if ok else 1


def report(out: Path, run: dict) -> None:
    p = json.loads((out / "proof.json").read_text())
    d = p["snmp_delta_during_flow"]
    what = ("A whole hands-free session on the two-patient **dev** demo scene (synthetic speech, siren noise)"
            if p.get("flow") == "session" else "The demo flow")
    L = [f"# Wi-Fi-off proof (`{out.name}`, commit `{run['commit']}`): **{'PASS' if p['pass'] else 'FAIL'}**", "",
         f"{what} ran inside a network namespace with no network (`unshare -rn`: only a loopback interface, no "
         "route off the machine), through the real app on 127.0.0.1 with speech on the "
         f"**{p['asr_device']}** and the PDF." + ("" if p.get("flow") == "session" else
                                                 " Input: one Piper **dev** clip and one typed sentence, with read-back."), "",
         "| Evidence | Result |", "|---|---|",
         f"| Interfaces in the namespace | {'; '.join(l.split(':')[1].strip() for l in p['namespace']['links'])} |",
         f"| IPv4 routes | {', '.join(p['namespace']['routes_v4']) or 'none (no default route)'} |",
         f"| Socket events logged during the flow (audit hook) | {p['flow_socket_events']}, all to 127.0.0.1 |",
         f"| **Outbound attempts during the flow** | **{p['flow_outbound_attempts']}** |",
         f"| Kernel: Ip OutNoRoutes / Udp OutDatagrams growth during the flow | {d['OutNoRoutes']} / {d['OutDatagrams']} |",
         f"| Kernel: Tcp ActiveOpens growth (the flow's own localhost connections) | {d['ActiveOpens']} |",
         f"| Control after the flow: connect to {p['control']['target']} | {p['control']['result']}; hook logged it: "
         f"{p['control']['hook_logged']}; OutNoRoutes +{p['control']['out_no_routes_delta']} |",
         f"| PDF | {p['pdf_bytes']} bytes |", f"| Audit chain | ok={p['chain']['ok']}, {p['chain']['checked']} rows |", "",
         "Steps:", "", "| Step | HTTP | Seconds |", "|---|---|---|"]
    L += [f"| {s['step']} | {s['status']} | {s['s']} |" for s in p["steps"]]
    L += ["", "Files: `proof.json`, `connect_log.jsonl` (every socket event with its address; the last line is the "
          "control). The on-camera checklist is `docs/wifi_off_checklist.md`."]
    (out / "report.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", default="r15-wifi-off")
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    ap.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--session", action="store_true", help="the hands-free session flow instead of the demo flow")
    a = ap.parse_args(argv)
    out = a.out / a.tag
    if a.inside:
        return inside(out, "session" if a.session else "demo")
    from eval.runlog import log_run

    split = "dev (synthetic demo scene)" if a.session else "none (Piper dev clip + typed sentence)"
    run = log_run(a.out, runner="scripts.wifi_off_proof", split=split, tag=a.tag)
    rc = subprocess.run(["unshare", "-rn", sys.executable, "-m", "scripts.wifi_off_proof", "--inside", "--tag", a.tag,
                         "--out", str(a.out), *(["--session"] if a.session else [])], cwd=ROOT, env={**os.environ, "TZ": os.environ.get("TZ", "Asia/Kolkata")}).returncode
    if (out / "proof.json").exists():
        report(out, run)
    return rc


if __name__ == "__main__":
    sys.exit(main())
