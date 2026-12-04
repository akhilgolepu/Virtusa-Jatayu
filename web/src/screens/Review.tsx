import { useCallback, useEffect, useRef, useState } from "preact/hooks";
import { api, ApiError, type EntryState, type Lexicon } from "../api";
import { EntryCard } from "../components/EntryCard";
import { sessions, type Clip, type SessionEntry, type SessionView } from "../session/api";

const time = (iso: string | null) => (iso ? new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "—");
const BASIS = { explicit: "named", carry_over: "carried over", unassigned: "unassigned", reviewer: "set by reviewer" };
const SOURCE = { spoken: "spoken time", recording_clock: "recording clock", user: "edited time" };

function Review1({ view, se, n, lexicon, play, onChange }: {
  view: SessionView; se: SessionEntry; n: number; lexicon: Lexicon | null; play: (c: Clip) => void; onChange: () => void;
}) {
  const sid = view.session_id;
  const [error, setError] = useState("");
  const settled = se.status === "confirmed" || se.status === "rejected";
  const blocked = !settled && !se.patient ? "assign a patient first" : !settled && se.intent === "unclear" ? "set ordered or given first" : "";
  // The card shows the flags that still apply after review; edits and confirms go through the incident endpoints.
  const state: EntryState = { entry: { ...se.entry, flags: se.flags }, status: se.status, history: se.history,
    utterance_id: se.segment.utterance_id, unknown: se.unknown, missing_required: se.missing_required };
  const run = (p: Promise<unknown>) => p.then(() => { setError(""); onChange(); }).catch(() => setError("Could not save that."));

  return (
    <div class="review-item" data-attention={!settled && se.attention.length > 0}>
      <div class="row">
        <span class="mono">{time(se.time)}</span>
        <span class="label">{SOURCE[se.time_source]}</span>
        <span class="status" data-status={se.status === "confirmed" ? "confirmed" : se.status === "rejected" ? "rejected" : "edited"}>
          {se.status === "confirmed" ? "confirmed" : se.status === "rejected" ? "rejected" : "unconfirmed"}</span>
        <span class="label">patient: {BASIS[se.basis]}</span>
        <span class="label">intent: {se.intent}</span>
        {!settled && se.attention.length > 0 && <span class="label">▲ check: {[...new Set(se.attention)].join(", ").replaceAll("_", " ")}</span>}
      </div>
      <div class="row">
        <button class="btn btn-ghost" onClick={() => play(se.segment)} disabled={view.audio_deleted}>▶ Hear it</button>
        <q class="muted">{se.segment.transcript}</q>
      </div>
      {se.evidence.map((x) => (
        <div class="row" key={x.utterance_id}>
          <button class="btn btn-ghost" onClick={() => play(x)} disabled={view.audio_deleted}>▶ Repeat ({x.intent})</button>
          <q class="muted">{x.transcript}</q>
        </div>
      ))}
      {!settled && (
        <div class="row">
          <label class="row"><span class="label">Patient</span>
            <select class="input select-small" value={se.patient ?? ""} aria-label="Assign patient"
                    onChange={(ev) => { const v = (ev.target as HTMLSelectElement).value; if (v) run(sessions.assign(sid, se.entry.id, v)); }}>
              <option value="">unassigned</option>
              {[1, 2, 3, 4, 5, 6].map((i) => <option key={i} value={`P${i}`}>Patient {i}</option>)}
            </select></label>
          <div class="seg" role="group" aria-label="Ordered or given">
            {(["ordered", "given"] as const).map((v) => (
              <button key={v} aria-pressed={se.intent === v} onClick={() => run(sessions.intent(sid, se.entry.id, v))}>{v}</button>
            ))}
          </div>
        </div>
      )}
      {error && <p role="alert" class="banner" data-tone="bad">{error}</p>}
      <EntryCard key={se.entry.id + se.history.length} incident={sid} state={state} n={n} lexicon={lexicon} onChange={onChange} blocked={blocked} />
    </div>
  );
}

