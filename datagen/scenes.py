"""Synthetic dev scenes for hands-free incident mode (round 16): DEV (synthetic scenes), never a headline.

A scene is 2-10 minutes of scripted crew talk: 1-3 patients, 2-4 Piper voices, patient tags, orders, closed-loop
repeats, chatter (some of it naming drugs), long silences, cross-talk, and siren or engine noise (ESC-50 fold 4, the
dev noise bank, CC BY-NC) at SNR 20, 10 or 5 dB. Each scene has ground truth per entry.

The scripts deliberately include the cases the system cannot get right from words alone, so the report measures them:
  silent_switch   the crew turns to another patient without saying so (carry-over names the wrong one);
  stale           nothing has named a patient for over a minute (should end up unassigned);
  precedence_*    the same drug and dose within 20 s with another patient named in between;
  distractor      a drug named but not given ("do we have more adrenaline").

Audio and ground truth go to data/scenes/dev/ (git-ignored) and are rebuilt from the seed:
    python -m datagen.scenes"""
from __future__ import annotations

import argparse
import csv
import json
import random
import wave
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from datagen.noise import ESC50, FOLDS
from datagen.voices import VOICES
from jatayu import config
from jatayu.audio import decode_to_16k

RATE = 16000
OUT = config.DATA_DIR / "scenes" / "dev"
OUT_B = config.DATA_DIR / "scenes" / "devB"
NUM = {"P1": "one", "P2": "two", "P3": "three"}

# spoken name, lexicon name, dose, unit code, unit as spoken, route code, route as spoken
MEDS = [
    ("adrenaline", "epinephrine", 1, "mg", "milligram", "IV", "IV"),
    ("adrenaline", "epinephrine", 0.5, "mg", "milligrams", "IM", "IM"),
    ("aspirin", "aspirin", 300, "mg", "milligrams", "PO", "orally"),
    ("ondansetron", "ondansetron", 4, "mg", "milligrams", "IV", "IV"),
    ("morphine", "morphine", 5, "mg", "milligrams", "IV", "IV"),
    ("amiodarone", "amiodarone", 300, "mg", "milligrams", "IV", "IV"),
    ("atropine", "atropine", 1, "mg", "milligram", "IV", "IV"),
    ("naloxone", "naloxone", 0.4, "mg", "milligrams", "IM", "IM"),
    ("midazolam", "midazolam", 5, "mg", "milligrams", "IM", "IM"),
    ("glucagon", "glucagon", 1, "mg", "milligram", "IM", "IM"),
    ("fentanyl", "fentanyl", 100, "mcg", "micrograms", "IN", "intranasal"),
    ("salbutamol", "salbutamol", 5, "mg", "milligrams", "NEB", "nebulised"),
    ("paracetamol", "paracetamol", 1, "g", "gram", "IV", "IV"),
    ("ketamine", "ketamine", 25, "mg", "milligrams", "IV", "IV"),
]
# lexicon name, line, gold intent
PROCS = [("cpr", "CPR started.", "given"), ("tourniquet", "Tourniquet applied to the left leg.", "given"),
         ("splinting", "Splint applied to the right arm.", "given"), ("cpr", "Start CPR.", "ordered")]
INTROS = ["Patient {n} is a sixty year old with chest pain.", "Over here, patient {n} fell from a ladder.",
          "Patient {n} is not responding to me.", "This is patient {n}, short of breath.",
          "Okay, patient {n} has a bad leg wound."]
SWITCH = ["Back to patient {n}.", "Looking at patient {n} now.", "Patient {n} again."]
CHATTER = [
    "Can you grab the stretcher from the back.", "Traffic is really bad on the ring road today.",
    "Call the hospital and tell them we are ten minutes out.", "Where did I leave my gloves.",
    "Sir, please stay back, give us some room.", "His wife says he was fine this morning.",
    "Watch the step on your way out.", "I will drive, you stay with them.", "It is getting dark, switch on the lights.",
    "Can someone move that car.", "You are doing well, just keep looking at me.", "What time did your shift start.",
    "The lift is not working, we take the stairs.", "Keep the family informed.", "Radio is breaking up again.",
]
DISTRACTORS = ["Do we have more adrenaline in the bag?", "Remember to restock the morphine after this.",
               "Is there any aspirin left in the drawer?", "Any allergy to paracetamol?",
               "The atropine box is under the seat."]


