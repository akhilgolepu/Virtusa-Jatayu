// Sample-rate conversion to 16 kHz for browsers that will not run an AudioContext at 16 kHz (or a microphone that
// delivers 44.1 or 48 kHz into a context that does not convert). Streaming and frame-size independent: feeding the
// same audio in 128-sample frames or in one piece gives the same output.
//
// A Lanczos-windowed sinc low-pass at the output Nyquist (8 kHz), `A` lobes each side. The output sample n is taken at
// input position n * (inRate / outRate). Frequencies above 8 kHz are attenuated before they can fold into the speech band.

const A = 8;

export class Resampler {
  private tail: Float32Array = new Float32Array(0); // input samples not yet fully consumed
  private tailStart = 0; // absolute input index of tail[0]
  private next = 0; // index of the next output sample
  private readonly ratio: number;
  private readonly scale: number;

  constructor(public readonly inRate: number, public readonly outRate = 16000) {
    if (!(inRate > 0 && outRate > 0)) throw new Error("sample rates must be positive");
    this.ratio = inRate / outRate;
    this.scale = Math.min(1, outRate / inRate); // low-pass cut-off relative to the input rate
  }

  private kernel(d: number): number {
    // d in input samples from the output position
    const x = d * this.scale;
    const w = Math.abs(d) / (A / this.scale);
    if (w >= 1) return 0;
    const sinc = x === 0 ? 1 : Math.sin(Math.PI * x) / (Math.PI * x);
    const wx = w === 0 ? 1 : Math.sin(Math.PI * w) / (Math.PI * w);
    return this.scale * sinc * wx;
  }

  /** Convert one more block of input; returns the output samples that are complete. */
  process(input: Float32Array): Float32Array {
    const buf = new Float32Array(this.tail.length + input.length);
    buf.set(this.tail);
    buf.set(input, this.tail.length);
    const half = A / this.scale; // input samples each side of an output position
    const out: number[] = [];
    for (;;) {
      const pos = this.next * this.ratio; // absolute input position
      const hi = Math.floor(pos + half);
      if (hi - this.tailStart >= buf.length) break; // needs input we have not got yet
      const lo = Math.ceil(pos - half);
      let acc = 0;
      for (let k = lo; k <= hi; k++) {
        const j = k - this.tailStart;
        if (j < 0 || j >= buf.length) continue; // before the start of the stream: treated as silence
        acc += buf[j] * this.kernel(k - pos);
      }
      out.push(acc);
      this.next++;
    }
    // keep what the next output samples still need
    const keepFrom = Math.max(0, Math.ceil(this.next * this.ratio - half) - this.tailStart);
    this.tail = buf.slice(keepFrom);
    this.tailStart += keepFrom;
    return Float32Array.from(out);
  }
}

/** One-shot helper: the whole signal at once. */
export function resample(input: Float32Array, inRate: number, outRate = 16000): Float32Array {
  return inRate === outRate ? input : new Resampler(inRate, outRate).process(input);
}
