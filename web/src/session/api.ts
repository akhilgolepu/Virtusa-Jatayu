// Client for hands-free incident mode (round 16).
import { ApiError, type Entry, type Flag } from "../api";

export type Consent = { version: string; text: string; retention_options: string[]; chunk_seconds: number };
export type Status = {
  session_id: string; chunks: number; next_index: number; received_s: number; processed_s: number; backlog_s: number;
  max_backlog_s: number; beam: number; segments: number; ended: boolean; finished: boolean;
  alerts?: { entry_id: string; patient: string | null; codes: string[]; drug: string | null }[];
};
export type Clip = { start_sample: number | null; end_sample: number | null; transcript: string | null };
export type SessionEntry = {
  entry: Entry; status: "draft" | "edited" | "confirmed" | "rejected"; history: number[]; unknown: string[];
  missing_required: string[]; patient: string | null; basis: "explicit" | "carry_over" | "unassigned" | "reviewer";
  intent: "ordered" | "given" | "unclear"; time: string | null; time_source: "spoken" | "recording_clock" | "user";
  flags: Flag[]; attention: string[]; // attention = warnings only (round 19); info is on every entry
  info: { basis: string; named_s_ago: number | null; intent: string; not_stated: string[] }; unconfirmed: boolean; segment: Clip & { index: number; utterance_id: string };
  evidence: (Clip & { utterance_id: string; intent: string })[];
  carry_over: { gap_s: number; confidence: number } | null; added_by_reviewer: boolean;
  suggestion: { heard: string; drug: string; name: string; similarity: number } | null; // round 22: never the value until the reviewer takes it
  accepted_suggestion: { heard: string; drug: string; similarity: number } | null;
};
export type DrugMention = { id: string; drug: string | null; raw: string | null; segment: number; start_sample: number; end_sample: number;
  start_time: string; transcript: string; code: string; message: string; handled: boolean };
// Round 27: a drug said as not given ("no morphine", "morphine not given") or an order cancelled ("cancel that"); never an entry
export type NotGiven = { id: string; reason: "negated" | "cancelled"; drug: string | null; raw: string | null; dose: number | null;
  unit: string | null; route: string | null; cue: string; where: string; patient: string | null; basis: string; message: string;
  entry_id: string | null; time: string; utterance_id: string;
  segments: (Clip & { segment: number; start_time: string | null })[] };
// Round 26: a vital, complaint, mechanism, injury, age or sex read from the words; never an entry, unconfirmed until reviewed.
export type Finding = {
  id: string; kind: "vital" | "complaint" | "mechanism" | "injury" | "age" | "sex"; type: string; display: string; words: string;
  span: [number, number]; value: number | null; value2: number | null; unit: string | null; unit_source: string | null;
  text: string | null; site: string | null; warnings: { code: string; message: string }[]; flags: Flag[];
  patient: string | null; basis: "explicit" | "carry_over" | "unassigned" | "reviewer"; time: string; segment: number;
  status: "unconfirmed" | "confirmed" | "rejected"; transcript: string; start_sample: number; end_sample: number;
  carry_over?: { gap_s: number; confidence: number };
};
export type HandoverLine = { text: string; time: string | null; status: string; words: string | null; warnings: string[]; which?: string };
export type Handover = { patient: string; unconfirmed: number; note: string;
  sections: { letter: string; title: string; lines: HandoverLine[]; unconfirmed_left_out?: number }[] };
export type SessionView = {
  session_id: string; started_at: string; ended: boolean;
  settings: { carry_over_s: number; pause_s?: number; merge_s: number; retention: string; silent_dose_alert: boolean };
  counts?: { from_recording: number; accepted_suggestion: number; added_by_reviewer: number };
  drug_mentions: DrugMention[]; not_given?: NotGiven[]; lexicon: { drugs: string[]; routes: string[] };
  patients: { patient: string; label: string; entries: SessionEntry[]; findings: Finding[] }[]; unassigned: SessionEntry[];
  unassigned_findings: Finding[];
  one_patient: { patient: string; entry_ids: string[] } | null; // round 20: one confirm for every carried-over entry
  segments: (Clip & { index: number; start_time: string; entry_ids: string[]; merged_into: string[] })[];
  audio_deleted: boolean; review_complete: boolean; status: Status | null; alerts: NonNullable<Status["alerts"]>;
};

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, init);
  const body = r.headers.get("content-type")?.includes("json") ? await r.json() : await r.text();
  if (!r.ok) throw new ApiError(r.status, (body as { detail?: unknown })?.detail ?? body);
  return body as T;
}
const json = (body: unknown): RequestInit => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

export const sessions = {
  consent: () => call<Consent>("/api/sessions/consent"),
  list: () => call<{ id: string; label: string | null; started_at: string }[]>("/api/sessions"),
  start: (body: { retention: string; silent_dose_alert: boolean; started_at: string }) =>
    call<{ session_id: string; chunk_seconds: number }>("/api/sessions", json({ consent: true, ...body })),
  chunk: (sid: string, index: number, wav: Blob, startedAt: string, partial: boolean) => {
    const f = new FormData();
    f.append("audio", wav, `chunk_${index}.wav`);
    f.append("started_at", startedAt);
    f.append("partial", String(partial));
    return call<{ next_index: number }>(`/api/sessions/${sid}/chunks/${index}`, { method: "POST", body: f });
  },
  end: (sid: string) => call<Status>(`/api/sessions/${sid}/end`, { method: "POST" }),
  status: (sid: string) => call<Status>(`/api/sessions/${sid}/status`),
  view: (sid: string) => call<SessionView>(`/api/sessions/${sid}`),
  assign: (sid: string, eid: string, patient: string) => call(`/api/sessions/${sid}/entries/${eid}/patient`, json({ patient })),
  onePatient: (sid: string, offer: { patient: string; entry_ids: string[] }) => call(`/api/sessions/${sid}/one_patient`, json(offer)),
  intent: (sid: string, eid: string, intent: string) => call(`/api/sessions/${sid}/entries/${eid}/intent`, json({ intent })),
  acceptSuggestion: (sid: string, eid: string, drug: string) => call(`/api/sessions/${sid}/entries/${eid}/accept_suggestion`, json({ drug })),
  addEntry: (sid: string, body: { patient: string; drug: string; intent: string; audio_s: number; dose_value?: number | null;
    dose_unit?: string | null; route?: string | null; from_mention?: string | null }) => call<{ entry_id: string }>(`/api/sessions/${sid}/entries`, json(body)),
  reviewFinding: (sid: string, fid: string, body: { status?: "confirmed" | "rejected"; patient?: string }) =>
    call(`/api/sessions/${sid}/findings/${fid}/review`, json(body)),
  handover: (sid: string, patient: string) => call<Handover>(`/api/sessions/${sid}/patients/${patient}/handover`),
  retention: (sid: string, retention: string) => call(`/api/sessions/${sid}/retention`, json({ retention })),
  reviewComplete: (sid: string) => call<{ audio_deleted: number }>(`/api/sessions/${sid}/review_complete`, { method: "POST" }),
  audio: (sid: string, c: Clip, padS = 0) => `/api/sessions/${sid}/audio?start=${c.start_sample}&end=${c.end_sample}${padS ? `&pad_s=${padS}` : ""}`,
};
