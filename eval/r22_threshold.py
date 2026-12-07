"""Round 22, part A: the sound-alike threshold of the drug match, swept on every dev set. Metrics only: no system file is changed.

    python -m eval.r22_threshold matches            # every approximate match, with what was really said
    python -m eval.r22_threshold sessions           # whole sessions at each threshold (slow), judged by eval.r20
    python -m eval.r22_threshold table              # the table and the choice

A match is APPROXIMATE when the heard words are no name or alias in the lexicon. Its similarity is the spelling similarity the system
already computes (RulesExtractor._spelling, 0 to 100). Below the threshold the entry's drug is the heard word with drug_not_in_lexicon.
    correct match   the recorded drug is one that was said in a line that the segment overlaps
    wrong guess     it is not
    silent wrong drug   (from the sessions) an entry with the wrong drug and no warning
The unit is the utterance: a repeat that merged into an earlier entry counts too."""
from __future__ import annotations

import json
import sys
from datetime import datetime

from eval import r20, r21
from eval import blind_scenes as bs
from eval import scenes as es
from eval.runlog import log_run
from jatayu import config
from jatayu.extract import rules
from jatayu.lexicon import Lexicon
from jatayu.session import attribution as at
from jatayu.session import routes

VALUES = [0, 70, 76, 79, 80.5, 82, 84, 86, 88, 92, 96]  # 0: round 20 (any sound match); 88: round 21 (now)
NOW = 88
OUT, WORK = config.ROOT / "results" / "r22" / "threshold", config.DATA_DIR / "r22-threshold"
SETS = {**{s: (root, r20.CACHE[s]) for s, root in r20.ROOTS.items()}, **{s: (root, "asr_cache.jsonl") for s, (_, root) in r21.NEW.items()}}
NAMES = {**r20.NAMES, "newperson": "new person", "outofrange": "out of range"}
T0 = datetime(2026, 12, 7, 10, 0).astimezone()


def said(scene: dict, a: float, b: float, exact) -> set[str]:
    """The lexicon drugs in the lines (as written) that the segment from a to b overlaps."""
    lines = scene.get("utterances") or scene["lines"]
    return {d for ln in lines if min(b, ln["end_s"]) - max(a, ln["start_s"]) > 0.2 for d in exact(ln["text"])}


def matches() -> list[dict]:
    lex = Lexicon.load()
    x = rules.RulesExtractor(lex)

    def exact(text: str) -> set[str]:
        nt = rules.normalise(text)
        return {m.canon for m in x._mentions(nt, set()) if m.kind == "drug" and m.known and m.score is None}

    rows = []
    for s in SETS:
        for scene, view in json.loads((r21.WORK / "D" / f"{s}.json").read_text()):
            for g in view["segments"]:
                text = g["transcript"] or ""
                norm = at.hide_tag_numbers(routes.normalise(text)[0])
                for e in x.extract(norm, T0):
                    d = getattr(e, "drug", None)
                    if d is None or not any(f.code == "sound_alike_drug" for f in e.flags) and lex.lookup_drug(d.raw or "") is not None:
                        continue
                    if not lex.has_drug(d.value):
                        continue  # not in the lexicon at any threshold
                    a, b = g["start_sample"] / es.RATE, g["end_sample"] / es.RATE
                    truth = said(scene, a, b, exact)
                    sim = round(100 * x._spelling("".join((d.raw or "").split()), d.value), 1)
                    rows.append({"set": s, "scene": scene["id"], "at_s": round(a, 1), "heard": d.raw, "similarity": sim, "recorded": d.value,
                                 "correct": d.value in truth, "said": sorted(truth), "entry": at.creates_entry(e, text), "asr": text,
                                 "spoken": " / ".join(ln["text"] for ln in (scene.get("utterances") or scene["lines"])
                                                      if min(b, ln["end_s"]) - max(a, ln["start_s"]) > 0.2)})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "matches.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return rows


def at_threshold(t: float):
    """Patch the extractor for this process: a drug matched approximately, with a similarity below t, is the heard word."""
    plain = rules.RulesExtractor._mentions if not hasattr(rules.RulesExtractor, "_plain") else rules.RulesExtractor._plain
    rules.RulesExtractor._plain = plain

    def patched(self, nt, blocked):
        self.never_guess = False
        out = []
        for m in plain(self, nt, blocked):
            if m.kind == "drug" and m.known and m.score is not None and m.score * 100 < t:
                m = rules.Mention("drug", " ".join(k.text for k in nt.tokens[m.i:m.j]), m.i, m.j, 1.0, known=False)
            out.append(m)
        return out

    rules.RulesExtractor._mentions = patched


