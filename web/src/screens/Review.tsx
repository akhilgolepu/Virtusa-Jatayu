import { useCallback, useEffect, useRef, useState } from "preact/hooks";
import { api, ApiError, type EntryState, type Lexicon } from "../api";
import { EntryCard } from "../components/EntryCard";
import { sessions, type Clip, type DrugMention, type Finding, type NotGiven, type Handover, type SessionEntry, type SessionView } from "../session/api";

const time = (iso: string | null) => (iso ? new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "—");
const BASIS = { explicit: "named", carry_over: "carried over", unassigned: "unassigned", reviewer: "set by reviewer" };
const FIELD: Record<string, string> = { drug: "drug", dose_value: "dose", dose_unit: "unit", route: "route", time: "time", procedure: "procedure" };
// Round 19: what is a fact about every entry (info label) and what is a warning. The server decides (jatayu/session/policy.py).
const infoCodes = (se: SessionEntry) => ["intent_unclear", "field_missing", "patient_assumed"].filter((c) => !se.attention.includes(c));
// Round 20: an entry's own audio is played with a second either side, so that a number at the edge of the segment is heard.
const PAD_S = 1;
// Round 20: still on the card with their message, as information and not as a warning.
const NOTES = ["patient_unassigned", "patient_unclear", "low_asr_confidence", "route_uncertain"];

function InfoLabel({ se }: { se: SessionEntry }) {
  const i = se.info;
  const who = `${BASIS[se.basis]}${i.named_s_ago != null ? `, named ${Math.round(i.named_s_ago)} s earlier` : ""}`;
  return (
    <span class="label info-label" aria-label="Entry information">
      patient: {who} · intent: {i.intent}{i.not_stated.length > 0 && ` · not stated: ${i.not_stated.map((f) => FIELD[f] ?? f).join(", ")}`}
    </span>
  );
}
const SOURCE = { spoken: "spoken time", recording_clock: "recording clock", user: "edited time" };