ORD = {"P1": "first", "P2": "second", "P3": "third"}


@dataclass(frozen=True)
class Pool:
    """The wording of a scene set. dev-A (seed 16) is POOL_A; dev-B (round 17, a different seed) uses POOL_B with
    different sentences, doses, route words and cue words, so tuning on dev-A cannot see dev-B's wording."""
    name: str
    meds: list
    procs: list
    intros: list
    switch: list
    chatter: list
    distractors: list
    tag_between: list  # a second patient named between two lines (precedence cases)
    first: dict  # style -> format string over {p}
    echo_order: list  # a crew mate's "drawing up" line
    echo_given: list  # the closed-loop "given" line
    ago_minutes: int = 5


POOL_A = Pool("A", MEDS, PROCS, INTROS, SWITCH, CHATTER, DISTRACTORS,
              ["Patient {n} is complaining of leg pain."],
              {"closed_loop": "give {p}", "given": "{p} given", "ordered": "give {p}", "no_cue": "{p}",
               "ago": "{p} given five minutes ago"},
              ["{P}, drawing up."], ["{P} given."])

# round 17, dev-B: new sentences, other doses and routes, spelled-out routes, ordinals ("the second patient"), other cue words
MEDS_B = [
    ("adrenaline", "epinephrine", 0.3, "mg", "milligrams", "IM", "IM"),
    ("adrenaline", "epinephrine", 1, "mg", "milligram", "IV", "intravenous"),
    ("aspirin", "aspirin", 150, "mg", "milligrams", "PO", "by mouth"),
    ("ondansetron", "ondansetron", 8, "mg", "milligrams", "IV", "intravenous"),
    ("morphine", "morphine", 10, "mg", "milligrams", "IM", "intramuscular"),
    ("morphine", "morphine", 2.5, "mg", "milligrams", "IV", "IV"),
    ("amiodarone", "amiodarone", 150, "mg", "milligrams", "IV", "IV"),
    ("atropine", "atropine", 0.5, "mg", "milligrams", "IV", "intravenous"),
    ("naloxone", "naloxone", 2, "mg", "milligrams", "IN", "intranasal"),
    ("midazolam", "midazolam", 10, "mg", "milligrams", "IM", "IM"),
    ("glucagon", "glucagon", 1, "mg", "milligram", "IM", "intramuscular"),
    ("fentanyl", "fentanyl", 50, "mcg", "micrograms", "IV", "IV"),
    ("salbutamol", "salbutamol", 2.5, "mg", "milligrams", "NEB", "nebulised"),
    ("paracetamol", "paracetamol", 1, "g", "gram", "IV", "intravenous"),
    ("ketamine", "ketamine", 50, "mg", "milligrams", "IM", "IM"),
    ("hydrocortisone", "hydrocortisone", 200, "mg", "milligrams", "IV", "IV"),
    ("diazepam", "diazepam", 10, "mg", "milligrams", "IV", "IV"),
    ("furosemide", "furosemide", 40, "mg", "milligrams", "IV", "intravenous"),
]
PROCS_B = [("cpr", "CPR is going on.", "given"), ("tourniquet", "Tourniquet is on above the left knee.", "given"),
           ("splinting", "Splinted the right wrist.", "given"), ("cpr", "Let's start CPR.", "ordered")]