def sessions() -> None:
    log_run(config.ROOT / "results", runner="eval.r22_threshold", split="all dev scene sets", part="sessions", tag="r22-threshold")
    base, _ = es.transcriber(None)
    for t in VALUES:
        at_threshold(t)
        (WORK / str(t)).mkdir(parents=True, exist_ok=True)
        m = {}
        for s, (root, cache) in SETS.items():
            asr = es.CachedASR(base, root / cache)
            run = es.run_scene if s in ("devA", "devB") else bs.run_scene
            pairs = [(json.loads((root / f"{sid}.json").read_text()), json.loads(json.dumps(run(sid, asr, root)["view"], default=str)))
                     for sid in es.scene_ids(root)]
            (WORK / str(t) / f"{s}.json").write_text(json.dumps(pairs), encoding="utf-8")
            x = r20.measure(s, pairs)
            drug = [e for e in x["entries"] if "drug" in e["wrong"]]
            m[s] = {"silent_wrong_drug": sum(not e["flagged"] for e in drug), "wrong_drug": len(drug), "silent_dangerous": x["silent_dangerous_errors"],
                    "dangerous": x["dangerous_errors"], "warned": x["warned"], "predicted": x["predicted"], "found": x["found"], "truth": x["truth"],
                    "asr_misses": asr.misses}
        (OUT / f"sessions_{t}.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
        print(t, {k: sum(v[k] for v in m.values()) for k in ("silent_wrong_drug", "silent_dangerous", "warned", "predicted", "found", "asr_misses")}, flush=True)


def table() -> None:
    rows = [json.loads(x) for x in (OUT / "matches.jsonl").read_text().splitlines()]
    rows = [r for r in rows if r["entry"]]
    sess = {t: json.loads((OUT / f"sessions_{t}.json").read_text()) for t in VALUES}
    kept = {t: [r for r in rows if r["similarity"] >= t] for t in VALUES}
    ok = lambda t: sum(r["correct"] for r in kept[t])  # noqa: E731
    bad = lambda t: sum(not r["correct"] for r in kept[t])  # noqa: E731
    silent = lambda t: sum(v["silent_wrong_drug"] for v in sess[t].values())  # noqa: E731
    print("| Threshold | Correct matches kept | Wrong guesses made | Silent wrong drugs | Silent dangerous errors | Warned entries per 10, all sets | Entries found |")
    print("|---|---|---|---|---|---|---|")
    fits = [t for t in VALUES if silent(t) == 0 and bad(t) <= bad(NOW)]
    best = max(fits, key=lambda t: (ok(t), t))
    for t in VALUES:
        s = sess[t].values()
        w, p = sum(v["warned"] for v in s), sum(v["predicted"] for v in s)
        name = f"**{t} (chosen)**" if t == best else f"{t} (now)" if t == NOW else f"{t} (round 20)" if t == 0 else str(t)
        print(f"| {name} | {ok(t)} of {ok(0)} | {bad(t)} | {silent(t)} | {sum(v['silent_dangerous'] for v in s)} | {10 * w / p:.2f} ({w}/{p}) | "
              f"{sum(v['found'] for v in s)} of {sum(v['truth'] for v in s)} |")
    print("\nPer set, correct kept / wrong guesses / silent wrong drugs:\n")
    print("| Threshold | " + " | ".join(NAMES.values()) + " |\n|---|" + "---|" * len(NAMES))
    for t in VALUES:
        c = [f"{sum(r['correct'] for r in kept[t] if r['set'] == s)} / {sum(not r['correct'] for r in kept[t] if r['set'] == s)} / {sess[t][s]['silent_wrong_drug']}"
             for s in NAMES]
        print(f"| {t} | " + " | ".join(c) + " |")
    for title, want in (("Every wrong guess (at any threshold up to its similarity)", False), ("Every correct match", True)):
        print(f"\n{title}:\n\n| Similarity | Set, scene | Heard | Would be recorded as | Spoken | Raw ASR text |\n|---|---|---|---|---|---|")
        for r in sorted((r for r in rows if r["correct"] is want), key=lambda r: r["similarity"]):
            print(f"| {r['similarity']} | {NAMES[r['set']]}, {r['scene']} | {r['heard']} | {r['recorded']} | {r['spoken']} | {r['asr']} |")


if __name__ == "__main__":
    {"matches": lambda: print(len(matches())), "sessions": sessions, "table": table}[sys.argv[1]]()