function Review1({ view, se, n, lexicon, play, onChange }: {
  view: SessionView; se: SessionEntry; n: number; lexicon: Lexicon | null; play: (c: Clip, padS?: number) => void; onChange: () => void;
}) {
  const sid = view.session_id;
  const [error, setError] = useState("");
  const settled = se.status === "confirmed" || se.status === "rejected";
  const assumed = !settled && se.basis === "carry_over" && !!se.patient;
  const blocked = !settled && !se.patient ? "assign a patient first" : assumed ? "confirm the patient first"
    : !settled && se.intent === "unclear" ? "set ordered or given first" : "";
  // The card shows the flags that still apply after review; edits and confirms go through the incident endpoints.
  const flags = se.flags.map((f) => (NOTES.includes(f.code) ? { ...f, severity: "low" as const } : f));
  const state: EntryState = { entry: { ...se.entry, flags }, status: se.status, history: se.history,
    utterance_id: se.segment.utterance_id, unknown: se.unknown, missing_required: se.missing_required };
  const run = (p: Promise<unknown>) => p.then(() => { setError(""); onChange(); }).catch(() => setError("Could not save that."));

  return (
    <div class="review-item" data-attention={!settled && se.attention.length > 0}>
      <div class="row">
        <span class="mono">{time(se.time)}</span>
        <span class="label">{SOURCE[se.time_source]}</span>
        <span class="status" data-status={se.status === "confirmed" ? "confirmed" : se.status === "rejected" ? "rejected" : "edited"}>
          {se.status === "confirmed" ? "confirmed" : se.status === "rejected" ? "rejected" : "unconfirmed"}</span>
        <InfoLabel se={se} />
        {se.added_by_reviewer && <span class="label" data-reason="added_by_reviewer">ADDED BY REVIEWER</span>}
        {se.accepted_suggestion && <span class="label" data-reason="accepted_suggestion">ACCEPTED SUGGESTION</span>}
        {!settled && se.attention.length > 0 && <span class="label warning-label">▲ check: {[...new Set(se.attention)].join(", ").replaceAll("_", " ")}</span>}
      </div>
      <div class="row">
        <button class="btn" onClick={() => play(se.segment, PAD_S)} disabled={view.audio_deleted || se.segment.start_sample == null}
                aria-label={`Play the audio of entry ${n}`} title={view.audio_deleted ? "the audio was deleted after review" : "the words of this entry, with 1 second either side"}>▶ Hear it</button>
        <q class="muted">{se.segment.transcript}</q>
      </div>
      {se.evidence.map((x) => (
        <div class="row" key={x.utterance_id}>
          <button class="btn btn-ghost" onClick={() => play(x, PAD_S)} disabled={view.audio_deleted}
                  aria-label={`Play a repeat of entry ${n}`}>▶ Repeat ({x.intent})</button>
          <q class="muted">{x.transcript}</q>
        </div>
      ))}
      {assumed && !view.one_patient?.entry_ids.includes(se.entry.id) && (
        <div class="banner" data-tone={se.attention.includes("patient_assumed") ? "bad" : undefined} role="group" aria-label="Confirm the patient">
          <b>{se.attention.includes("patient_assumed") ? "Patient assumed, and more than one patient may be present." : "Patient carried over."}</b> Nobody was named for this entry. Patient {se.patient!.slice(1)} was named {Math.round(se.carry_over?.gap_s ?? 0)} s earlier
          (confidence {Math.round((se.carry_over?.confidence ?? 0) * 100)}%). Which patient was it?
          <div class="row">
            {view.patients.map((p) => (
              <button key={p.patient} class={p.patient === se.patient ? "btn btn-primary" : "btn"} onClick={() => run(sessions.assign(sid, se.entry.id, p.patient))}>
                {p.patient === se.patient ? `✓ Patient ${p.patient.slice(1)}: confirm` : `Patient ${p.patient.slice(1)}`}</button>
            ))}
          </div>
        </div>
      )}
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
      <EntryCard key={se.entry.id + se.history.length} incident={sid} state={state} n={n} lexicon={lexicon} onChange={onChange} blocked={blocked} info={infoCodes(se)}
                 soundsLike={settled || !se.suggestion ? undefined : { ...se.suggestion, use: () => run(sessions.acceptSuggestion(sid, se.entry.id, se.suggestion!.drug)) }} />
    </div>
  );
}

/** Round 20: one patient in the whole session, so one question instead of one per entry. The server decides when. */
function OnePatient({ view, offer, onChange }: { view: SessionView; offer: NonNullable<SessionView["one_patient"]>; onChange: () => void }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const n = offer.patient.slice(1);
  const confirm = () => {
    setBusy(true);
    sessions.onePatient(view.session_id, offer).then(() => setError("")).catch(() => setError("Could not save that: check the entries again.")).finally(() => { setBusy(false); onChange(); });
  };
  return (
    <div class="banner" role="group" aria-label="Confirm the patient of all carried-over entries">
      <b>Only patient {n} was named in this session.</b> For {offer.entry_ids.length} entries below nobody was named, and patient {n} was carried over.
      If any of them was somebody else, change that entry's patient first.
      <div class="row">
        <button class="btn btn-primary" onClick={confirm} disabled={busy}>✓ All {offer.entry_ids.length} carried-over entries are Patient {n}</button>
      </div>
      {error && <span role="alert">{error}</span>}
    </div>
  );
}

const mmss = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

