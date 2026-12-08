// The microphone path of hands-free mode: one place that opens the device, runs the AudioWorklet and delivers 16 kHz mono
// frames. The recorder and the Start-screen microphone check both use it, so the check exercises the real path.
import { Resampler } from "./resample";

export const RATE = 16000;

export type MicProblem = { kind: "denied" | "no_device" | "in_use" | "insecure" | "unsupported" | "changed" | "other"; message: string };

/** A getUserMedia / AudioContext failure in words the crew can act on. */
export function describeMicError(e: unknown): MicProblem {
  const name = (e as { name?: string } | null)?.name ?? "";
  if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia)
    return { kind: "insecure", message: "This browser page cannot use the microphone. Open Scribe108 at http://localhost or over https, in a current Chrome or Edge." };
  if (name === "NotAllowedError" || name === "SecurityError")
    return { kind: "denied", message: "Microphone permission was denied. Click the lock or microphone icon in the address bar, set Microphone to Allow for this site, then press Check microphone again." };
  if (name === "NotFoundError" || name === "OverconstrainedError" || name === "DevicesNotFoundError")
    return { kind: "no_device", message: "No microphone was found (or the chosen one is no longer connected). Plug one in or pick another from the list, then press Check microphone again." };
  if (name === "NotReadableError" || name === "AbortError" || name === "TrackStartError")
    return { kind: "in_use", message: "The microphone could not be opened. Another program may be using it; close it (or pick another microphone) and try again." };
  if (name === "NotSupportedError" || name === "TypeError")
    return { kind: "unsupported", message: "This browser could not start the audio path (AudioWorklet or 16 kHz audio). Use a current Chrome or Edge." };
  return { kind: "other", message: `The microphone failed: ${(e as Error)?.message || name || "unknown error"}.` };
}

export type Mic = { id: string; label: string };

/** Microphones. Labels are empty until the browser has given permission once. */
export async function listMics(): Promise<Mic[]> {
  if (!navigator.mediaDevices?.enumerateDevices) return [];
  const all = await navigator.mediaDevices.enumerateDevices();
  return all.filter((d) => d.kind === "audioinput").map((d, i) => ({ id: d.deviceId, label: d.label || `Microphone ${i + 1}` }));
}

const constraints = (deviceId?: string): MediaStreamConstraints =>
  ({ audio: deviceId ? { channelCount: 1, deviceId: { exact: deviceId } } : { channelCount: 1 } });

const WORKLET = `registerProcessor("pcm", class extends AudioWorkletProcessor {
  process(inputs) { const ch = inputs[0][0]; if (ch) this.port.postMessage(ch.slice(0)); return true; } });`;

/** dBFS of a block, floor -100. */
export function levelDb(x: Float32Array): number {
  let s = 0, peak = 0;
  for (let i = 0; i < x.length; i++) { s += x[i] * x[i]; peak = Math.max(peak, Math.abs(x[i])); }
  const rms = Math.sqrt(s / Math.max(1, x.length));
  return Math.max(-100, 20 * Math.log10(Math.max(rms, 1e-5)));
}

/** Opens the microphone and calls `onFrame` with 16 kHz mono Float32 blocks. When the AudioContext will not run at
 *  16 kHz (some browsers), the context runs at its own rate and the blocks are converted here. */
export class PcmTap {
  ctx: AudioContext | null = null;
  stream: MediaStream | null = null;
  contextRate = 0;
  deviceRate: number | null = null; // what the device reports, where the browser says
  deviceLabel = "";
  deviceId = "";
  private resampler: Resampler | null = null;
  private stopped = false;

  constructor(private onFrame: (f: Float32Array) => void, private onEnded: (p: MicProblem) => void, private wanted?: string) {}

  /** "16000 Hz, no conversion" or "converted from 48000 Hz in the browser". */
  get conversion(): string {
    return this.resampler ? `converted from ${this.contextRate} Hz to ${RATE} Hz in the browser`
      : `${this.contextRate} Hz context${this.deviceRate && this.deviceRate !== RATE ? `, browser converts from the ${this.deviceRate} Hz device` : ""}, no conversion here`;
  }

