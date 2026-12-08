// The scripted hands-free demo (docs/DEMO_SCRIPT.md) in a real browser, with a WAV file as the microphone. One run, every step pass or fail.
// Started by scripts/demo_dry_run.py, which turns the network off and starts the app. Headless Chromium: not a test with a real microphone.
//   node hands_free_demo.mjs '<json: {base, tree, wav, seconds, killAt, out, log}>'
import { chromium } from "playwright";
import { execFileSync, spawn } from "node:child_process";
import { existsSync, openSync, readdirSync, readFileSync, readlinkSync, writeFileSync } from "node:fs";

const a = JSON.parse(process.argv[2]);
const steps = [], times = {};
const step = (name, pass, detail = "") => { steps.push({ step: name, pass: !!pass, detail: String(detail) }); console.log(`${pass ? "PASS" : "FAIL"}  ${name}  ${detail}`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const now = () => performance.now() / 1000;
const until = async (f, s, every = 100) => { const t = now(); for (;;) { const v = await Promise.resolve().then(f).catch(() => null); if (v) return v; if (now() - t > s) return null; await sleep(every); } };
// the app's server: only the one that runs in this run's folder, never another one on this machine
const server = () => readdirSync("/proc").filter((p) => /^\d+$/.test(p)).find((p) => { try {
  return readFileSync(`/proc/${p}/cmdline`, "utf8").includes("uvicorn\0jatayu.api:app") && readlinkSync(`/proc/${p}/cwd`) === a.tree; } catch { return false; } });

const b = await chromium.launch({ args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${a.wav}%noloop`] });
const ctx = await b.newContext({ permissions: ["microphone"], viewport: { width: 1280, height: 900 }, acceptDownloads: true });
const p = await ctx.newPage();
const offsite = [], errs = [];
ctx.on("request", (r) => { if (!r.url().startsWith(a.base) && !/^(data|blob):/.test(r.url())) offsite.push(r.url()); });
p.on("pageerror", (e) => errs.push(String(e)));
const shot = (n) => p.screenshot({ path: `${a.out}/${n}.png` });
const get = (u) => p.evaluate((u) => fetch(u).then((r) => r.json()), u);
const main = async () => {
  await p.goto(`${a.base}/session`);
  // 1 microphone check
  await p.getByRole("button", { name: "Record 5 s test" }).click();
  await p.locator("#mic-result").waitFor({ timeout: 20000 });
  const verdict = await p.locator("#mic-result").innerText();
  step("Mic check", (await p.locator("#mic-result").getAttribute("data-tone")) !== "bad", verdict.split(" The test")[0]);
  await shot("1_mic_check");
  // 2 start
  await p.getByRole("button", { name: /Start/ }).first().click();
  await p.getByRole("button", { name: /I understand/ }).click();
  const live = await until(() => p.locator('.timer[data-live="true"]').count(), 15);
  const t0 = now();
  step("Start", live, "consent accepted, recording");
  const sid = await p.evaluate(() => localStorage.getItem("scribe108-session"));
  // 3 forced kill while recording, then a restart by hand
  await sleep(a.killAt * 1000);
  const pid = server();
  const tKill = now();
  process.kill(Number(pid), "SIGKILL");
  await sleep(500);
  const waiting = await until(() => p.getByText("Upload is waiting for the local server").count(), 25);
  const still = await p.locator('.timer[data-live="true"]').count();
  step("Forced kill", !server() && still && waiting, `server process killed with SIGKILL at ${(tKill - t0).toFixed(0)} s; the page goes on recording and says that the audio is kept`);
  await shot("2_server_killed");
  const fd = openSync(a.log, "w");
  spawn("bash", ["start_demo.sh", "--no-browser", "--port", new URL(a.base).port], { cwd: a.tree, detached: true, stdio: ["ignore", fd, fd] }).unref();
  const up = await until(() => existsSync(a.log) && readFileSync(a.log, "utf8").includes("Demo running"), 90);
  times.restart_s = now() - tKill;
  const caught = await until(async () => !(await p.getByText("Upload is waiting for the local server").count()) && (await get(`/api/sessions/${sid}/status`)).chunks >= 1, 30);
  times.kill_to_recovered_s = now() - tKill;
  step("Recovery", up && caught, `server up again ${times.restart_s.toFixed(1)} s after the kill, buffered audio sent by ${times.kill_to_recovered_s.toFixed(1)} s`);
  // 4 end
  await until(() => now() - t0 >= a.seconds, a.seconds + 60);
  const said = await p.locator(".timer").innerText();
  await shot("3_recording_after_recovery");
  const tEnd = now();
  await p.getByRole("button", { name: /End/ }).click();
  await p.getByRole("heading", { name: /Review/ }).waitFor({ timeout: 30000 });
  times.end_to_review_s = now() - tEnd;
  const v0 = await until(async () => { const v = await get(`/api/sessions/${sid}`); return v.status?.finished && v; }, 60);
  await until(async () => !(await p.getByText("still processing").count()), 10);
  times.end_to_all_entries_s = now() - tEnd;
  const all = (v) => [...v.unassigned, ...v.patients.flatMap((x) => x.entries)];
  const name = (e) => e.entry.drug.value;
  step("End, review screen", v0, `review screen after ${times.end_to_review_s.toFixed(2)} s, every entry there after ${times.end_to_all_entries_s.toFixed(2)} s`);
  const got = all(v0).map((e) => `${e.patient ?? "Unassigned"}: ${name(e)} ${e.entry.dose_value.value} ${e.entry.dose_unit.value} ${e.entry.route.value} (${e.basis}, ${e.intent})`);
  const lost = (Math.abs(v0.status.received_s - (Number(said.split(":")[0]) * 60 + Number(said.split(":")[1]))));
  step("Hands-free capture, no audio lost", all(v0).length === 4 && all(v0).every((e) => !e.missing_required.length && e.intent === (e.entry.drug.value === "nitroglycerin" ? "unclear" : "given")) && lost <= 2, `${v0.status.received_s.toFixed(1)} s stored, timer ${said}; ${got.join("; ")}`);
  await p.screenshot({ path: `${a.out}/4_review.png`, fullPage: true });
  // 5 what the review shows
  const find = (v, d) => all(v).find((e) => name(e) === d || e.suggestion?.drug === d || e.accepted_suggestion?.drug === d);
  const P1 = find(v0, "aspirin"), P2 = find(v0, a.second), U = find(v0, a.described), C = find(v0, "nitroglycerin");
  step("Named switch", P1?.patient === "P1" && P1.basis === "explicit" && P2?.patient === "P2" && P2.basis === "explicit", `aspirin on ${P1?.patient}, ${a.second} on ${P2?.patient}, both named`);
  const why = U?.flags.find((f) => f.code === "patient_unclear")?.message ?? "";
  step("New person goes to Unassigned", U && U.patient === null && why.includes("Somebody new"), why);
  const card = (d) => p.locator(".review-item", { has: p.locator("h3.drug-name", { hasText: new RegExp(`^${d}$`, "i") }) });
  const gtn = card("nitroglycerin"), confirm = gtn.getByRole("button", { name: "Confirm", exact: true });
  step("GTN: the app asks for patient and given", C?.patient === "P1" && C.basis === "carry_over" && C.intent === "unclear" && C.attention.includes("patient_assumed") && (await confirm.isDisabled()),
    `${C?.patient}, ${C?.basis}, intent ${C?.intent}, warning ${C?.attention.join(", ")}; Confirm is off until both are set`);
  // 6 check each number with the play button, before anything is confirmed
  const played = [];
  for (const e of all(v0)) {
    const [resp] = await Promise.all([p.waitForResponse((r) => r.url().includes("/audio?"), { timeout: 10000 }), card(name(e)).getByRole("button", { name: /^Play the audio of entry/ }).click()]);
    played.push(await p.evaluate(async (url) => {
      const x = [...document.querySelectorAll("audio")].find((x) => x.src === url);
      const d = (await new OfflineAudioContext(1, 16000, 16000).decodeAudioData(await (await fetch(url)).arrayBuffer())).getChannelData(0);
      const ended = x.ended || await new Promise((r) => { x.onended = () => r(true); setTimeout(() => r(false), 15000); });
      return { ended, s: x.duration, rms: Math.sqrt(d.reduce((t, v) => t + v * v, 0) / d.length) };
    }, resp.url()));
  }
  step("Check each number: play button on every entry", played.length === 4 && played.every((x) => x.ended && x.rms > 0.005), `${played.map((x) => x.s.toFixed(1)).join(" + ")} s played to the end`);
  // 7 review and confirm
  await gtn.getByRole("button", { name: /Patient 1: confirm/ }).click();
  await until(async () => find(await get(`/api/sessions/${sid}`), "nitroglycerin").basis !== "carry_over", 5);
  await gtn.getByRole("group", { name: "Ordered or given" }).getByRole("button", { name: "given" }).click();
  await until(async () => find(await get(`/api/sessions/${sid}`), "nitroglycerin").intent === "given", 5);
  await card(a.described).getByLabel("Assign patient").selectOption("P2");
  await until(async () => find(await get(`/api/sessions/${sid}`), a.described).patient === "P2", 5);
  // what the script tells the presenter to do if a value was misheard: enter it with Edit (the capture step above has failed then)
  const route = { aspirin: "PO", nitroglycerin: "SL", [a.described]: "IV", [a.second]: "IV" };
  let edited = 0;
  for (const e of all(await get(`/api/sessions/${sid}`)).filter((e) => e.missing_required.includes("route"))) {
    const c = card(name(e));
    await c.getByRole("button", { name: "Edit" }).click();
    await c.locator("form label", { hasText: "Route" }).locator("select").selectOption(route[name(e)]);
    await c.locator("form").getByRole("button", { name: "Save" }).click();
    await c.getByText("Required before confirming").waitFor({ state: "detached", timeout: 5000 });
    edited++;
  }
  let ticks = 0;
  for (const d of ["aspirin", "nitroglycerin", a.described, a.second]) {
    await card(d).getByRole("button", { name: "Confirm", exact: true }).click();
    const dialog = card(d).locator("dialog[open]");
    if (await until(() => dialog.count(), 0.6)) { for (const c of await dialog.locator('input[type="checkbox"]').all()) { await c.check(); ticks++; } await shot(`5_tick_${d}`); await dialog.locator(".btn-primary").click(); }
    await card(d).locator('article[data-status="confirmed"]').waitFor({ timeout: 5000 }).catch(() => {});
  }
  const v1 = await get(`/api/sessions/${sid}`);
  step("Review and confirm", all(v1).length === 4 && all(v1).every((e) => e.status === "confirmed"), `${all(v1).filter((e) => e.status === "confirmed").length} of 4 confirmed, ${ticks} ticks, ${edited} routes entered by hand`);
  await p.screenshot({ path: `${a.out}/6_confirmed.png`, fullPage: true });
  // 8 per-patient export
  const want = { P1: ["aspirin", "nitroglycerin"], P2: [a.described, a.second] }, out = [];
  let ok = true;
  for (const [pat, drugs] of Object.entries(want)) {
    const links = p.locator(`section[aria-label="${v1.patients.find((x) => x.patient === pat)?.label}"]`);
    const r = {};
    for (const [k, label] of [["pdf", /^PDF/], ["json", /^JSON/]]) {
      const href = await links.getByRole("link", { name: label }).getAttribute("href", { timeout: 5000 });
      r[k] = Buffer.from(await p.evaluate(async (h) => { const x = await fetch(h); if (!x.ok) throw new Error(x.status); return [...new Uint8Array(await x.arrayBuffer())]; }, href));
      writeFileSync(`${a.out}/${pat}.${k}`, r[k]);
    }
    const t = r.json.toString().toLowerCase(), others = Object.values(want).flat().filter((d) => !drugs.includes(d));
    const pdfText = execFileSync(a.python, ["-c", "import sys,pypdf;print(' '.join(p.extract_text() for p in pypdf.PdfReader(sys.argv[1]).pages).lower())", `${a.out}/${pat}.pdf`]).toString();
    const good = drugs.every((d) => t.includes(d) && pdfText.includes(d)) && !others.some((d) => t.includes(d) || pdfText.includes(d)) && !pdfText.includes("unconfirmed");
    ok &&= good; out.push(`${pat}: ${drugs.join(" + ")} ${good ? "" : "(WRONG CONTENT)"}`);
  }
  step("Per-patient export", ok, `PDF and JSON, ${out.join("; ")}`);
  const chain = await get("/api/audit/verify");
  step("Audit chain after the kill", chain.ok, `${chain.checked} rows verified`);
};
try { await main(); } catch (e) { step("stopped", false, String(e).split("\n")[0]); await shot("stopped").catch(() => {}); }
step("No request left the laptop", offsite.length === 0 && errs.length === 0, `${offsite.length} requests to another host, ${errs.length} page errors ${errs.join(" ")}`);
await b.close();
writeFileSync(`${a.out}/browser.json`, JSON.stringify({ steps, times }, null, 1));