/** Add an entry the system missed (round 17). It is labelled "added by reviewer", linked to a time in the recording. */
function AddEntry({ view, lexicon, prefill, onDone, play }: {
  view: SessionView; lexicon: Lexicon | null; prefill: DrugMention | null; onDone: () => void; play: (c: Clip) => void;
}) {
  const sid = view.session_id;
  const total = (view.status?.received_s ?? 0);
  const [f, setF] = useState({ patient: "P1", drug: "", dose: "", unit: "", route: "", intent: "given", at: "0:00" });
  const [error, setError] = useState("");
  useEffect(() => { if (prefill) setF((x) => ({ ...x, drug: prefill.drug ?? "", at: mmss(prefill.start_sample / 16000) })); }, [prefill]);
  const seconds = () => { const [m, s] = f.at.split(":"); return Number(m) * 60 + Number(s ?? 0); };
  const valid = /^\d+:[0-5]\d$/.test(f.at);
  async function submit(ev: Event) {
    ev.preventDefault(); setError("");
    try {
      await sessions.addEntry(sid, { patient: f.patient, drug: f.drug, intent: f.intent, audio_s: seconds(), dose_value: f.dose === "" ? null : Number(f.dose),
        dose_unit: f.unit || null, route: f.route || null, from_mention: prefill?.id ?? null });
      setF({ ...f, drug: "", dose: "", unit: "", route: "" }); onDone();
    } catch (e) { setError(e instanceof ApiError ? String(typeof e.detail === "string" ? e.detail : e.message) : "Could not add the entry."); }
  }
  return (
    <form class="stack" onSubmit={submit} aria-label="Add an entry">
      <p class="muted">For something said but not found. It is recorded as <b>added by reviewer</b>, linked to the time you give, and counted separately.</p>
      <div class="fields">
        <label><span class="label">Patient</span>
          <select class="input" value={f.patient} onChange={(e) => setF({ ...f, patient: (e.target as HTMLSelectElement).value })}>
            {[1, 2, 3, 4, 5, 6].map((i) => <option key={i} value={`P${i}`}>Patient {i}</option>)}</select></label>
        <label><span class="label">Drug</span>
          <input class="input" list="add-drugs" required value={f.drug} onInput={(e) => setF({ ...f, drug: (e.target as HTMLInputElement).value })} />
          <datalist id="add-drugs">{view.lexicon.drugs.map((d) => <option key={d} value={d} />)}</datalist></label>
        <label><span class="label">Dose</span>
          <input class="input mono" inputMode="decimal" value={f.dose} onInput={(e) => setF({ ...f, dose: (e.target as HTMLInputElement).value })} /></label>
        <label><span class="label">Unit</span>
          <select class="input" value={f.unit} onChange={(e) => setF({ ...f, unit: (e.target as HTMLSelectElement).value })}>
            <option value="">not stated</option>{(lexicon?.units ?? []).map((u) => <option key={u} value={u}>{u}</option>)}</select></label>
        <label><span class="label">Route</span>
          <select class="input" value={f.route} onChange={(e) => setF({ ...f, route: (e.target as HTMLSelectElement).value })}>
            <option value="">not stated</option>{view.lexicon.routes.map((r) => <option key={r} value={r}>{r}</option>)}</select></label>
        <label><span class="label">Time in the recording (m:ss, 0:00 to {mmss(total)})</span>
          <input class="input mono" value={f.at} aria-invalid={!valid} onInput={(e) => setF({ ...f, at: (e.target as HTMLInputElement).value })} /></label>
      </div>
      <div class="row">
        <div class="seg" role="group" aria-label="Ordered or given">
          {(["ordered", "given"] as const).map((v) => <button type="button" key={v} aria-pressed={f.intent === v} onClick={() => setF({ ...f, intent: v })}>{v}</button>)}
        </div>
        <button type="button" class="btn btn-ghost" disabled={!valid || view.audio_deleted}
                onClick={() => play({ start_sample: Math.floor(seconds() * 16000), end_sample: Math.floor(seconds() * 16000) + 8 * 16000, transcript: null })}>▶ Hear 8 s from there</button>
        <button class="btn btn-primary" type="submit" disabled={!valid || !f.drug}>Add entry</button>
      </div>
      {error && <p role="alert" class="banner" data-tone="bad">{error}</p>}
    </form>
  );
}

// Round 26: vitals, complaint, mechanism, injuries, age and sex. Read from the words, never an entry; the reviewer confirms or rejects.
const KIND = { vital: "vital", complaint: "complaint", mechanism: "mechanism", injury: "injury", age: "age", sex: "sex" };