POOL_B = Pool(
    "B", MEDS_B, PROCS_B,
    ["We have patient {n} here, a man of about forty with chest pain.", "Patient {n} has a deep cut on the forearm.",
     "I am with patient {n}, breathing fast.", "Patient {n} is awake but confused.", "The {o} patient is conscious and talking.",
     "Okay, patient {n} twisted her ankle."],
    ["Moving over to patient {n}.", "Now patient {n}.", "Checking on the {o} patient."],
    ["The ambulance is blocking the road, can you move it.", "Hold the door for us please.", "Is anyone from the family here.",
     "Bring the monitor over.", "We need more light on this side.", "Police are on their way.",
     "I will radio dispatch for a second unit.", "Mind the glass on the floor.", "What is the address again.",
     "Let me check the equipment bag.", "He keeps asking for his phone.", "Can you hold this for a second.",
     "The road is closed ahead, we take the bypass.", "I need a pen and some paper.", "Somebody get a blanket.",
     "Tell control we are leaving now."],
    ["Did we restock the ketamine last week?", "Check whether the naloxone is in date.", "The fentanyl needs a witness signature.",
     "Who has the key to the drug cabinet, I need the glucagon?", "The label says amiodarone is 150 milligrams per vial."],
    ["Patient {n} says his chest hurts."],
    {"closed_loop": "administer {p}", "given": "gave {p}", "ordered": "let's give {p}", "no_cue": "{p}",
     "ago": "gave {p} two minutes ago"},
    ["Drawing up {p}."], ["{P} administered.", "Pushed {p}."], ago_minutes=2)


@dataclass
class Line:
    gap: float
    role: int
    text: str
    kind: str  # clinical | tag | chatter | distractor
    gold: str | None = None  # gold entry id
    given: bool = False  # this utterance states it was given
    crosstalk: bool = False


@dataclass
class Script:
    rng: random.Random
    patients: list[str]
    roles: int
    lines: list[Line] = field(default_factory=list)
    gold: list[dict] = field(default_factory=list)
    named: str | None = None  # the last patient named aloud
    focus: str | None = None  # who the crew is really treating
    since_tag: float = 0.0  # rough seconds since the last tag (gaps + 3 s a line)
    used: set = field(default_factory=set)
    pool: Pool = field(default_factory=lambda: POOL_A)

    def say(self, text: str, kind: str, *, gap: float | None = None, role: int | None = None, **kw) -> None:
        gap = self.rng.uniform(0.8, 6.0) if gap is None else gap
        role = self.rng.randrange(self.roles) if role is None else role
        self.lines.append(Line(gap, role, text, kind, **kw))
        self.since_tag += gap + 3.0

    def tag(self, patient: str, *, templates=None) -> None:
        templates = self.pool.intros if templates is None else templates
        self.say(self.rng.choice(templates).format(n=NUM[patient], o=ORD[patient]), "tag")
        self.named, self.focus, self.since_tag = patient, patient, 3.0

    def new_gold(self, patient: str, cue: str, intent: str, **fields) -> dict:
        g = {"id": f"G{len(self.gold) + 1}", "patient": patient, "patient_cue": cue, "intent": intent,
             "spoken_minutes_ago": None, **fields}
        self.gold.append(g)
        return g

    def med(self) -> tuple:
        meds = self.pool.meds
        pool = [m for m in meds if (m[1], m[2]) not in self.used] or meds
        m = self.rng.choice(pool)
        self.used.add((m[1], m[2]))
        return m


def _phrase(m: tuple) -> str:
    spoken, _, dose, _, unit, _, route = m
    return f"{spoken} {dose:g} {unit} {route}"


def _gold_med(s: Script, m: tuple, patient: str, cue: str, intent: str) -> dict:
    return s.new_gold(patient, cue, intent, kind="medication", name=m[1], dose=float(m[2]), unit=m[3], route=m[5])


def _cap(templates: list, p: str, rng: random.Random) -> str:
    """One of the pool's echo lines for the phrase p, first letter capitalised. A single template draws no random number."""
    t = rng.choice(templates) if len(templates) > 1 else templates[0]
    return t.format(p=p, P=f"{p[0].upper()}{p[1:]}")


