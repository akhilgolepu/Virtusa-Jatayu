// Round 23 headless check of the "sounds like X" chip on the review screen (headless Chromium, no real device, no microphone).
// node check.mjs <ids.json> <output folder>
import { chromium } from "playwright";
import { readFileSync, writeFileSync } from "node:fs";
const ids = JSON.parse(readFileSync(process.argv[2], "utf8")), out = process.argv[3];
const log = []; const say = (...x) => { const l = x.join(" "); console.log(l); log.push(l); };
let failed = 0; const ok = (c, what) => { say(c ? "ok  " : "FAIL", what); failed += !c; };
const b = await chromium.launch();
const get = (p, i) => p.evaluate((i) => fetch(`/api/sessions/${i}`).then((r) => r.json()), i);
const all = (v) => [...v.unassigned, ...v.patients.flatMap((x) => x.entries)];
for (const [scene, id] of Object.entries(ids)) {
  say(`\n## ${scene}`);
  const p = await b.newPage({ viewport: { width: 390, height: 844 } }); // a phone's width
  const errs = []; p.on("pageerror", (e) => errs.push(String(e))); p.on("console", (m) => m.type() === "error" && errs.push(m.text()));
  await p.goto(`http://localhost:8019/session/${id}`); await p.waitForSelector(".review-item");
  const v = await get(p, id), want = all(v).filter((e) => e.suggestion);
  const groups = p.getByRole("group", { name: "Drug suggestion" });
  ok((await groups.count()) === want.length && want.length > 0, `${want.length} suggestion(s) on the screen, as in the view`);
  for (const e of want) ok(e.entry.drug.value === e.entry.drug.raw.toLowerCase() && e.entry.drug.value !== e.suggestion.drug, `before the tap the stored drug is the heard word "${e.entry.drug.value}"; suggested: ${e.suggestion.drug}`);
  const shown = await p.locator(".entry", { has: groups }).evaluateAll((c) => c.map((x) => [x.querySelector("h3.drug-name").textContent, x.querySelector(".chip").textContent.trim(),
    parseFloat(getComputedStyle(x.querySelector("h3.drug-name")).fontSize), parseFloat(getComputedStyle(x.querySelector(".chip")).fontSize)]));
  shown.forEach(([t, chip, a, b], i) => ok(t === want[i].suggestion.heard && chip.startsWith("sounds like " + want[i].suggestion.drug) && b < a, `main text "${t}" (${a} px), chip "${chip}" (${b} px)`));
  await groups.first().scrollIntoViewIfNeeded();
  await p.screenshot({ path: `${out}/${scene}.png` });
  if (scene.startsWith("C10")) { // the right drug: take it
    const e = want[0];
    await groups.first().getByRole("button", { name: `sounds like ${e.suggestion.drug}` }).click();
    await p.getByText("ACCEPTED SUGGESTION", { exact: true }).waitFor();
    const w = await get(p, id), a = all(w).find((x) => x.entry.id === e.entry.id);
    ok(a.entry.drug.value === e.suggestion.drug && a.entry.drug.raw === e.entry.drug.raw, `one tap: the drug is now ${a.entry.drug.value}, heard "${a.entry.drug.raw}"`);
    ok(a.status !== "confirmed", "the entry itself is still unconfirmed");
    ok(w.counts.accepted_suggestion === 1 && w.counts.from_recording === v.counts.from_recording - 1, `counted separately: ${JSON.stringify(w.counts)}`);
    ok((await groups.count()) === want.length - 1, "the suggestion is gone from the card");
    await p.getByText("ACCEPTED SUGGESTION", { exact: true }).scrollIntoViewIfNeeded();
    await p.screenshot({ path: `${out}/${scene}_after_tap.png` });
  }
  ok(errs.length === 0, `no page errors ${errs}`);
}
await b.close();
say(`\n${failed ? failed + " FAILED" : "all checks passed"}`);
writeFileSync(`${out}/check.txt`, log.join("\n") + "\n");
process.exit(failed ? 1 : 0);