function FindingRow({ view, f, play, onChange }: { view: SessionView; f: Finding; play: (c: Clip, padS?: number) => void; onChange: () => void }) {
  const [error, setError] = useState("");
  const run = (p: Promise<unknown>) => p.then(() => { setError(""); onChange(); }).catch(() => setError("Could not save that."));
  const open = f.status === "unconfirmed";
  return (
    <div class="row finding" data-kind={f.kind} data-status={f.status} data-testid={`finding-${f.kind}`}>
      <span class="mono">{time(f.time)}</span>
      <button class="btn btn-ghost" onClick={() => play(f, PAD_S)} disabled={view.audio_deleted} aria-label={`Play the words of ${f.display}`}>▶</button>
      <span class="label">{KIND[f.kind]}</span>
      <b>{f.display}</b>
      <q class="muted" title="the words it was read from">{f.words}</q>
      <span class="label">{BASIS[f.basis]}</span>
      <span class="status" data-status={f.status === "unconfirmed" ? "edited" : f.status}>{f.status}</span>
      {f.warnings.map((w) => <span key={w.code} class="label warning-label" title={w.message}>▲ {w.message}</span>)}
      {open && !f.patient && view.patients.map((p) => (
        <button key={p.patient} class="btn" onClick={() => run(sessions.reviewFinding(view.session_id, f.id, { patient: p.patient }))}>Patient {p.patient.slice(1)}</button>
      ))}
      {open && f.patient && <button class="btn" onClick={() => run(sessions.reviewFinding(view.session_id, f.id, { status: "confirmed" }))}>Confirm</button>}
      {open && <button class="btn btn-ghost" onClick={() => run(sessions.reviewFinding(view.session_id, f.id, { status: "rejected" }))}>Reject</button>}
      {error && <span role="alert" class="label warning-label">{error}</span>}
    </div>
  );
}

function HandoverCard({ sid, patient, stamp }: { sid: string; patient: string; stamp: string }) {
  const [h, setH] = useState<Handover | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { sessions.handover(sid, patient).then(setH).catch(() => setError("Could not build the handover.")); }, [sid, patient, stamp]);
  if (!h) return <p class="muted">{error || "Building the handover…"}</p>;
  return (
    <div class="card stack handover" data-testid={`handover-${patient}`} aria-label={`ATMIST handover, patient ${patient.slice(1)}`}>
      <p class="label">ATMIST handover · read-only, built from this patient's record{h.unconfirmed ? ` · ${h.unconfirmed} line${h.unconfirmed === 1 ? "" : "s"} unconfirmed` : ""}</p>
      {h.sections.map((s, i) => (
        <div class="row handover-section" key={i}>
          <b class="mono">{s.letter}</b>
          <span class="label">{s.title}</span>
          <div class="stack">
            {s.lines.length === 0 && <span class="muted">Not stated.</span>}
            {s.lines.map((l, j) => (
              <span key={j} data-status={l.status}>
                {l.time && <span class="mono">{time(l.time)} </span>}{l.text}{l.which && l.which !== "only" ? ` (${l.which})` : ""}
                {l.status === "unconfirmed" && <span class="label"> unconfirmed</span>}
                {l.warnings.length > 0 && <span class="label warning-label"> ▲ {l.warnings.join("; ")}</span>}
              </span>
            ))}
            {!!s.unconfirmed_left_out && <span class="muted">{s.unconfirmed_left_out} unconfirmed entr{s.unconfirmed_left_out === 1 ? "y" : "ies"} not listed (confirm them above).</span>}
          </div>
        </div>
      ))}
      <p class="muted">{h.note}</p>
    </div>
  );
}

