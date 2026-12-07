// Round 20 headless check of the review screen (Chromium, no sound card, no real device).
// node check.mjs <ids.json> <output folder>
import { chromium } from "playwright";
import { readFileSync, writeFileSync } from "node:fs";
const ids = JSON.parse(readFileSync(process.argv[2], "utf8")), out = process.argv[3];
const log = []; const say = (...x) => { const l = x.join(" "); console.log(l); log.push(l); };
let failed = 0; const ok = (c, what) => { say(c ? "ok  " : "FAIL", what); failed += !c; };
const b = await chromium.launch({ args: ["--autoplay-policy=user-gesture-required"] }); // a click is needed, as on a phone
for (const [scene, id] of Object.entries(ids)) {
  say(`\n## ${scene}`);
  const p = await b.newPage({ viewport: { width: 900, height: 1000 } });
  const errs = []; p.on("pageerror", (e) => errs.push(String(e))); p.on("console", (m) => m.type() === "error" && errs.push(m.text()));
  await p.goto(`http://localhost:8019/session/${id}`); await p.waitForSelector(".review-item");
  const v = await p.evaluate((i) => fetch(`/api/sessions/${i}`).then((r) => r.json()), id);
  const entries = [...v.unassigned, ...v.patients.flatMap((x) => x.entries)];
  const items = p.locator(".review-item");
  ok((await items.count()) === entries.length, `${entries.length} entries on the screen`);
  ok((await p.getByRole("button", { name: /^Play the audio of entry/ }).count()) === entries.length, "every entry has a play button");
  for (let i = 0; i < entries.length; i++) {
    const s = entries[i].segment, total = Math.round(v.status.received_s * 16000);
    const want = (Math.min(total, s.end_sample + 16000) - Math.max(0, s.start_sample - 16000)) / 16000;
    const [resp] = await Promise.all([p.waitForResponse((r) => r.url().includes("/audio?")), p.getByRole("button", { name: `Play the audio of entry ${i + 1}`, exact: true }).click()]);
    const u = new URL(resp.url()).searchParams;
    const asked = +u.get("start") === s.start_sample && +u.get("end") === s.end_sample && u.get("pad_s") === "1";
    // it really plays: to the end, and the samples are not silence
    const r = await p.evaluate(async (url) => {
      const a = [...document.querySelectorAll("audio")].find((x) => x.src === url);
      const buf = await new OfflineAudioContext(1, 16000, 16000).decodeAudioData(await (await fetch(url)).arrayBuffer());
      const d = buf.getChannelData(0); const rms = Math.sqrt(d.reduce((t, x) => t + x * x, 0) / d.length);
      const ended = await new Promise((res) => { if (a.ended) return res(true); a.onended = () => res(true); setTimeout(() => res(false), 15000); });
      return { ended, played: a.currentTime, duration: a.duration, rms };
    }, resp.url());
    ok(asked && r.ended && r.rms > 0.005 && Math.abs(r.duration - want) < 0.02 && Math.abs(r.played - r.duration) < 0.05,
      `entry ${i + 1} (${(entries[i].entry.drug ?? entries[i].entry.procedure).value}): words ${((s.end_sample - s.start_sample) / 16000).toFixed(2)} s, played ${r.played.toFixed(2)} s of ${r.duration.toFixed(2)} s to the end, rms ${r.rms.toFixed(3)}`);
  }
  const group = p.getByRole("group", { name: "Confirm the patient of all carried-over entries" });
  const perEntry = p.getByRole("group", { name: "Confirm the patient", exact: true });
  say("     one confirm offered:", await group.count(), " per-entry patient questions:", await perEntry.count(), " warnings:", await p.locator(".warning-label").count());
  ok((await group.count()) === (v.one_patient ? 1 : 0), "the one confirm is shown exactly when the server offers it");
  await p.screenshot({ path: `${out}/${scene}.png`, fullPage: true });
  if (v.one_patient) {
    ok((await perEntry.count()) === 0, "no per-entry patient question beside it");
    await group.getByRole("button").click();
    await group.waitFor({ state: "detached" });
    const w = await p.evaluate((i) => fetch(`/api/sessions/${i}`).then((r) => r.json()), id);
    const after = w.patients.flatMap((x) => x.entries).filter((e) => v.one_patient.entry_ids.includes(e.entry.id));
    ok(after.length === v.one_patient.entry_ids.length && after.every((e) => e.basis === "reviewer" && e.patient === v.one_patient.patient), `one press set the patient of ${after.length} entries`);
    ok(after.every((e) => e.status !== "confirmed"), "the entries themselves are still unconfirmed");
    await p.screenshot({ path: `${out}/${scene}_after_one_confirm.png`, fullPage: true });
  }
  ok(errs.length === 0, `no page errors ${errs}`);
}
await b.close();
say(`\n${failed ? failed + " FAILED" : "all checks passed"}`);
writeFileSync(`${out}/check.txt`, log.join("\n") + "\n");
process.exit(failed ? 1 : 0);