def medication_block(s: Script) -> None:
    rng = s.rng
    m = s.med()
    p = _phrase(m)
    cue = rng.choices(["explicit", "explicit_after", "carry", "silent_switch", "stale"], [30, 8, 42, 10, 10])[0]
    if len(s.patients) < 2 and cue == "silent_switch":
        cue = "carry"
    if cue == "carry" and (s.named is None or s.since_tag > 30):
        s.tag(s.focus or rng.choice(s.patients), templates=s.pool.switch if s.focus else s.pool.intros)
    gap = None
    patient = s.focus or rng.choice(s.patients)
    prefix, suffix = "", ""
    if cue in ("explicit", "explicit_after"):
        patient = rng.choice(s.patients)
        if cue == "explicit":
            prefix = f"Patient {NUM[patient]}, "
        else:
            suffix = f" for patient {NUM[patient]}"
    elif cue == "silent_switch":
        if s.named is None or s.since_tag > 30:
            s.tag(rng.choice(s.patients))
        patient = rng.choice([x for x in s.patients if x != s.named])
    elif cue == "stale":
        gap = rng.uniform(65, 85)
        patient = s.focus or s.patients[0]
    style = rng.choices(["closed_loop", "given", "ordered", "no_cue", "ago"], [35, 35, 10, 10, 10])[0]
    intent = {"closed_loop": "given", "given": "given", "ordered": "ordered", "no_cue": "unclear", "ago": "given"}[style]
    g = _gold_med(s, m, patient, cue, intent)
    first = s.pool.first[style].format(p=p)
    if style == "ago":
        g["spoken_minutes_ago"] = s.pool.ago_minutes
    text = f"{prefix}{first}{suffix}."
    s.say(text[0].upper() + text[1:], "clinical", gap=gap, role=0, gold=g["id"],
          given=style in ("given", "ago"), crosstalk=rng.random() < 0.12)
    if style == "closed_loop":
        other = 1 % s.roles
        if rng.random() < 0.6:
            s.say(_cap(s.pool.echo_order, p, rng), "clinical", gap=rng.uniform(1.0, 3.0), role=other, gold=g["id"])
        s.say(_cap(s.pool.echo_given, p, rng), "clinical", gap=rng.uniform(2.0, 5.0), role=other, gold=g["id"], given=True)
    if prefix or suffix:
        s.named, s.focus, s.since_tag = patient, patient, 3.0
    else:
        s.focus = patient


def precedence_block(s: Script) -> None:
    """The same drug and dose within 20 s, with another patient named in between."""
    a, b = s.rng.sample(s.patients, 2)
    m = s.med()
    p = _phrase(m)
    second_dose = s.rng.random() < 0.5
    g = _gold_med(s, m, a, "precedence_first", "given")
    s.say(f"Patient {NUM[a]}, {p} given.", "clinical", role=0, gold=g["id"], given=True)
    s.say(s.pool.tag_between[0].format(n=NUM[b]), "tag", gap=s.rng.uniform(1.0, 3.0), role=0)
    g2 = _gold_med(s, m, b, "precedence_second_dose", "given") if second_dose else g
    s.say(_cap(s.pool.echo_given, p, s.rng), "clinical", gap=s.rng.uniform(1.0, 3.0), role=1 % s.roles, gold=g2["id"],
          given=True)
    s.named = b
    s.focus = b
    s.since_tag = 5.0


def procedure_block(s: Script) -> None:
    patient = s.rng.choice(s.patients)
    name, line, intent = s.rng.choice(s.pool.procs)
    g = s.new_gold(patient, "explicit", intent, kind="procedure", name=name)
    s.say(f"Patient {NUM[patient]}, {line[0].lower() if line[1].islower() else line[0]}{line[1:]}", "clinical", role=0,
          gold=g["id"], given=intent == "given")
    s.named, s.focus, s.since_tag = patient, patient, 3.0


