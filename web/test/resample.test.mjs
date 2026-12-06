// Run: npm run test:resample   (compiles src/session/resample.ts, then runs these checks with plain node)
import assert from "node:assert/strict";
import { Resampler, resample } from "../.test-build/resample.js";

const sine = (hz, rate, seconds, amp = 0.5) => Float32Array.from({ length: Math.round(rate * seconds) }, (_, i) => amp * Math.sin((2 * Math.PI * hz * i) / rate));
const rms = (x, from = 0, to = x.length) => { let s = 0; for (let i = from; i < to; i++) s += x[i] * x[i]; return Math.sqrt(s / (to - from)); };
// frequency by zero crossings of the steady middle part
const freq = (x, rate) => { const a = Math.floor(x.length * 0.25), b = Math.floor(x.length * 0.75); let z = 0; for (let i = a + 1; i < b; i++) if (x[i - 1] < 0 && x[i] >= 0) z++; return z / ((b - a) / rate); };

let n = 0;
const check = (name, fn) => { fn(); n++; console.log("ok  ", name); };

for (const rate of [44100, 48000, 32000, 22050, 16000]) {
  check(`${rate} Hz: 1 kHz tone keeps its frequency and level, length is right`, () => {
    const inp = sine(1000, rate, 2.0);
    const out = resample(inp, rate, 16000);
    assert.ok(out.length <= 32000 && 32000 - out.length <= 12, `length ${out.length}`); // the last ~8 output samples (0.5 ms) wait for input that never comes
    const f = freq(out, 16000);
    assert.ok(Math.abs(f - 1000) < 15, `frequency ${f}`);
    const level = rms(out, 4000, out.length - 4000) / rms(inp, 4000, inp.length - 4000);
    assert.ok(level > 0.97 && level < 1.03, `level ratio ${level}`);
  });
  if (rate > 16000) {
    check(`${rate} Hz: a speech-band mix (300 Hz + 3.4 kHz) passes within 0.5 dB`, () => {
      const a = sine(300, rate, 2), b = sine(3400, rate, 2);
      const inp = a.map((v, i) => v + b[i]);
      const out = resample(inp, rate, 16000);
      const ratio = rms(out, 4000, out.length - 4000) / rms(inp, 4000, inp.length - 4000);
      assert.ok(Math.abs(20 * Math.log10(ratio)) < 0.5, `gain ${20 * Math.log10(ratio)} dB`);
    });
    check(`${rate} Hz: a 10 kHz tone (above the 8 kHz limit) is removed, not folded into the speech band`, () => {
      const inp = sine(10000 <= rate / 2 ? 10000 : rate / 2 - 500, rate, 2);
      const out = resample(inp, rate, 16000);
      const att = 20 * Math.log10(rms(out, 4000, out.length - 4000) / rms(inp, 4000, inp.length - 4000));
      assert.ok(att < -30, `attenuation only ${att} dB`);
    });
    check(`${rate} Hz: streamed in 128-sample frames equals the one-shot result`, () => {
      const inp = sine(700, rate, 1.0).map((v, i) => v + 0.2 * Math.sin(i * 0.013));
      const whole = resample(inp, rate, 16000);
      const r = new Resampler(rate, 16000);
      const parts = [];
      for (let i = 0; i < inp.length; i += 128) parts.push(r.process(inp.slice(i, i + 128)));
      const cat = Float32Array.from(parts.flatMap((p) => [...p]));
      const m = Math.min(cat.length, whole.length);
      assert.ok(Math.abs(cat.length - whole.length) <= 1);
      let worst = 0;
      for (let i = 0; i < m; i++) worst = Math.max(worst, Math.abs(cat[i] - whole[i]));
      assert.ok(worst < 1e-5, `largest difference ${worst}`);
    });
  }
}
check("16 kHz in, 16 kHz out is the same array", () => { const x = sine(500, 16000, 0.1); assert.equal(resample(x, 16000, 16000), x); });
check("silence stays silence", () => { const out = resample(new Float32Array(48000), 48000, 16000); assert.equal(rms(out), 0); });
console.log(`\n${n} checks passed`);
