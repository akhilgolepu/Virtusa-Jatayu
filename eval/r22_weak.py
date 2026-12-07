"""Round 22, part C: how many entries of the single-utterance path get the new weak_drug_match warning, and on which words.

    python -m eval.r22_weak > results/r22/C/weak_matches.md

Piper dev (synthetic speech, the saved transcripts every Piper dev run uses) and the typed blind v1 sentences. The drug is right if the
sentence's reference has it."""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime

from eval import blind
from eval.drug_identity import SPEECH
from datagen.splits import load_split
from jatayu.extract.rules import SOUND_SPELLING_MIN, RulesExtractor
from jatayu.lexicon import Lexicon


def main() -> int:
    lex = Lexicon.load()
    x = RulesExtractor(lex)
    dev = {u.id: u for u in load_split("dev")}
    speech = [(dev[r["utt_id"]], r["text"]) for r in map(json.loads, SPEECH.read_text().splitlines()) if r.get("path", "").startswith("tts/")]
    typed = blind.convert()
    typed = [(u, u.text) for u in (typed[0] if isinstance(typed, tuple) else typed)]
    print("| Set | Drug entries | Matched by sound, tick needed (as before) | **New warning: weak match** | ... the drug is right | ... wrong |\n|---|---|---|---|---|---|")
    words: dict[str, Counter] = {}
    for name, pairs in (("Piper dev", speech), ("typed blind v1", typed)):
        n, words[name] = Counter(), Counter()
        for u, text in pairs:
            gold = {g.drug.value for g in u.entries if g.drug is not None}
            for e in x.extract(text, datetime.fromisoformat(u.capture_time)):
                if e.kind != "medication" or e.drug.value is None:
                    continue
                codes = {f.code for f in e.flags}
                below = lex.has_drug(e.drug.value) and e.drug.confidence < 1 and x._spelling(e.drug.raw, e.drug.value) * 100 < SOUND_SPELLING_MIN
                assert below == ("weak_drug_match" in codes) and (not below or "sound_alike_drug" in codes), (text, codes)
                n["drug"] += 1
                n["sound"] += "sound_alike_drug" in codes
                if below:
                    ok = e.drug.value in gold
                    n["weak"] += 1
                    n["right" if ok else "wrong"] += 1
                    words[name][(e.drug.raw.lower(), e.drug.value, "right" if ok else "wrong: " + (", ".join(sorted(gold)) or "no drug") + " was said",
                                 round(x._spelling(e.drug.raw, e.drug.value) * 100))] += 1
        print(f"| {name} | {n['drug']} | {n['sound']} | **{n['weak']}** | {n['right']} | {n['wrong']} |")
    for name, c in words.items():
        print(f"\n{name}:\n\n| Heard | Recorded (proposed) | Spelling | The drug is | Times |\n|---|---|---|---|---|")
        for (h, d, ok, s), k in sorted(c.items(), key=lambda t: (t[0][2] == "right", t[0])):
            print(f"| {h} | {d} | {s}% | {ok} | {k} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
