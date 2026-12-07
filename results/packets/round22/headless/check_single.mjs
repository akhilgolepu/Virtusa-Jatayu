// Round 22 headless check of the weak-match warning on the single-utterance card. node check_single.mjs <output folder>
import { chromium } from "playwright";
import { writeFileSync } from "node:fs";
const out = process.argv[2], log = [];
let failed = 0; const ok = (c, what) => { const l = `${c ? "ok  " : "FAIL"} ${what}`; console.log(l); log.push(l); failed += !c; };
const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 390, height: 900 } });
await p.goto("http://localhost:8019/"); await p.getByRole("button", { name: "New incident" }).click(); await p.waitForTimeout(500); await p.getByPlaceholder(/Or type/).fill("Injection, tramadol 50 mg, IV slow."); await p.getByRole("button", { name: "Send" }).click(); await p.waitForSelector(".entry");
const card = p.locator(".entry").first(), text = await card.innerText();
ok(/ketorolac/i.test(await card.locator("h3.drug-name").innerText()), "the nearest drug is still proposed: ketorolac");
ok((await card.locator(".heard").innerText()).includes("tramadol"), "the heard word is beside the drug: " + (await card.locator(".heard").innerText()));
ok((await card.locator(".did-you-mean").innerText()).includes("Weak match"), "the banner says weak match");
ok(/weak drug match/i.test(text), "the warning is in the list of checks");
await p.screenshot({ path: `${out}/single_weak_match.png` });
await b.close(); writeFileSync(`${out}/check_single.txt`, log.join("\n") + "\n"); process.exit(failed ? 1 : 0);