export function Review({ id }: { id: string }) {
  const [view, setView] = useState<SessionView | null>(null);
  const [lexicon, setLexicon] = useState<Lexicon | null>(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const audio = useRef<HTMLAudioElement>(null);
  const refresh = useCallback(() => sessions.view(id).then(setView).catch(() => setError("Could not load this session.")), [id]);

  useEffect(() => { refresh(); api.lexicon().then(setLexicon).catch(() => {}); }, [refresh]);
  const processing = view !== null && !view.status?.finished;
  useEffect(() => {
    if (!processing) return;
    const t = setInterval(refresh, 2000);
    return () => clearInterval(t);
  }, [processing, refresh]);

  if (!view) return <p class="muted">{error || "Loading…"}</p>;
  const play = (c: Clip) => {
    if (!audio.current) return;
    audio.current.src = sessions.audio(id, c);
    audio.current.play().catch(() => setError("Could not play the audio."));
  };
  const all = [...view.unassigned, ...view.patients.flatMap((p) => p.entries)];
  let n = 0;
  const item = (se: SessionEntry) => <Review1 key={se.entry.id} view={view} se={se} n={++n} lexicon={lexicon} play={play} onChange={refresh} />;

  async function finish() {
    setNote("");
    try {
      const r = await sessions.reviewComplete(id);
      setNote(r.audio_deleted ? `Review recorded; ${r.audio_deleted} audio files deleted, hashes kept.` : "Review recorded.");
      refresh();
    } catch (e) {
      setNote(e instanceof ApiError && e.status === 409 ? "Confirm or reject every entry first (unassigned ones too)." : "Could not finish the review.");
    }
  }

  return (
    <div class="stack">
      <div class="row spread">
        <h2>Review · hands-free</h2>
        <a class="label" href={`/api/sessions/${id}/timeline.pdf`} target="_blank" rel="noopener">Incident timeline PDF ↗</a>
      </div>
      <p class="label">
        {new Date(view.started_at).toLocaleString()} · {view.patients.length} patient{view.patients.length === 1 ? "" : "s"} · {all.length} entr{all.length === 1 ? "y" : "ies"}
        {processing ? ` · still processing (${view.status ? view.status.backlog_s.toFixed(0) : "?"} s behind)` : ""}
        {!view.ended ? " · session not ended" : ""}
      </p>
      {view.alerts.map((a) => <p key={a.entry_id} class="banner" data-tone="bad">▲ Check dose: {a.drug} · {a.codes.join(", ").replaceAll("_", " ")}</p>)}
      {view.unassigned.length > 0 && (
        <section class="stack" aria-label="Unassigned">
          <h3>Unassigned ({view.unassigned.length})</h3>
          <p class="muted">No patient could be read from what was said. Assign each one; nothing is assigned for you.</p>
          {view.unassigned.map(item)}
        </section>
      )}
      {view.patients.map((p) => {
        const blocked = p.entries.some((e) => e.status !== "rejected" && e.missing_required.length > 0);
        return (
          <section class="stack" key={p.patient} aria-label={p.label}>
            <div class="row spread">
              <h3>{p.label}</h3>
              {blocked ? <span class="label" data-reason="missing_required">export blocked: required field empty</span> : (
                <span class="row">
                  <a class="label" href={`/api/sessions/${id}/patients/${p.patient}/note.pdf`} target="_blank" rel="noopener">PDF ↗</a>
                  <a class="label" href={`/api/sessions/${id}/patients/${p.patient}/bundle`} target="_blank" rel="noopener">JSON ↗</a>
                </span>
              )}
            </div>
            {p.entries.length ? p.entries.map(item) : <p class="muted">Named, but nothing recorded for this patient.</p>}
          </section>
        );
      })}
      {!processing && !all.length && !view.patients.length && <p class="muted">No clinical entries were found. The transcript is below.</p>}

      <details class="card">
        <summary>Full transcript ({view.segments.length} segments)</summary>
        {view.segments.map((s) => (
          <div class="row" key={s.index}>
            <span class="mono">{time(s.start_time)}</span>
            <button class="btn btn-ghost" onClick={() => play(s)} disabled={view.audio_deleted} aria-label={`Play segment ${s.index + 1}`}>▶</button>
            <span class={s.entry_ids.length || s.merged_into.length ? "" : "muted"}>{s.transcript || "(no words)"}</span>
          </div>
        ))}
      </details>

      <div class="card row">
        <span class="label">Audio after review</span>
        <div class="seg" role="group" aria-label="Audio retention">
          <button aria-pressed={view.settings.retention === "keep"} disabled={view.audio_deleted} onClick={() => sessions.retention(id, "keep").then(refresh)}>keep</button>
          <button aria-pressed={view.settings.retention === "delete_after_review"} disabled={view.audio_deleted} onClick={() => sessions.retention(id, "delete_after_review").then(refresh)}>delete, keep hashes</button>
        </div>
        <button class="btn btn-primary" onClick={finish} disabled={processing || !view.ended}>Finish review</button>
        <span class="label">{view.audio_deleted ? "audio deleted" : view.review_complete ? "review recorded" : ""}</span>
        {note && <span role="status">{note}</span>}
      </div>
      {error && <p role="alert" class="banner" data-tone="bad">{error}</p>}
      <audio ref={audio} preload="none" />
    </div>
  );
}
