"""Read-aloud scripts for real people (round 17, item 8): dev-B scenes as plain text, with their ground truth kept.

Real readers (Tier 2) read these in a noisy room. A script lists, per line, the clock time, the reader (A, B, C), the
words, and cues for silences and talking over each other. The ground truth (patient, drug, dose, unit, route, intent for
every entry) is written next to it as <scene>.truth.json, and is NOT in the text the readers see.

    python -m datagen.scene_scripts            # 6 dev-B scenes -> results/packets/round17/scene_scripts/

DEV-B synthetic scripts, written by a template: nobody has read them aloud yet."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from datagen.scenes import OUT_B, POOL_B
from jatayu import config

CHOSEN = ["devb-sc01", "devb-sc09", "devb-sc11", "devb-sc12", "devb-sc16", "devb-sc24"]
OUT = config.ROOT / "results" / "packets" / "round17" / "scene_scripts"
NOISE = {
    "siren": "a siren (an emergency-vehicle siren recording)",
    "engine": "an engine running (a diesel engine recording, or an engine idling nearby)",
}
SNR_WORDS = {20: "mild: you can speak normally and still hear each other easily",
             10: "moderate: you have to raise your voice a little",
             5: "loud: you have to speak up and the other reader is hard to hear"}


def _clock(s: float) -> str:
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def script_text(scene: dict) -> str:
    voices = list(dict.fromkeys(u["voice"] for u in scene["utterances"]))
    role = {v: chr(ord("A") + i) for i, v in enumerate(voices)}
    n_pat = scene["patients"]
    out = [
        f"SCENE {scene['id']}: read-aloud script",
        "=" * 60,
        f"Readers: {len(voices)} ({', '.join(role.values())}).  Length: about {_clock(scene['duration_s'])}.  "
        f"Patients in the scene: {n_pat}.",
        f"Noise: play {NOISE[scene['noise']]} from a speaker in the room, level {SNR_WORDS[scene['snr_db']]}. "
        f"(Nominal signal to noise {scene['snr_db']} dB; write the real room and level in the log.)",
        "",
        "HOW TO READ",
        "- One laptop microphone, hands-free mode started once, left running for the whole scene.",
        "- Read each line aloud once, in your own voice and at your own pace, at about the clock time shown (a few seconds",
        "  either way is fine). Say the words as written; do not add a patient number, a drug name or a route that is not",
        "  written. Numbers: say the dose the way it is written (for example 'zero point three milligrams').",
        "- '(silence N s)': say nothing for that long. '(talking over)': a second reader murmurs something unrelated",
        "  under the line (a different topic, not a drug, not a patient).",
        "- If you stumble, carry on with the next line. Do not repeat a line to fix it; note it in the log instead.",
        "",
        "LINES",
        "-----",
    ]
    prev_end = 0.0
    for i, u in enumerate(scene["utterances"]):
        gap = u["start_s"] - prev_end
        if gap > 12 and i > 0:
            out.append(f"        (silence {round(gap)} s)")
        cue = "  (talking over: reader " + role[voices[(voices.index(u["voice"]) + 1) % len(voices)]] + " murmurs about "\
              "something else)" if u["crosstalk"] else ""
        out.append(f"{_clock(u['start_s']):>5}  {role[u['voice']]}:  {u['text']}{cue}")
        prev_end = u["end_s"]
    out += ["", f"END of scene {scene['id']}. Stop the session.", ""]
    return "\n".join(out)


def truth(scene: dict) -> dict:
    lines = {}
    for i, u in enumerate(scene["utterances"]):
        if u["gold"]:
            lines.setdefault(u["gold"], []).append({"line": i, "clock": _clock(u["start_s"]), "says_given": u["given"]})
    return {
        "scene": scene["id"], "set": "dev-B synthetic", "patients": scene["patients"],
        "noise": scene["noise"], "nominal_snr_db": scene["snr_db"],
        "note": "Ground truth of the scripted scene. Patient numbers P1..P3 are the numbers the script says aloud. "
                "patient_cue says how the script names the patient for that entry: explicit (named before), explicit_after "
                "('for patient two'), carry (not named: the crew's last named patient), silent_switch (the crew turned to "
                "another patient without saying so: no system can know), stale (nothing named for over a minute), "
                "precedence_first / precedence_second_dose (same drug and dose within 20 s with another patient named in "
                "between; the second is a real second dose only for precedence_second_dose).",
        "entries": [{k: g.get(k) for k in ("id", "kind", "name", "dose", "unit", "route", "patient", "patient_cue", "intent",
                                          "spoken_minutes_ago")} | {"said_in_lines": lines[g["id"]]}
                    for g in scene["gold"]],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=OUT_B)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    assert POOL_B.name == "B"
    for sid in CHOSEN:
        scene = json.loads((a.root / f"{sid}.json").read_text())
        (a.out / f"{sid}.txt").write_text(script_text(scene), encoding="utf-8")
        (a.out / f"{sid}.truth.json").write_text(json.dumps(truth(scene), indent=1), encoding="utf-8")
        print(sid, f"{scene['duration_s']:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
