"""Round 17 microphone pre-flight in headless Chromium: real getUserMedia on Chrome's fake capture device (the demo wav
played as the microphone). Scenarios: check + 5 s test, permission denied, no device, 44.1/48 kHz context fallback,
device ended mid-session."""
import sys, json, time
from pathlib import Path
from playwright.sync_api import sync_playwright
S = Path(__file__).parent
URL = "http://127.0.0.1:8077/session"
FAKE = ["--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={S/'demo.wav'}", "--autoplay-policy=no-user-gesture-required"]
out = {}

def page_for(p, args, perms=None):
    b = p.chromium.launch(args=args)
    ctx = b.new_context(permissions=perms or [], viewport={"width": 1100, "height": 1000})
    pg = ctx.new_page()
    pg.on("dialog", lambda d: d.accept())
    return b, pg

with sync_playwright() as p:
    # A: fake device, permission granted: check, 5 s test (requests logged: nothing may be sent)
    b, pg = page_for(p, FAKE + ["--use-fake-ui-for-media-stream"], ["microphone"])
    reqs = []
    pg.on("request", lambda r: reqs.append((r.method, r.url.split("8077")[1])))
    pg.goto(URL); pg.get_by_role("button", name="Check microphone").wait_for()
    pg.get_by_text("Say the patient, the drug, the dose, the route").wait_for()
    pg.get_by_role("button", name="Check microphone").click()
    pg.wait_for_timeout(2500)
    out["A_check_note"] = pg.locator("[role=status]").first.inner_text()
    lvl = pg.get_by_role("meter").get_attribute("aria-valuenow"); out["A_meter_db"] = lvl
    before = len(reqs)
    pg.get_by_role("button", name="Record 5 s test").click()
    pg.wait_for_selector("#mic-result", timeout=30000)
    out["A_result"] = pg.locator("#mic-result").inner_text()
    pg.wait_for_timeout(1500)
    out["A_requests_during_test"] = [r for r in reqs[before:]]
    out["A_options"] = pg.locator("select[aria-label=Microphone] option").all_inner_texts()
    pg.screenshot(path=S / "ui_mic.png")
    b.close()

    # B/C/F: getUserMedia refuses with the error names browsers use (headless Chromium cannot show a real prompt or
    # unplug a device, so these are SIMULATED rejections of the same DOMException names)
    for key, name in (("B_denied", "NotAllowedError"), ("C_no_device", "NotFoundError"), ("F_in_use", "NotReadableError")):
        b, pg = page_for(p, FAKE + ["--use-fake-ui-for-media-stream"], ["microphone"])
        pg.add_init_script(f"navigator.mediaDevices.getUserMedia = async () => {{ throw new DOMException('x', '{name}'); }};")
        pg.goto(URL); pg.get_by_role("button", name="Check microphone").click(); pg.wait_for_timeout(1500)
        out[key] = pg.locator(".banner").first.inner_text()
        if key == "B_denied":
            out["B_sessions_before"] = pg.evaluate("() => fetch('/api/sessions').then(r => r.json()).then(x => x.length)")
            # Start must also refuse cleanly and leave no session behind
            pg.locator("h2").click(); pg.keyboard.press("Space"); pg.get_by_role("button", name="I understand").click(); pg.wait_for_timeout(1500)
            out["B_start_refused"] = pg.locator("[role=alert]").first.inner_text()
            out["B_sessions_created"] = pg.evaluate("() => fetch('/api/sessions').then(r => r.json()).then(x => x.length)")
        b.close()

    # D: a browser that will not run a 16 kHz context: 44.1 and 48 kHz contexts, converted in the page
    for rate in (44100, 48000):
        b, pg = page_for(p, FAKE + ["--use-fake-ui-for-media-stream"], ["microphone"])
        pg.add_init_script(f"""(() => {{ const Orig = window.AudioContext;
          window.AudioContext = class extends Orig {{ constructor(o) {{ super({{ sampleRate: {rate} }}); }} }}; }})();""")
        pg.goto(URL); pg.get_by_role("button", name="Check microphone").click(); pg.wait_for_timeout(2500)
        out[f"D{rate}_note"] = pg.locator("[role=status]").first.inner_text()
        pg.get_by_role("button", name="Record 5 s test").click(); pg.wait_for_selector("#mic-result", timeout=30000)
        out[f"D{rate}_result"] = pg.locator("#mic-result").inner_text()
        pg.locator("h2").click(); pg.keyboard.press("Space")
        pg.evaluate("() => { window.__streams = []; const g = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices); navigator.mediaDevices.getUserMedia = async (c) => { const s = await g(c); window.__streams.push(s); return s; }; }")
        pg.get_by_role("button", name="I understand").click()
        pg.wait_for_timeout(12000)
        out[f"D{rate}_recording"] = pg.locator("main").inner_text()[:300].replace("\n", " | ")
        if rate == 48000:  # E: the microphone ends mid-session (device unplugged): simulated with the track's ended event
            pg.evaluate("() => window.__streams.at(-1).getAudioTracks().forEach(t => t.dispatchEvent(new Event('ended')))")
            pg.wait_for_timeout(2500)
            out["E_after_end_event"] = pg.locator("main").inner_text()[:700].replace("\n", " | ")
            out["E_has_resume"] = pg.get_by_role("button", name="Resume recording").count()
            pg.screenshot(path=S / "ui_mic_interrupted.png")
            pg.get_by_role("button", name="Resume recording").click(); pg.wait_for_timeout(8000)
        pg.get_by_role("button", name="End").click(); pg.wait_for_url("**/session/*", timeout=60000)
        sid = pg.url.rsplit("/", 1)[1]
        pg.wait_for_timeout(3000)
        st = pg.evaluate(f"() => fetch('/api/sessions/{sid}/status').then(r => r.json())")
        out[f"D{rate}_server"] = {k: st[k] for k in ("received_s", "chunks")}
        out[f"D{rate}_sid"] = sid
        b.close()
print(json.dumps(out, indent=1))
(S / "uimic.json").write_text(json.dumps(out, indent=1))
