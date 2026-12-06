"""Round 19, part B: what do procedure words in the recogniser's prompt do to drug recall?

    python -m eval.r19_prompt B3-prompt-off B3-prompt-fit B3-prompt-all     # results/r19/prompt.md

Reads the saved views of eval.r19 steps run with a fresh recogniser cache per prompt, and the metrics of the Piper dev audio
run of the same prompt. "Drug heard": for a gold medication, the drug's name or an alias is in the transcript of a segment
that overlaps one of its utterances (before any matching by sound). "Drug found": the scorer matched an entry to it."""
from __future__ import annotations

import json
import re
import sys

from eval import blind_scenes as bs
from eval import r19
from eval import scenes as es
from jatayu import config
from jatayu.lexicon import Lexicon


def drugs(s: str, pairs: list, lex: Lexicon) -> dict:
    n = heard = found = 0
    for scene, view in pairs:
        scene = json.loads(json.dumps(scene))
        if s == "blind":
            r = bs.score_scene(scene, view)
            for tr, d in zip(scene["truth"], r["details"]):
                if tr["kind"] == "drug":
                    n, found = n + 1, found + (d["result"] == "found")
                    heard += _in(tr["name"], " ".join(x["transcript"] or "" for x in view["segments"]), lex)
            continue
        hit, _ = es.match(scene, es.predictions(view))
        for g in scene["gold"]:
            if g["kind"] != "medication":
                continue
            spans = [(u["start_s"], u["end_s"]) for u in scene["utterances"] if u["gold"] == g["id"]]
            text = " ".join(x["transcript"] or "" for x in view["segments"]
                            if any(x["start_sample"] / es.RATE < b and x["end_sample"] / es.RATE > a for a, b in spans))
            n, found, heard = n + 1, found + (g["id"] in hit), heard + _in(g["name"], text, lex)
    return {"n": n, "heard": heard, "found": found}


def _in(name: str, text: str, lex: Lexicon) -> bool:
    name = lex.lookup_drug(name) or name
    terms = [name, *(lex.drug(name).aliases if lex.has_drug(name) else [])]
    return any(re.search(rf"\b{re.escape(t.lower())}\b", text.lower()) for t in terms)


def main(names: list[str]) -> int:
    lex = Lexicon.load()
    L = ["| Prompt | Set | Procedures found | Drug heard (name in the transcript) | Drug found (entry matched) | Silent dangerous errors | Flagged per 10 | False entries |",
         "|---|---|---|---|---|---|---|---|"]
    for name in names:
        m = json.loads((r19.OUT / name / "metrics.json").read_text())["sets"]
        for i, (s, pairs) in enumerate(r19.load_views(name).items()):
            d, x = drugs(s, pairs, lex), m[s]
            sd = x["silent_dangerous"]
            L.append(f"| {name if i == 0 else ''} | {r19.NAMES[s]} | {x['procedures']['found']} / {x['procedures']['gold']} | {d['heard']} / {d['n']} | "
                     f"{d['found']} / {d['n']} | {sd['silent_dangerous_errors']} | {sd['flagged_entries_per_10']} | {x['false_entries']} |")
    L += ["", "Piper dev (single sentences, fresh recogniser output for each prompt):", "", "| Prompt | Drug-term recall | WER | Entity F1 |", "|---|---|---|---|"]
    for name in names:
        m = json.loads((config.ROOT / "results" / f"r19-{name}-piper-dev" / "metrics.json").read_text())
        a = _find(m, "drug_term_recall")
        L.append(f"| {name} | {a['drug_term_recall']} (n={a['drug_term_recall_den']}) | {a.get('wer_normalised', a.get('wer'))} | {_find(m, 'entity')['entity']['micro']['f1']} |")
    (r19.OUT / "prompt.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


def _find(o, key: str):
    if isinstance(o, dict):
        if key in o:
            return o
        for v in o.values():
            if (r := _find(v, key)) is not None:
                return r
    return None


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