def build_script(rng: random.Random, n_patients: int, roles: int, target_s: float, pool: Pool = POOL_A) -> Script:
    s = Script(rng, [f"P{i + 1}" for i in range(n_patients)], roles, pool=pool)
    s.tag("P1")
    done_precedence = False
    elapsed = lambda: sum(x.gap + 3.0 for x in s.lines)  # noqa: E731
    while elapsed() < target_s:
        kind = rng.choices(["med", "chatter", "distractor", "proc", "tag", "precedence"], [34, 34, 6, 8, 12, 6])[0]
        if kind == "precedence" and (n_patients < 2 or done_precedence):
            kind = "chatter"
        if kind == "med":
            medication_block(s)
        elif kind == "chatter":
            for _ in range(rng.randint(1, 3)):
                s.say(rng.choice(s.pool.chatter), "chatter")
        elif kind == "distractor":
            s.say(rng.choice(s.pool.distractors), "distractor")
        elif kind == "proc":
            procedure_block(s)
        elif kind == "tag":
            s.tag(rng.choice(s.patients), templates=s.pool.switch)
        else:
            precedence_block(s)
            done_precedence = True
    return s


# ---- audio ----------------------------------------------------------------------------------------------------------
def noise_files(category: str) -> list[Path]:
    with open(ESC50 / "meta" / "esc50.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return sorted(ESC50 / "audio" / r["filename"] for r in rows if r["category"] == category and r["fold"] in FOLDS["dev"])


def _noise_track(category: str, n: int, rng: random.Random) -> np.ndarray:
    files = noise_files(category)
    parts, total = [], 0
    while total < n:
        x, _ = decode_to_16k(rng.choice(files).read_bytes())
        parts.append(x)
        total += len(x)
    return np.concatenate(parts)[:n]


def _speech(voice, text: str) -> np.ndarray:
    from datagen.tts import synthesize

    x, _ = decode_to_16k(synthesize(voice, text))
    peak = float(np.abs(x).max()) or 1.0
    return (x / peak * 0.5).astype(np.float32)


def render(script: Script, voices: list, noise: str, snr_db: float, rng: random.Random) -> tuple[np.ndarray, list[dict]]:
    parts: list[tuple[int, np.ndarray]] = []
    utterances = []
    cursor = RATE  # one second before the first word
    for i, line in enumerate(script.lines):
        x = _speech(voices[line.role], line.text)
        cursor += int(line.gap * RATE)
        parts.append((cursor, x))
        u = {"i": i, "start_s": round(cursor / RATE, 3), "end_s": round((cursor + len(x)) / RATE, 3),
             "voice": voices[line.role].id, "text": line.text, "kind": line.kind, "gold": line.gold, "given": line.given,
             "crosstalk": line.crosstalk}
        if line.crosstalk:
            other = voices[(line.role + 1) % len(voices)]
            y = _speech(other, rng.choice(script.pool.chatter)) * 0.5  # about 6 dB under the clinical line
            parts.append((cursor + int(0.3 * RATE), y))
        utterances.append(u)
        cursor += len(x)
    n = max(at + len(x) for at, x in parts) + RATE * 2
    clean = np.zeros(n, np.float32)
    for at, x in parts:
        clean[at:at + len(x)] += x
    speech_power = float(np.mean(np.concatenate([x for _, x in parts]) ** 2))
    track = _noise_track(noise, n, rng)
    noise_power = float(np.mean(track ** 2))
    mixed = clean + track * np.sqrt(speech_power / (noise_power * 10 ** (snr_db / 10)))
    peak = float(np.abs(mixed).max())
    if peak > 0.99:
        mixed *= 0.99 / peak
    return mixed.astype(np.float32), utterances


def write_wav(path: Path, samples: np.ndarray) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)  # noqa: E702
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


# The 90-second demo: two patients, two speakers, siren at 10 dB. (gap seconds, speaker, line)
DEMO = [
    (0.5, 0, "Patient one is a sixty year old with chest pain."),
    (2.0, 0, "Give aspirin 300 milligrams orally."),
    (4.0, 1, "Aspirin 300 milligrams orally given."),
    (4.0, 1, "Can you grab the stretcher from the back."),
    (4.0, 0, "Over here, patient two fell from a ladder."),
    (2.0, 0, "Morphine 5 milligrams IV given."),
    (4.0, 1, "Do we have more adrenaline in the bag?"),
    (4.0, 0, "Patient two, tourniquet applied to the left leg."),
    (4.0, 1, "Both patients get paracetamol 1 gram IV."),
    (4.0, 0, "Patient one, ondansetron 4 milligrams IV."),
    (4.0, 1, "Traffic is really bad on the ring road today."),
]


