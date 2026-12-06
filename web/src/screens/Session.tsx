import { useCallback, useEffect, useRef, useState } from "preact/hooks";
import { ApiError } from "../api";
import { link, navigate } from "../router";
import { sessions, type Consent, type Status } from "../session/api";
import { buffered, localIso, Recorder, uploadBuffered } from "../session/capture";
import { judge, listMics, levelDb, PcmTap, playOnce, describeMicError, type Check, type Mic, type MicProblem } from "../session/mic";

const KEY = "scribe108-session";
const stored = () => { try { return localStorage.getItem(KEY) ?? ""; } catch { return ""; } };
const store = (v: string) => { try { v ? localStorage.setItem(KEY, v) : localStorage.removeItem(KEY); } catch { /* ignore */ } };
const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const isProblem = (e: unknown): e is MicProblem => !!e && typeof e === "object" && "kind" in e && "message" in e;
const explain = (e: unknown) => (e instanceof ApiError ? `${e.status}: ${e.message}` : isProblem(e) ? e.message : e instanceof Error ? e.message : "Something went wrong.");

type Phase = "loading" | "idle" | "recording" | "interrupted" | "ending";

/** Hands-free mode: Start at the scene, End at the hospital. */
export function Session() {
  const [phase, setPhase] = useState<Phase>("loading");
  const [consent, setConsent] = useState<Consent | null>(null);
  const [retention, setRetention] = useState("keep");
  const [alertOn, setAlertOn] = useState(false);
  const [status, setStatus] = useState<Status | null>(null);
  const [seconds, setSeconds] = useState(0);
  const [waiting, setWaiting] = useState(0);
  const [error, setError] = useState("");
  const [past, setPast] = useState<{ id: string; label: string | null; started_at: string }[]>([]);
  const sid = useRef(stored());
  const rec = useRef<Recorder | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const busy = useRef(false);
  const base = useRef(0); // seconds already stored before a resume
  const [mics, setMics] = useState<Mic[]>([]);
  const [micId, setMicId] = useState("");
  const [meter, setMeter] = useState<{ db: number; on: boolean }>({ db: -100, on: false });
  const [check, setCheck] = useState<Check | null>(null);
  const [micNote, setMicNote] = useState<{ tone: "ok" | "warn" | "bad"; text: string } | null>(null);
  const [testing, setTesting] = useState("");
  const [conv, setConv] = useState("");
  const tap = useRef<PcmTap | null>(null);
  const last = useRef(-100);
  const collect = useRef<Float32Array[] | null>(null);

  useEffect(() => {
    sessions.consent().then(setConsent).catch(() => setError("Could not reach the local server."));
    sessions.list().then(setPast).catch(() => {});
    if (!sid.current) { setPhase("idle"); return; }
    sessions.status(sid.current).then(async (s) => {
      if (s.ended) { store(""); sid.current = ""; setPhase("idle"); return; }
      setStatus(s); setWaiting(await buffered(sid.current)); setPhase("interrupted");
    }).catch(() => { setError("A session was open but its status could not be read."); setPhase("interrupted"); });
  }, []);

  const refreshMics = useCallback(async () => {
    const list = await listMics().catch(() => []);
    setMics(list);
    setMicId((cur) => {
      if (cur && !list.some((m) => m.id === cur)) {
        setMicNote({ tone: "bad", text: "The selected microphone was disconnected. Choose another one from the list." });
        void stopMeter();
        return "";
      }
      return cur;
    });
    if (list.length === 0) setMicNote({ tone: "bad", text: "No microphone found. Plug one in, then press Check microphone." });
  }, []);

  useEffect(() => {
    void refreshMics();
    navigator.mediaDevices?.addEventListener?.("devicechange", refreshMics);
    return () => { navigator.mediaDevices?.removeEventListener?.("devicechange", refreshMics); void stopMeter(); };
  }, [refreshMics]);

  async function stopMeter() {
    const t = tap.current; tap.current = null;
    if (t) await t.stop();
    setMeter({ db: -100, on: false });
  }

  async function startMeter(): Promise<boolean> {
    await stopMeter();
    const t = new PcmTap((f) => { last.current = levelDb(f); collect.current?.push(f.slice()); }, (p) => { setMicNote({ tone: "bad", text: p.message }); void stopMeter(); }, micId || undefined);
    try {
      await t.start();
    } catch (e) {
      setMicNote({ tone: "bad", text: (isProblem(e) ? e : describeMicError(e)).message });
      return false;
    }
    tap.current = t; setMeter({ db: -100, on: true });
    await refreshMics(); // labels are available now that permission was given
    if (!micId && t.deviceId) setMicId(t.deviceId);
    setMicNote({ tone: "ok", text: `Microphone open: ${t.deviceLabel || "default"}. Audio path: ${t.conversion}.` });
    return true;
  }

  useEffect(() => {
    if (!meter.on) return;
    const id = setInterval(() => setMeter({ db: last.current, on: true }), 100);
    return () => clearInterval(id);
  }, [meter.on]);

  async function recordTest() {
    setCheck(null);
    if (!tap.current && !(await startMeter())) return;
    const t = tap.current!;
    const frames: Float32Array[] = [];
    collect.current = frames;
    for (let s = 5; s > 0; s--) { setTesting(`Speak now: ${s} s`); await new Promise((r) => setTimeout(r, 1000)); }
    collect.current = null; setTesting("");
    const conversion = t.conversion, label = t.deviceLabel;
    await stopMeter();
    let samples: Float32Array | null = new Float32Array(frames.reduce((n, f) => n + f.length, 0));
    let at = 0; for (const f of frames) { samples.set(f, at); at += f.length; }
    const j = judge(samples);
    setCheck({ seconds: samples.length / 16000, conversion, label, ...j });
    if (j.tone !== "bad") { setTesting("Playing it back…"); await playOnce(samples).catch(() => {}); setTesting(""); }
    samples = null; // the test recording is dropped here: never stored, never sent
  }

  useEffect(() => {
    if (phase !== "recording") return;
    const tick = setInterval(() => setSeconds(base.current + (rec.current?.samples ?? 0) / 16000), 500);
    const poll = setInterval(() => {
      rec.current?.upload();
      sessions.status(sid.current).then(setStatus).catch(() => {});
      buffered(sid.current).then(setWaiting).catch(() => {});
    }, 2000);
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    addEventListener("beforeunload", warn);
    return () => { clearInterval(tick); clearInterval(poll); removeEventListener("beforeunload", warn); };
  }, [phase]);

  const openConsent = useCallback(() => { if (phase === "idle" && consent) { setError(""); dialog.current?.showModal(); } }, [phase, consent]);

  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => {
      const tag = (ev.target as HTMLElement).tagName;
      if (ev.code === "Space" && !ev.repeat && !["INPUT", "TEXTAREA", "SELECT", "BUTTON", "A"].includes(tag) && !document.querySelector("dialog[open]")) {
        ev.preventDefault(); openConsent(); // Space starts; ending needs the End button
      }
    };
    addEventListener("keydown", onKey);
    return () => removeEventListener("keydown", onKey);
  }, [openConsent]);

  async function record(next: number, chunkSeconds: number) {
    await stopMeter();
    const r = new Recorder(sid.current, next, chunkSeconds * 16000, setError, (p) => {
      rec.current = null; setPhase("interrupted"); setError(`${p.message} Choose a microphone, then press Resume recording.`);
      buffered(sid.current).then(setWaiting).catch(() => {}); void refreshMics();
    }, micId || undefined);
    await r.start();
    rec.current = r; setSeconds(base.current); setPhase("recording"); setConv(r.conversion);
  }

  async function start() {
    if (busy.current) return;
    busy.current = true;
    dialog.current?.close(); setError("");
    try {
      // open the microphone before creating the session, so a refusal leaves nothing behind
      await stopMeter();
      const probe = new PcmTap(() => {}, () => {}, micId || undefined);
      await probe.start();
      await probe.stop();
      const s = await sessions.start({ retention, silent_dose_alert: alertOn, started_at: localIso(new Date()) });
      sid.current = s.session_id; store(s.session_id); setStatus(null); base.current = 0;
      await record(0, s.chunk_seconds);
    } catch (e) {
      setError(`Could not start: ${explain(e)}`);
      if (sid.current) setPhase("interrupted");
    } finally { busy.current = false; }
  }

  async function resume() {
    setError("");
    try {
      await uploadBuffered(sid.current, null, true); // what was buffered before the reload, in order
      const s = await sessions.status(sid.current);
      base.current = s.received_s;
      await record(s.next_index, consent?.chunk_seconds ?? 30);
      setWaiting(0);
    } catch (e) { setError(`Could not resume: ${explain(e)}`); }
  }

  async function end() {
    setError("");
    const from = phase;
    setPhase("ending");
    try {
      if (rec.current) { await rec.current.stop(); rec.current = null; } else await uploadBuffered(sid.current, null, true);
      await sessions.end(sid.current);
      const id = sid.current;
      store(""); sid.current = "";
      navigate(`/session/${id}`);
    } catch (e) {
      setError(`Could not end: ${explain(e)}. The audio is kept on this device; try End again.`);
      setPhase(from === "recording" ? "interrupted" : from);
    }
  }

  return (
    <div class="stack" style={{ maxWidth: "46rem" }}>
      <h2>Hands-free incident</h2>
      <div class="card recorder">
        <span class="label">
          {phase === "recording" ? <><span class="live-dot" /> recording everything said</> : phase === "ending" ? "sending the last audio…"
            : phase === "interrupted" ? "interrupted: not recording" : "not recording"}
        </span>
        <div class="timer" data-live={phase === "recording"}>{clock(phase === "idle" ? 0 : seconds)}</div>
        <div class="row">
          {phase === "idle" && <button class="btn btn-record btn-big" onClick={openConsent} disabled={!consent}>● Start <kbd>Space</kbd></button>}
          {phase === "interrupted" && <button class="btn btn-record btn-big" onClick={resume}>● Resume recording</button>}
          {(phase === "recording" || phase === "interrupted" || phase === "ending") &&
            <button class="btn btn-primary btn-big" onClick={end} disabled={phase === "ending"} data-state={phase === "ending" ? "loading" : undefined}>■ End</button>}
        </div>
        {phase === "idle" && <p class="muted" id="say-reminder">Say the patient, the drug, the dose, the route, and “given”.</p>}
        {phase === "idle" && (
          <div class="row">
            <span class="label">Audio after review</span>
            <div class="seg" role="group" aria-label="Audio retention">
              <button aria-pressed={retention === "keep"} onClick={() => setRetention("keep")}>keep</button>
              <button aria-pressed={retention === "delete_after_review"} onClick={() => setRetention("delete_after_review")}>delete, keep hashes</button>
            </div>
            <label class="check"><input type="checkbox" checked={alertOn} onChange={(e) => setAlertOn((e.target as HTMLInputElement).checked)} />
              <span>Silent on-screen dose alert</span></label>
          </div>
        )}
        {phase === "interrupted" && <p class="banner" data-tone="bad">
          This session was interrupted (reload, crash or the microphone was lost). {waiting} buffered slice{waiting === 1 ? "" : "s"} on this device will be sent first.
          Nothing said while the microphone was off was recorded.</p>}
        {status && phase !== "idle" && (
          <p class="label" aria-label="processing status">
            {status.chunks} chunk{status.chunks === 1 ? "" : "s"} stored · {clock(status.processed_s)} processed · backlog {status.backlog_s.toFixed(0)} s ·
            {" "}{status.segments} segments{status.beam === 1 ? " · behind: faster decoding" : ""}{waiting > 60 ? " · waiting to upload" : ""}
          </p>
        )}
        {status?.alerts?.map((a) => (
          <p key={a.entry_id} class="banner" data-tone="bad" role="status">▲ Check dose: {a.drug ?? "unknown drug"} · {a.patient ? `patient ${a.patient.slice(1)}` : "patient unassigned"} · {a.codes.join(", ").replaceAll("_", " ")}</p>
        ))}
        {error && <p role="alert" class="banner" data-tone="bad">{error}</p>}
        {phase === "recording" && conv && <p class="label">Audio path: {conv}</p>}
      </div>

      {(phase === "idle" || phase === "interrupted") && (
        <div class="card stack" aria-label="Microphone check">
          <span class="label">Microphone check</span>
          <div class="row">
            <select aria-label="Microphone" value={micId} onChange={(e) => { setMicId((e.target as HTMLSelectElement).value); void stopMeter(); setCheck(null); }}>
              <option value="">Default microphone</option>
              {mics.filter((m) => m.id && m.id !== "default").map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
            </select>
            <button class="btn btn-ghost" onClick={() => { setCheck(null); void startMeter(); }} disabled={!!testing}>Check microphone</button>
            <button class="btn btn-ghost" onClick={recordTest} disabled={!!testing}>Record 5 s test</button>
          </div>
          <div class="meter" role="meter" aria-label="Microphone level" aria-valuemin={-60} aria-valuemax={0} aria-valuenow={Math.round(Math.max(-60, meter.db))}
               data-on={meter.on}>
            <div class="meter-fill" style={{ width: `${Math.max(0, Math.min(100, ((meter.db + 60) / 60) * 100))}%` }} />
          </div>
          {testing && <p class="label" role="status">{testing}</p>}
          {micNote && <p class="banner" data-tone={micNote.tone === "ok" ? undefined : "bad"} role="status">{micNote.text}</p>}
          {check && <p class="banner" data-tone={check.tone === "ok" ? undefined : "bad"} role="status" id="mic-result">
            {check.verdict} Peak {check.peakDb.toFixed(0)} dBFS, average {check.rmsDb.toFixed(0)} dBFS over {check.seconds.toFixed(1)} s. {check.label}: {check.conversion}.
            The test recording was played back and then discarded.</p>}
        </div>
      )}

      {phase === "idle" && past.length > 0 && (
        <div class="card stack">
          <span class="label">Review a session</span>
          {[...past].reverse().slice(0, 10).map((s) => (
            <a key={s.id} class="list-link" {...link(`/session/${s.id}`)}>{s.label} · {new Date(s.started_at).toLocaleString([], { dateStyle: "short", timeStyle: "short" })}</a>
          ))}
        </div>
      )}

      <dialog ref={dialog} aria-labelledby="consent-title">
        <div class="stack">
          <h3 id="consent-title">Before recording</h3>
          <p>{consent?.text}</p>
          <p class="muted">Audio: {retention === "keep" ? "kept on this device" : "deleted after review; its hashes are kept"}. Say “patient one”, “patient two” when you mean a particular patient.</p>
          <div class="row">
            <button class="btn btn-primary" onClick={start}>I understand — start recording</button>
            <button class="btn btn-ghost" onClick={() => dialog.current?.close()}>Cancel</button>
          </div>
        </div>
      </dialog>
    </div>
  );
}
