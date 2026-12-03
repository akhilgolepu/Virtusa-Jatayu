"""python -m scripts.remote_record_server [--port 8020] [--root data]

Remote voice collection (evaluator round 14): a SEPARATE minimal server, bound to 127.0.0.1 on its own port and meant
to be reached only through a Cloudflare quick tunnel (docs/remote_collection.md). It exposes exactly three routes:

  GET  /r/<token>          the recording page (consent first, then one prompt at a time)
  GET  /r/<token>/prompts  the invite's remaining prompts, in order
  POST /r/<token>/upload   one clip for one prompt

Nothing else: no incidents, audit log, speech recognition, PDF or main API; no API docs, no CORS, no static files or
directory listing; no request logging (no IP address is ever recorded). Uploads: webm/opus, mp4/aac (iOS Safari) or
wav, at most 5 MB, 0.5-30 s, content type and file signature checked, rate-limited per token, converted by ffmpeg to
16 kHz mono 16-bit WAV and stored through scripts/import_real.add_clip (the existing SHA-256 manifest), with the
original codec and the device type. Test-split uploads are SEALED: no speech recognition, no transcript, no per-clip
result and no playback; the response only says whether the clip was stored. start_demo.sh never starts this server,
and the demo pre-flight fails while it (or a tunnel) is running."""
from __future__ import annotations

import argparse
import sys
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile  # module level: FastAPI resolves these annotations
from fastapi.responses import HTMLResponse

from jatayu import config

PORT = 8020
MAX_BODY = 6 * 1024 * 1024  # the 5 MB clip plus the form fields
CONTENT_TYPES = {"audio/webm": "webm", "video/webm": "webm", "audio/mp4": "mp4", "audio/x-m4a": "mp4",
                 "audio/m4a": "mp4", "audio/aac": "mp4", "audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav",
                 "audio/vnd.wave": "wav"}
CODECS = {"webm": {"opus"}, "mp4": {"aac"}, "wav": {"pcm_s16le", "pcm_s24le", "pcm_f32le", "pcm_u8"}}
SECURITY_HEADERS = [
    (b"cache-control", b"no-store"),
    (b"referrer-policy", b"no-referrer"),
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"permissions-policy", b"microphone=(self), camera=(), geolocation=()"),
    (b"content-security-policy", b"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                                 b"connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'"),
]


def _family(data: bytes) -> str | None:
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if data[4:8] == b"ftyp":
        return "mp4"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    return None