  async start() {
    try {
      this.stream = await navigator.mediaDevices.getUserMedia(constraints(this.wanted));
    } catch (e) {
      throw describeMicError(e);
    }
    const track = this.stream.getAudioTracks()[0];
    const st = track.getSettings();
    this.deviceRate = st.sampleRate ?? null; this.deviceId = st.deviceId ?? ""; this.deviceLabel = track.label;
    try {
      try { this.ctx = new AudioContext({ sampleRate: RATE }); } catch { this.ctx = new AudioContext(); }
      this.contextRate = this.ctx.sampleRate;
      this.resampler = this.contextRate === RATE ? null : new Resampler(this.contextRate, RATE);
      if (this.ctx.state === "suspended") await this.ctx.resume();
      const url = URL.createObjectURL(new Blob([WORKLET], { type: "text/javascript" }));
      await this.ctx.audioWorklet.addModule(url);
      URL.revokeObjectURL(url);
      const node = new AudioWorkletNode(this.ctx, "pcm");
      node.port.onmessage = (ev: MessageEvent<Float32Array>) => {
        if (this.stopped) return;
        const f = this.resampler ? this.resampler.process(ev.data) : ev.data;
        if (f.length) this.onFrame(f);
      };
      this.ctx.createMediaStreamSource(this.stream).connect(node);
      node.connect(this.ctx.destination); // the processor writes no output: nothing is played
    } catch (e) {
      this.stream.getTracks().forEach((t) => t.stop());
      throw describeMicError(e);
    }
    track.onended = () => { if (!this.stopped) this.onEnded({ kind: "changed", message: "The microphone was unplugged, turned off or changed. Recording has stopped; what was recorded so far is kept." }); };
  }

  async stop() {
    this.stopped = true;
    this.stream?.getTracks().forEach((t) => { t.onended = null; t.stop(); });
    try { await this.ctx?.close(); } catch { /* already closed */ }
  }
}

export type Check = { seconds: number; peakDb: number; rmsDb: number; clipped: boolean; verdict: string; tone: "ok" | "warn" | "bad"; conversion: string; label: string };

/** Judges a test recording: too quiet, clipping, or fine. */
export function judge(samples: Float32Array): Pick<Check, "peakDb" | "rmsDb" | "clipped" | "verdict" | "tone"> {
  let peak = 0, full = 0;
  for (let i = 0; i < samples.length; i++) { const v = Math.abs(samples[i]); peak = Math.max(peak, v); if (v >= 0.99) full++; }
  const peakDb = peak > 0 ? 20 * Math.log10(peak) : -100;
  const rmsDb = levelDb(samples);
  // Round 23: Chrome's automatic gain overshoots on the first word after silence (5 samples at full scale in 5 s of normal speech), and one
  // such sample was called clipping. Speech that is really clipped has 200 and more.
  const clipped = full > samples.length / 1000;
  if (peak < 1e-4) return { peakDb, rmsDb, clipped, verdict: "Silence. The microphone is muted or the wrong device is selected.", tone: "bad" };
  if (clipped) return { peakDb, rmsDb, clipped, verdict: "Too loud: the sound is clipping. Lower the input volume or move back.", tone: "warn" };
  if (peakDb < -30) return { peakDb, rmsDb, clipped, verdict: "Very quiet. Move closer or raise the input volume, or the words may not be heard.", tone: "warn" };
  return { peakDb, rmsDb, clipped, verdict: "Level is fine.", tone: "ok" };
}

/** Plays 16 kHz samples once, then forgets them. The test recording is never stored or sent. */
export async function playOnce(samples: Float32Array): Promise<void> {
  const ctx = new AudioContext();
  try {
    const buf = ctx.createBuffer(1, samples.length, RATE);
    buf.copyToChannel(samples as Float32Array<ArrayBuffer>, 0);
    const src = ctx.createBufferSource();
    src.buffer = buf; src.connect(ctx.destination);
    await new Promise<void>((done) => { src.onended = () => done(); src.start(); });
  } finally { await ctx.close(); }
}
