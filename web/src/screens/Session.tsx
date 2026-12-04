import { useCallback, useEffect, useRef, useState } from "preact/hooks";
import { ApiError } from "../api";
import { link, navigate } from "../router";
import { sessions, type Consent, type Status } from "../session/api";
import { buffered, localIso, Recorder, uploadBuffered } from "../session/capture";

const KEY = "scribe108-session";
const stored = () => { try { return localStorage.getItem(KEY) ?? ""; } catch { return ""; } };
const store = (v: string) => { try { v ? localStorage.setItem(KEY, v) : localStorage.removeItem(KEY); } catch { /* ignore */ } };
const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const explain = (e: unknown) => (e instanceof ApiError ? `${e.status}: ${e.message}` : e instanceof Error ? e.message : "Something went wrong.");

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

  useEffect(() => {
    sessions.consent().then(setConsent).catch(() => setError("Could not reach the local server."));
    sessions.list().then(setPast).catch(() => {});
    if (!sid.current) { setPhase("idle"); return; }
    sessions.status(sid.current).then(async (s) => {
      if (s.ended) { store(""); sid.current = ""; setPhase("idle"); return; }
      setStatus(s); setWaiting(await buffered(sid.current)); setPhase("interrupted");
    }).catch(() => { setError("A session was open but its status could not be read."); setPhase("interrupted"); });
  }, []);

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
    const r = new Recorder(sid.current, next, chunkSeconds * 16000, setError);
    await r.start();
    rec.current = r; setSeconds(base.current); setPhase("recording");
  }

  async function start() {
    if (busy.current) return;
    busy.current = true;
    dialog.current?.close(); setError("");
    try {
      // ask for the microphone before creating the session, so a refusal leaves nothing behind
      (await navigator.mediaDevices.getUserMedia({ audio: true })).getTracks().forEach((t) => t.stop());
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
          This session was interrupted (reload or crash). {waiting} buffered slice{waiting === 1 ? "" : "s"} on this device will be sent first.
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
      </div>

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