class Guard:
    """Pure ASGI wrapper: a POST must declare its size (no chunked bodies) and stay under MAX_BODY; every response gets
    the security headers. It reads nothing about the client (no address, no user agent)."""

    def __init__(self, app, max_body: int = MAX_BODY):
        self.app, self.max_body = app, max_body

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def send_with_headers(msg):
            if msg["type"] == "http.response.start":
                msg = {**msg, "headers": [*msg.get("headers", []), *SECURITY_HEADERS]}
            await send(msg)

        if scope["method"] == "POST":
            length = dict(scope["headers"]).get(b"content-length")
            status = 411 if length is None else 413 if int(length) > self.max_body else None
            if status:
                body = b'{"detail":"upload too large"}' if status == 413 else b'{"detail":"length required"}'
                await send_with_headers({"type": "http.response.start", "status": status,
                                         "headers": [(b"content-type", b"application/json")]})
                await send_with_headers({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send_with_headers)


def create_remote_app(root: Path = config.DATA_DIR, *, min_interval_s: float = 1.5, max_per_hour: int = 240):
    # max_per_hour: upload attempts per token per hour. An invite holds up to 90 sentences (plus resubmits), so the
    # cap must sit well above that; a token can never store more than its assigned prompts anyway (409 after one each).
    from jatayu.corpus import CorpusStore
    from scripts import import_real
    from scripts import remote_invites as ri

    root = Path(root)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    attempts: dict[str, deque] = defaultdict(deque)
    rate_lock = threading.Lock()
    token_locks: dict[str, threading.Lock] = defaultdict(threading.Lock)

    def live(token: str) -> dict:
        inv = ri.find(root, token)
        if inv is None:
            raise HTTPException(404, "this link is not valid, has expired or was closed")
        return inv

    def prompts_of(inv: dict) -> list[dict]:
        all_prompts = CorpusStore(root / "recordings").prompts()
        return [all_prompts[pid] for pid in inv["prompt_ids"] if pid in all_prompts]

    def done(inv: dict) -> set[str]:
        rows = import_real._rows(root / "real" / inv["split"] / "manifest.jsonl")
        return {r.get("prompt_id") for r in rows if r["speaker"] == inv["speaker"]}

    def rate_ok(key: str) -> bool:
        t = time.monotonic()
        with rate_lock:
            q = attempts[key]
            while q and t - q[0] > 3600:
                q.popleft()
            if (q and t - q[-1] < min_interval_s) or len(q) >= max_per_hour:
                return False
            q.append(t)
            return True

    @app.get("/r/{token}", response_class=HTMLResponse)
    def page(token: str):
        if ri.find(root, token) is None:
            return HTMLResponse(INVALID, status_code=404)
        return HTMLResponse(PAGE.replace("{{ACCENTS}}", "".join(f"<option>{a}</option>" for a in ri.ACCENTS)))

    @app.get("/r/{token}/prompts")
    def prompts(token: str):
        inv = live(token)
        submitted = done(inv)
        mine = prompts_of(inv)
        return {"total": len(mine), "done": sum(p["prompt_id"] in submitted for p in mine),
                "prompts": [{"prompt_id": p["prompt_id"], "text": p["text"]} for p in mine
                            if p["prompt_id"] not in submitted]}

    @app.post("/r/{token}/upload")
    def upload(token: str, prompt_id: str = Form(...), consent: str = Form(""), device: str = Form(""),
                     noise: str = Form(""), accent: str = Form(""), audio: UploadFile = File(...)):
        inv = live(token)
        if consent != "yes":
            raise HTTPException(403, "consent is required before recording")
        if device not in ("", *ri.DEVICES) or noise not in ("", *ri.NOISE) or accent not in ("", *ri.ACCENTS):
            raise HTTPException(422, "unknown metadata value")
        prompt = next((p for p in prompts_of(inv) if p["prompt_id"] == prompt_id), None)
        if prompt is None or prompt.get("split") != inv["split"]:
            raise HTTPException(403, "not a prompt of this invite")
        if not rate_ok(inv["token_sha256"]):
            raise HTTPException(429, "too many uploads; wait a moment")
        family = CONTENT_TYPES.get((audio.content_type or "").split(";")[0].strip().lower())
        if family is None:
            raise HTTPException(415, "send webm, mp4 or wav audio")
        data = audio.file.read(import_real.MAX_BYTES + 1)  # sync handler: runs in the thread pool
        if len(data) > import_real.MAX_BYTES:
            raise HTTPException(413, "clip over 5 MB")
        if _family(data) != family:
            raise HTTPException(415, "the file is not the audio type it claims to be")
        with token_locks[inv["token_sha256"]]:
            if prompt_id in done(inv):
                raise HTTPException(409, "this sentence is already recorded")
            try:
                wav, info = import_real.convert(data)
            except import_real.ClipRejected as exc:
                raise HTTPException(422, str(exc)) from exc
            if info["codec"] not in CODECS[family]:
                raise HTTPException(415, f"{family} audio must be {'/'.join(sorted(CODECS[family]))}")
            try:  # sealed: stored only, never transcribed, never played, nothing returned about its content
                row = import_real.add_clip(inv["split"], inv["speaker"], wav, reference=prompt["text"], root=root,
                                           source="remote", extra={"prompt_id": prompt_id,
                                                                   "entries": prompt.get("entries", []),
                                                                   "codec": info["codec"], "container": family,
                                                                   "device": device or None, "noise": noise or None,
                                                                   "accent": accent or None})
            except PermissionError as exc:
                raise HTTPException(410, "the collection is closed") from exc
            if row is None:
                raise HTTPException(409, "this audio was already received")

            def consent_once(invites):
                for i in invites:
                    if i["token_sha256"] == inv["token_sha256"] and not i.get("consented_at"):
                        i["consented_at"] = ri.now().isoformat()
                        i["meta"] = {"device": device or None, "noise": noise or None, "accent": accent or None}

            ri.update(root, consent_once)
        return {"ok": True, "remaining": len(prompts_of(inv)) - len(done(inv))}

    return Guard(app)


INVALID = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport"
content="width=device-width, initial-scale=1"><title>Scribe108 recording</title></head><body style="font:17px/1.5
system-ui,sans-serif;max-width:560px;margin:40px auto;padding:0 16px"><h1 style="font-size:22px">Link not valid</h1>
<p>This recording link is not valid, has expired or was closed. Please ask the person who sent it for a new one.</p>
</body></html>"""

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Scribe108 recording</title>
<style>
:root { --ink:#141210; --muted:#6b6863; --rule:#c9c5bd; --paper:#f6f4ef; --card:#ecebe5; --red:#c2261b; }
* { box-sizing: border-box; }
body { margin: 0; font: 400 17px/1.5 system-ui, sans-serif; color: var(--ink); background: var(--paper); }
main { max-width: 600px; margin: 0 auto; padding: 24px 16px 48px; }
h1 { font-size: 22px; margin: 0 0 12px; }
.card { background: var(--card); border: 1px solid var(--rule); border-radius: 14px; padding: 18px; margin: 14px 0; }
.label { font-size: 12px; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); }
.say { font-size: 24px; font-weight: 600; line-height: 1.35; overflow-wrap: anywhere; }
ul { padding-left: 20px; margin: 8px 0; } li { margin: 6px 0; }
label.tick { display: flex; gap: 10px; align-items: flex-start; font-weight: 600; margin: 14px 0; }
label.tick input { width: 22px; height: 22px; margin-top: 2px; flex: none; }
select { font: 400 16px system-ui, sans-serif; padding: 8px; border-radius: 8px; border: 1px solid var(--rule);
         width: 100%; background: #fff; color: var(--ink); }
.grid { display: grid; gap: 10px; }
.row { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 14px; }
button { font: 600 17px system-ui, sans-serif; padding: 14px 22px; border-radius: 999px; border: 1px solid var(--ink);
         background: transparent; color: var(--ink); min-height: 48px; }
button.primary { background: var(--ink); color: var(--paper); }
button.rec { background: var(--red); border-color: var(--red); color: #fff; }
button:disabled { opacity: .4; }
.meter { height: 10px; border-radius: 6px; background: #ddd8cf; overflow: hidden; margin-top: 14px; }
.meter div { height: 100%; width: 0; background: var(--ink); transition: width 60ms linear; }
.muted { color: var(--muted); font-size: 14px; }
.err { color: var(--red); font-weight: 600; }
[hidden] { display: none !important; }
</style></head>
<body><main>
<section id="consent">
  <h1>Record sentences for Scribe108</h1>
  <p>Scribe108 is a student project: an offline voice scribe for ambulance medication notes. It is a
  decision-support demo, not a clinical device. We are testing how well its speech recognition copes with real voices.</p>
  <div class="card">
    <div class="label">Before you start</div>
    <ul>
      <li><b>What is recorded:</b> your voice reading the sentences shown, one at a time, about 30 sentences
      (about 10 minutes). Nothing else: no name, no email, and we do not keep your IP address.</li>
      <li><b>What it is used for:</b> only to evaluate Scribe108's speech recognition.</li>
      <li><b>Where it goes:</b> the audio passes through a Cloudflare tunnel (encrypted, HTTPS) straight to our
      laptop, and stays on our machine. It is not shared or uploaded anywhere else.</li>
      <li><b>Deletion:</b> to have your recordings deleted, send us this invite link. It identifies your
      recordings, not you.</li>
      <li>The sentences are invented; none is about a real patient.</li>
    </ul>
  </div>
  <div class="card grid">
    <div class="label">Optional</div>
    <select id="device" aria-label="Device"><option value="">Device (optional)</option><option value="phone">Phone</option><option value="laptop">Laptop</option></select>
    <select id="noise" aria-label="Surroundings"><option value="">Surroundings (optional)</option><option value="quiet">Quiet</option><option value="noisy">Noisy</option></select>
    <select id="accent" aria-label="English accent"><option value="">English accent (optional)</option>{{ACCENTS}}</select>
  </div>
  <label class="tick"><input type="checkbox" id="agree"> I agree to record my voice under these terms.</label>
  <div class="row"><button class="primary" id="start" disabled>Start</button></div>
</section>
<section id="rec" hidden>
  <div class="label" id="progress"></div>
  <div class="card"><div class="label">Read aloud, as written</div><div class="say" id="say"></div></div>
  <div class="meter" aria-hidden="true"><div id="level"></div></div>
  <div class="row">
    <button class="rec" id="record">&#9679; Record</button>
    <button id="retake" hidden>Retake</button>
    <button class="primary" id="submit" hidden>Submit</button>
  </div>
  <p class="muted" id="hint">Press Record, read the sentence, press Stop. You can retake before you submit.</p>
  <p class="err" id="err" role="alert"></p>
</section>
<section id="done" hidden><h1>All done. Thank you!</h1><p>You can close this page.</p></section>
</main>
<script>
const $ = (id) => document.getElementById(id);
const base = location.pathname.replace(/\\/$/, "");
let queue = [], total = 0, doneCount = 0, stream = null, rec = null, chunks = [], blob = null, timer = null, mime = "";
$("agree").onchange = () => ($("start").disabled = !$("agree").checked);
function pickMime() {
  for (const m of ["audio/webm;codecs=opus", "audio/mp4", "audio/webm"]) {
    if (window.MediaRecorder && MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(m)) return m;
  }
  return "";
}
async function load() {
  const r = await fetch(base + "/prompts", { cache: "no-store" });
  if (!r.ok) { document.body.innerHTML = "<main><h1>Link not valid</h1><p>This link is not valid, has expired or was closed.</p></main>"; return; }
  const j = await r.json();
  queue = j.prompts; total = j.total; doneCount = j.done;
  show();
}
function show() {
  blob = null; $("err").textContent = "";
  if (!queue.length) { $("rec").hidden = true; $("done").hidden = false; return; }
  $("progress").textContent = `Sentence ${doneCount + 1} of ${total}`;
  $("say").textContent = queue[0].text;
  $("record").hidden = false; $("record").textContent = "\\u25CF Record"; $("record").disabled = false;
  $("retake").hidden = true; $("submit").hidden = true;
}
async function meter() {
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const an = ctx.createAnalyser(); an.fftSize = 1024;
  ctx.createMediaStreamSource(stream).connect(an);
  const buf = new Float32Array(an.fftSize);
  const tick = () => {
    an.getFloatTimeDomainData(buf);
    let s = 0; for (const v of buf) s += v * v;
    $("level").style.width = Math.min(100, Math.sqrt(s / buf.length) * 400) + "%";
    requestAnimationFrame(tick);
  };
  tick();
}
$("start").onclick = async () => {
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (e) { $("err").textContent = "Microphone not available. Allow microphone access and reload."; $("consent").hidden = true; $("rec").hidden = false; return; }
  mime = pickMime();
  meter();
  $("consent").hidden = true; $("rec").hidden = false;
  load();
};
function stop() { if (rec && rec.state === "recording") rec.stop(); clearTimeout(timer); }
$("record").onclick = () => {
  if (rec && rec.state === "recording") { stop(); return; }
  chunks = []; blob = null; $("err").textContent = "";
  rec = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
  rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  rec.onstop = () => {
    blob = new Blob(chunks, { type: (rec.mimeType || mime || "audio/webm").split(";")[0] });
    $("record").hidden = true; $("retake").hidden = false; $("submit").hidden = false;
  };
  rec.start();
  $("record").textContent = "\\u25A0 Stop";
  timer = setTimeout(stop, 29000);
};
$("retake").onclick = () => { blob = null; show(); };
$("submit").onclick = async () => {
  if (!blob) return;
  $("submit").disabled = true; $("retake").disabled = true;
  const ext = blob.type.includes("mp4") ? "mp4" : blob.type.includes("wav") ? "wav" : "webm";
  const f = new FormData();
  f.append("prompt_id", queue[0].prompt_id); f.append("consent", "yes");
  f.append("device", $("device").value); f.append("noise", $("noise").value); f.append("accent", $("accent").value);
  f.append("audio", blob, "clip." + ext);
  try {
    const r = await fetch(base + "/upload", { method: "POST", body: f });
    const j = await r.json().catch(() => ({}));
    if (r.ok || r.status === 409) { queue.shift(); doneCount += 1; show(); }
    else if (r.status === 429) { $("err").textContent = "Too many uploads in a short time. Your take is kept: wait a few seconds, then press Submit again."; }
    else { $("err").textContent = (j.detail || "Upload failed") + ". Please retake."; }
  } catch (e) { $("err").textContent = "Network problem. Please try Submit again."; }
  $("submit").disabled = false; $("retake").disabled = false;
};
</script></body></html>
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--root", type=Path, default=config.DATA_DIR)
    ap.add_argument("--max-per-hour", type=int, default=240, help="upload attempts per link per hour")
    args = ap.parse_args(argv)
    import uvicorn

    print(f"remote recording server on http://127.0.0.1:{args.port} (root {args.root}); "
          f"expose it with: cloudflared tunnel --url http://127.0.0.1:{args.port}", flush=True)
    uvicorn.run(create_remote_app(args.root, max_per_hour=args.max_per_hour), host="127.0.0.1", port=args.port, access_log=False,
                log_level="warning", proxy_headers=False, server_header=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
