// Continuous capture for hands-free mode: 16 kHz mono PCM, 30 s chunks, buffered on the device until the server has
// stored them. Every half second of audio is written to IndexedDB, so a reload or crash loses at most the last slice
// not yet written; the time the microphone is off until "Resume" is not recorded at all.
import { sessions } from "./api";

const RATE = 16000;
const SLICE = RATE / 2;
type Piece = { sid: string; chunk: number; seq: number; startedAt: string; pcm: ArrayBuffer };

/** Device local time with its UTC offset (the recording clock). */
export function localIso(d: Date): string {
  const p = (n: number, w = 2) => String(Math.trunc(Math.abs(n))).padStart(w, "0");
  const off = -d.getTimezoneOffset();
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}.${p(d.getMilliseconds(), 3)}` +
    `${off >= 0 ? "+" : "-"}${p(off / 60)}:${p(off % 60)}`;
}

function db(): Promise<IDBDatabase> {
  return new Promise((ok, fail) => {
    const r = indexedDB.open("scribe108-session", 1);
    r.onupgradeneeded = () => r.result.createObjectStore("pieces", { keyPath: ["sid", "chunk", "seq"] });
    r.onsuccess = () => ok(r.result);
    r.onerror = () => fail(r.error);
  });
}

async function tx<T>(mode: IDBTransactionMode, run: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const d = await db();
  return new Promise((ok, fail) => {
    const t = d.transaction("pieces", mode);
    const req = run(t.objectStore("pieces"));
    t.oncomplete = () => { d.close(); ok(req.result); };
    t.onerror = () => { d.close(); fail(t.error); };
  });
}

const range = (sid: string, chunk?: number) =>
  chunk === undefined ? IDBKeyRange.bound([sid, 0, 0], [sid, Infinity, Infinity]) : IDBKeyRange.bound([sid, chunk, 0], [sid, chunk, Infinity]);
const put = (p: Piece) => tx("readwrite", (s) => s.put(p));
const pieces = (sid: string, chunk?: number) => tx<Piece[]>("readonly", (s) => s.getAll(range(sid, chunk)) as IDBRequest<Piece[]>);
const drop = (sid: string, chunk: number) => tx("readwrite", (s) => s.delete(range(sid, chunk)));

export function wav(parts: ArrayBuffer[]): Blob {
  const bytes = parts.reduce((n, p) => n + p.byteLength, 0);
  const h = new DataView(new ArrayBuffer(44));
  const text = (o: number, s: string) => [...s].forEach((c, i) => h.setUint8(o + i, c.charCodeAt(0)));
  text(0, "RIFF"); h.setUint32(4, 36 + bytes, true); text(8, "WAVE"); text(12, "fmt "); h.setUint32(16, 16, true);
  h.setUint16(20, 1, true); h.setUint16(22, 1, true); h.setUint32(24, RATE, true); h.setUint32(28, RATE * 2, true);
  h.setUint16(32, 2, true); h.setUint16(34, 16, true); text(36, "data"); h.setUint32(40, bytes, true);
  return new Blob([h.buffer, ...parts], { type: "audio/wav" });
}

/** Upload every buffered chunk of a session in order. `openChunk` (still filling) is left alone. */
export async function uploadBuffered(sid: string, openChunk: number | null, partial = false): Promise<number> {
  const all = await pieces(sid);
  const indexes = [...new Set(all.map((p) => p.chunk))].sort((a, b) => a - b).filter((i) => i !== openChunk);
  for (const i of indexes) {
    const own = all.filter((p) => p.chunk === i).sort((a, b) => a.seq - b.seq);
    const samples = own.reduce((n, p) => n + p.pcm.byteLength / 2, 0);
    await sessions.chunk(sid, i, wav(own.map((p) => p.pcm)), own[0].startedAt, partial || samples < RATE * 30);
    await drop(sid, i); // only after the server has stored, hashed and logged it
  }
  return indexes.length;
}

export const buffered = async (sid: string) => (await pieces(sid)).length;

const WORKLET = `registerProcessor("pcm", class extends AudioWorkletProcessor {
  process(inputs) { const ch = inputs[0][0]; if (ch) this.port.postMessage(ch.slice(0)); return true; } });`;

export class Recorder {
  private ctx: AudioContext | null = null;
  private stream: MediaStream | null = null;
  private slice = new Int16Array(SLICE);
  private fill = 0;
  private inChunk = 0; // samples of the open chunk already sliced off
  private seq = 0;
  private startedAt = "";
  private queue: Promise<unknown> = Promise.resolve();
  private uploading = false;
  samples = 0;

  constructor(private sid: string, public chunk: number, private chunkSamples: number, private onError: (m: string) => void) {}

  async start() {
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1 } });
    this.ctx = new AudioContext({ sampleRate: RATE });
    const url = URL.createObjectURL(new Blob([WORKLET], { type: "text/javascript" }));
    await this.ctx.audioWorklet.addModule(url);
    URL.revokeObjectURL(url);
    const node = new AudioWorkletNode(this.ctx, "pcm");
    node.port.onmessage = (ev: MessageEvent<Float32Array>) => this.push(ev.data);
    this.ctx.createMediaStreamSource(this.stream).connect(node);
    node.connect(this.ctx.destination); // the processor writes no output: nothing is played
    this.stream.getAudioTracks()[0].onended = () => this.onError("The microphone stopped. End the session or reload to resume.");
  }

  private push(frame: Float32Array) {
    for (let i = 0; i < frame.length; i++) {
      if (this.fill === 0 && this.inChunk === 0) this.startedAt = localIso(new Date(Date.now() - ((frame.length - i) * 1000) / RATE));
      this.slice[this.fill++] = Math.max(-32768, Math.min(32767, Math.round(frame[i] * 32768)));
      this.samples++;
      if (this.fill === SLICE || this.inChunk + this.fill === this.chunkSamples) this.cut();
    }
  }

  private cut() {
    if (!this.fill) return;
    const piece: Piece = { sid: this.sid, chunk: this.chunk, seq: this.seq++, startedAt: this.startedAt, pcm: this.slice.slice(0, this.fill).buffer };
    this.inChunk += this.fill;
    this.fill = 0;
    const full = this.inChunk >= this.chunkSamples;
    if (full) { this.chunk++; this.seq = 0; this.inChunk = 0; }
    this.queue = this.queue.then(() => put(piece)).then(() => { if (full) this.upload(); })
      .catch(() => this.onError("Could not buffer audio on this device."));
  }

  /** Send closed chunks; a failure keeps them buffered and the next call retries. */
  async upload() {
    if (this.uploading) return;
    this.uploading = true;
    try { await uploadBuffered(this.sid, this.chunk); this.onError(""); }
    catch { this.onError("Upload is waiting for the local server. Audio is kept on this device."); }
    finally { this.uploading = false; }
  }

  async stop() {
    this.stream?.getTracks().forEach((t) => { t.onended = null; t.stop(); });
    await this.ctx?.close();
    this.cut();
    await this.queue;
    while (this.uploading) await new Promise((r) => setTimeout(r, 100));
    await uploadBuffered(this.sid, null);
  }
}