export function Review({ id }: { id: string }) {
  const [view, setView] = useState<SessionView | null>(null);
  const [lexicon, setLexicon] = useState<Lexicon | null>(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [prefill, setPrefill] = useState<DrugMention | null>(null);
  const [adding, setAdding] = useState(false);
  const [handover, setHandover] = useState<Record<string, boolean>>({});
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
  const play = (c: Clip, padS = 0) => {
    if (!audio.current) return;
    audio.current.src = sessions.audio(id, c, padS);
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
        {view.counts && ` · ${view.counts.from_recording} from the recording, ${view.counts.accepted_suggestion} accepted suggestion${view.counts.accepted_suggestion === 1 ? "" : "s"}, ${view.counts.added_by_reviewer} added by reviewer`}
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
              <button class="btn" aria-pressed={!!handover[p.patient]} data-testid={`handover-button-${p.patient}`}
                      onClick={() => setHandover({ ...handover, [p.patient]: !handover[p.patient] })}>Handover (ATMIST)</button>
            </div>
            {handover[p.patient] && <HandoverCard sid={id} patient={p.patient}
              stamp={JSON.stringify([p.findings.map((f) => f.status + f.patient), p.entries.map((e) => e.status)])} />}
            {view.one_patient?.patient === p.patient && <OnePatient view={view} offer={view.one_patient} onChange={refresh} />}
            {p.entries.length ? p.entries.map(item) : <p class="muted">Named, but nothing recorded for this patient.</p>}
            {p.findings.length > 0 && (
              <details class="card" open aria-label={`Vitals and findings, ${p.label}`}>
                <summary>Vitals and findings ({p.findings.length}): read from the words, never an entry</summary>
                {p.findings.map((f) => <FindingRow key={f.id} view={view} f={f} play={play} onChange={refresh} />)}
              </details>
            )}
          </section>
        );
      })}
      {view.unassigned_findings.length > 0 && (
        <details class="card" aria-label="Unassigned findings">
          <summary>Vitals and findings with no patient ({view.unassigned_findings.length}): assign each one</summary>
          {view.unassigned_findings.map((f) => <FindingRow key={f.id} view={view} f={f} play={play} onChange={refresh} />)}
        </details>
      )}
      {!processing && !all.length && !view.patients.length && <p class="muted">No clinical entries were found. The transcript is below.</p>}

      {view.ended && (
        <details class="card" open={adding} onToggle={(e) => setAdding((e.target as HTMLDetailsElement).open)}>
          <summary>Add an entry the system missed</summary>
          <AddEntry view={view} lexicon={lexicon} prefill={prefill} play={play} onDone={refresh} />
        </details>
      )}
      {(view.not_given ?? []).length > 0 && (
        <details class="card" open aria-label="Not given">
          <summary>Said as not given ({view.not_given!.length}): no entry, not in the treatment list</summary>
          {view.not_given!.map((x: NotGiven) => (
            <div class="row" key={x.id} data-reason={x.reason}>
              <span class="mono">{time(x.time)}</span>
              {x.segments.map((sg, k) => (
                <button key={k} class="btn btn-ghost" onClick={() => play(sg)} disabled={view.audio_deleted}
                  aria-label={k === 0 ? "Play the words" : "Play the cancelling words"}>▶</button>
              ))}
              <span class="label">✕ {x.reason === "cancelled" ? "cancelled" : "not given"}</span>
              <b>{[x.drug ?? "?", x.dose != null ? String(x.dose) : null, x.unit, x.route].filter(Boolean).join(" ")}</b>
              <span class="muted">{x.patient ? `patient ${x.patient.slice(1)}` : "no patient"} · “{x.cue}”</span>
              {x.segments.map((sg, k) => <q key={k} class="muted">{sg.transcript}</q>)}
            </div>
          ))}
        </details>
      )}
      {view.drug_mentions.length > 0 && (
        <details class="card" aria-label="Mentions">
          <summary>Drugs only mentioned ({view.drug_mentions.length}): no dose, route or “give” word, so no entry was made</summary>
          {view.drug_mentions.map((m) => (
            <div class="row" key={m.id} data-reason="mention_only">
              <span class="mono">{time(m.start_time)}</span>
              <button class="btn btn-ghost" onClick={() => play(m)} disabled={view.audio_deleted} aria-label="Play mention">▶</button>
              <span class="label">▲ mention only</span>
              <b>{m.drug ?? "?"}</b>
              <q class="muted">{m.transcript}</q>
              {m.handled ? <span class="label">added as an entry</span>
                : <button class="btn btn-ghost" onClick={() => { setPrefill(m); setAdding(true); }}>Add as entry…</button>}
            </div>
          ))}
        </details>
      )}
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
