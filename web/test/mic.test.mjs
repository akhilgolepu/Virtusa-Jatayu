// Run: npm run test:mic   (bundles src/session/mic.ts, then runs these checks with plain node)
import assert from "node:assert/strict";
import { judge } from "../.test-build/mic.js";

const speech = (amp, full = 0) => { const x = Float32Array.from({ length: 80000 }, (_, i) => amp * Math.sin(i / 7)); for (let i = 0; i < full; i++) x[i * 37] = 1; return x; };
let n = 0;
const check = (name, samples, want) => { const j = judge(samples); assert.ok(j.verdict.startsWith(want), `${name}: ${j.verdict}`); n++; console.log("ok  ", name); };

check("normal speech with the 5 full-scale samples that Chrome's automatic gain adds", speech(0.3, 5), "Level is fine");
check("speech that is clipped", speech(1.4).map((v) => Math.max(-1, Math.min(1, v))), "Too loud");
check("200 samples at full scale in 5 s", speech(0.8, 200), "Too loud");
check("silence", speech(0), "Silence");
check("very quiet", speech(0.01), "Very quiet");
console.log(`${n} checks passed`);