def build_demo(out: Path = OUT) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(90)
    script = Script(rng, ["P1", "P2"], 2)
    script.lines = [Line(gap, role, text, "clinical") for gap, role, text in DEMO]
    voices = [v for v in VOICES if v.id in ("lessac", "alan")]
    audio, utterances = render(script, voices, "siren", 10, rng)
    write_wav(out / "demo-two-patients.wav", audio)
    (out / "demo-two-patients.json").write_text(json.dumps({"id": "demo-two-patients", "utterances": utterances,
                                                            "duration_s": round(len(audio) / RATE, 1)}, indent=1))
    print(f"demo: {len(audio) / RATE:.0f} s")
    return out / "demo-two-patients.wav"


def plan_b(count: int = 24) -> list[dict]:
    """dev-B settings (round 17): 1-3 patients in a different order, noise and SNR phased differently from dev-A."""
    out = []
    for i in range(count):
        target = 520 if i in (7, 19) else 250 if i % 4 == 1 else 150
        out.append({"id": f"devb-sc{i + 1:02d}", "target_s": target, "patients": [2, 1, 3, 3, 1, 2][i % 6],
                    "speakers": 2 + ((i + 1) % 3), "noise": ("engine", "siren")[i % 2], "snr_db": (5, 20, 10)[(i // 2) % 3]})
    return out


def plan(count: int = 24) -> list[dict]:
    """Scene settings: lengths 2-10 min, 1-3 patients, 2-4 speakers, siren and engine at the three SNRs."""
    out = []
    for i in range(count):
        target = 560 if i in (11, 23) else 270 if i % 4 == 3 else 150
        out.append({"id": f"dev-sc{i + 1:02d}", "target_s": target, "patients": [1, 2, 3, 2][i % 4] if i % 4 != 3 else 3,
                    "speakers": 2 + (i % 3), "noise": ("siren", "engine")[i % 2], "snr_db": (20, 10, 5)[(i // 2) % 3]})
    return out


def build(out: Path = OUT, count: int = 24, seed: int = 16, pool: Pool = POOL_A, only_script: bool = False) -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    index = []
    for k, cfg in enumerate((plan_b if pool.name == "B" else plan)(count)):
        rng = random.Random(seed * 1000 + k)
        script = build_script(rng, cfg["patients"], cfg["speakers"], cfg["target_s"], pool)
        voices = rng.sample(VOICES, cfg["speakers"])
        audio, utterances = render(script, voices, cfg["noise"], cfg["snr_db"], rng)
        duration = round(len(audio) / RATE, 1)
        write_wav(out / f"{cfg['id']}.wav", audio)
        said = {u["gold"] for u in utterances if u["gold"]}
        scene = {**cfg, "seed": seed, "set": pool.name, "duration_s": duration, "voices": [v.id for v in voices],
                 "gold": [g for g in script.gold if g["id"] in said], "utterances": utterances}
        (out / f"{cfg['id']}.json").write_text(json.dumps(scene, indent=1), encoding="utf-8")
        index.append({k_: scene[k_] for k_ in ("id", "duration_s", "patients", "speakers", "noise", "snr_db")}
                     | {"entries": len(scene["gold"])})
        print(f"{cfg['id']}: {duration:.0f} s, {len(scene['gold'])} gold entries", flush=True)
    (out / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    return index


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--count", type=int, default=24)
    ap.add_argument("--seed", type=int, default=16)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--set", choices=["A", "B"], default="A", help="A: dev-A (round 16, seed 16); B: dev-B (round 17, seed 17)")
    ap.add_argument("--demo", action="store_true", help="only the 90-second two-patient demo scene")
    a = ap.parse_args()
    a.out = a.out or (OUT_B if a.set == "B" else OUT)
    if a.demo:
        build_demo(a.out)
    elif a.set == "B":
        build(a.out, a.count, 17 if a.seed == 16 else a.seed, POOL_B)
    else:
        build(a.out, a.count, a.seed)
