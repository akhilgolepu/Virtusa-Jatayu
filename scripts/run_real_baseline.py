"""One command for the real-speech baseline (round 15, part A, items 2 and 3) on the dev recordings of S01 to S03.

    python -m scripts.run_real_baseline                                   # takes from the /record page, then the baseline
    python -m scripts.run_real_baseline --refs S02=/path/refs.tsv         # phone files: "<audio file><TAB><prompt id>" per line
    python -m scripts.run_real_baseline --accent S01=in --accent S02=in   # the accent is not recorded anywhere: say it here, or it is "not stated"

Import: S01 is part 1 of the prompts, S02 part 2, S03 part 3 (docs/recording_guide.md). Only DEV prompts are imported, through the one write
path of scripts.import_real (16 kHz mono WAV, SHA-256 manifest, data/real/dev). Test takes are never touched. Running it again imports nothing twice.

Baseline: real dev clips against the Piper dev clips of the SAME prompts, same recogniser, same rules, same scorers (eval.real_wer, eval.metrics).
It writes results/<tag>/report.md, metrics.json and transcripts.jsonl, and logs the run. Nothing is tuned and nothing is fixed here.
With no dev recordings it says so and writes nothing."""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from jatayu import config

SPEAKERS = {"S01": 1, "S02": 2, "S03": 3}
FIXES = {  # candidate fixes, to be read and not applied
    ("recogniser", "drug"): "add the misheard names to the recogniser's drug prompt, or a larger model",
    ("recogniser", "dose_value"): "ask the speaker to repeat the dose, or a larger model",
    ("recogniser", "dose_unit"): "add the misheard unit words to the normaliser",
    ("recogniser", "route"): "add the misheard route words to the normaliser",
    ("recogniser", "time"): "nothing: the device clock is used and shown",
    ("recogniser", "procedure"): "add the misheard terms to the recogniser's prompt",
    ("rules", "drug"): "a lexicon alias", ("rules", "dose_value"): "a rule for this wording", ("rules", "dose_unit"): "a unit word in the lexicon",
    ("rules", "route"): "a route word in the lexicon", ("rules", "time"): "a rule for this time wording", ("rules", "procedure"): "a procedure synonym"}


def import_dev(root: Path, refs: dict[str, Path]) -> dict[str, dict]:
    """speaker -> {"added", "rejected"}; dev prompts only."""
    from jatayu.corpus import CorpusStore, assign_parts
    from scripts import import_real as ir

    store = CorpusStore(root / "recordings")
    prompts = store.prompts()
    part = assign_parts(prompts, len(SPEAKERS))
    out = {}
    for speaker, n in SPEAKERS.items():
        added, rejected = 0, []
        for take in store.rows():
            p = prompts.get(take["prompt_id"], {})
            if p.get("split") != "dev" or part[take["prompt_id"]] != n or take.get("status") == "rerecord":
                continue
            row = ir.add_clip("dev", speaker, (store.root / take["path"]).read_bytes(), reference=take["gold_text"], root=root, source=take["path"],
                              extra={"prompt_id": take["prompt_id"], "condition": take["condition"], "entries": take["entries"], "device": "laptop (/record page)",
                                     "annotated": take.get("status") != "needs_annotation"})
            added += row is not None
        if speaker in refs:
            for line in refs[speaker].read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                src, pid = line.split("\t")
                p = prompts.get(pid.strip())
                try:
                    if p is None or p.get("split") != "dev":
                        raise ir.ClipRejected("not a dev prompt")
                    wav, info = ir.convert(Path(src).read_bytes())
                except (ir.ClipRejected, OSError) as exc:
                    rejected.append(f"{Path(src).name} ({pid.strip()}): {exc}")
                    continue
                row = ir.add_clip("dev", speaker, wav, reference=p["text"], root=root, source=Path(src).name,
                                  extra={"prompt_id": p["prompt_id"], "condition": p.get("condition_hint", "unspecified"), "entries": p["entries"],
                                         "device": "phone", "codec": info["codec"], "annotated": True})
                added += row is not None
        out[speaker] = {"added": added, "rejected": rejected}
    return out


def run_clips(clips: list[dict], asr, lex, x, gold: dict) -> list[dict]:
    """Each clip: transcript, entries, seconds. `gold` is the dev utterance of the prompt."""
    from eval.asr_text import asr_norm, word_errors
    from eval.run import _extract
    from jatayu.asr_confidence import flag_low_confidence
    from jatayu.audio import decode_to_16k

    out = []
    for c in clips:
        u = gold[c["prompt_id"]]
        t0 = time.perf_counter()
        res = asr.transcribe(decode_to_16k(Path(c["file"]).read_bytes())[0])
        when = datetime.fromisoformat(u.capture_time)
        preds = flag_low_confidence(_extract(x, lex, res.text, when), res.words, config.ASR_WORD_PROB_THRESHOLD)
        seconds = time.perf_counter() - t0
        err, n = word_errors(asr_norm(c["reference"], lex), asr_norm(res.text, lex))
        out.append({**c, "transcript": res.text, "seconds": seconds, "err": err, "words": n, "preds": preds,
                    "utt": u.model_copy(update={"text": c["reference"], **({"entries": c["entries"]} if "entries" in c else {})})})
    return out


def summary(rows: list[dict], lex) -> dict:
    from eval.metrics import Scorer
    from eval.real_wer import score
    from eval.run import _lat

    s, scored = Scorer(), [r for r in rows if r.get("annotated", True)]
    for r in scored:
        s.add(r["utt"], r["preds"], {"clip": r["id"], "asr_text": r["transcript"]})
    m = s.metrics()
    w = score([{"speaker": "", **r} for r in rows], lex)["all"]
    instead = [e for e in s.errors() if e.get("recorded_instead_of_gold")]
    sound = [e for e in instead if "sound_alike_drug" in e["high_flags"]]
    return {"clips": len(rows), "clips_scored_for_entries": len(scored), "wer": w["wer"], "wer_raw": w["wer_raw"],
            "words": sum(r["words"] for r in rows), "drug_recall": [round(w["drug_term_recall"] * w["drug_den"]), w["drug_den"]], "entity": m["entity"],
            "dangerous_r10": m["dangerous_error_r10"], "not_stated": m["not_stated"], "latency_s": _lat([r["seconds"] for r in rows]),
            "wrong_drug": {"all": len(instead), "sound_matched_needs_a_tick": len(sound), "other_flag_to_tick": sum(bool(e["high_flags"]) for e in instead if e not in sound),
                           "no_flag_to_tick": sum(not e["high_flags"] for e in instead)}}


def losses(rows: list[dict], lex, x) -> tuple[list[dict], Counter]:
    """Per clip the gold fields that were not read, and why: read from the words as written but not from the transcript = the recogniser; not
    even from the words as written = the rules."""
    from eval.metrics import FIELDS, Scorer
    from eval.run import _extract

    def missed(u, preds) -> Counter:
        s = Scorer()
        s.add(u, preds)
        return Counter({f: s.counts[f]["gold"] - s.counts[f]["tp"] for f in FIELDS if s.counts[f]["gold"] > s.counts[f]["tp"]})

    worst, causes = [], Counter()
    for r in rows:
        if not r.get("annotated", True):
            continue
        lost = missed(r["utt"], r["preds"])
        ideal = missed(r["utt"], _extract(x, lex, r["reference"], datetime.fromisoformat(r["utt"].capture_time)))
        for f, n in lost.items():
            rules = min(n, ideal[f])
            causes[("rules", f)] += rules
            causes[("recogniser", f)] += n - rules
        worst.append({"clip": r["id"], "prompt": r["prompt_id"], "fields_lost": dict(lost), "wer": round(r["err"] / max(1, r["words"]), 3), "said": r["reference"], "heard": r["transcript"]})
    worst.sort(key=lambda w: (-sum(w["fields_lost"].values()), -w["wer"]))
    return worst, +causes


def report(tag: str, o: dict, label: str) -> str:
    real, piper = o["real"], o["piper"]
    who = "real" if label.startswith("DEV (real)") else "synthetic stand-in"  # a test of this runner never prints the word "real" beside a number
    def line(name, s):
        h, d = s["drug_recall"]
        return f"| {name} | {s['clips']} | {s['wer']:.3f} / {s['wer_raw']:.3f} ({s['words']} words) | {h} of {d} | {s['entity']['micro']['f1']:.3f} | {s['dangerous_r10']['count']} of {s['dangerous_r10']['denominator']} |"
    L = [f"# Real-speech baseline{'' if who == 'real' else ', test of the runner'} (`{tag}`, commit `{o['commit']}`)", "", f"**{label}** Same prompts, same recogniser, same rules for both. Nothing was tuned. Not a headline number.", "",
         "Import: " + "; ".join(f"{s}: {v['added']} new clips" + (f", rejected: {', '.join(v['rejected'])}" if v["rejected"] else "") for s, v in o["import"].items()) + ".", "",
         "| | Clips | WER normalised / raw | Drug names heard | Entity F1 | Dangerous errors (wrong drug included) |", "|---|---|---|---|---|---|",
         line("Piper dev, same prompts", piper["all"]), line(f"**{who.capitalize()}, all**", real["all"])]
    L += [line(f"{who}, {k}", v) for k, v in sorted(real.items()) if k != "all"]
    L += ["", f"| Field | {who.capitalize()} P / R / F1 (gold) | Piper P / R / F1 (gold) |", "|---|---|---|"]
    cell = lambda v: f"{v['precision']:.3f} / {v['recall']:.3f} / {v['f1']:.3f} ({v['gold']})"  # noqa: E731
    L += [f"| {f} | {cell(real['all']['entity']['per_field'][f])} | {cell(piper['all']['entity']['per_field'][f])} |" for f in real["all"]["entity"]["per_field"]]
    w = real["all"]["wrong_drug"]
    n = real["all"]["not_stated"]
    L += ["", f"Entries with a wrong drug ({who}): {w['all']}. Matched by sound and needing a tick: {w['sound_matched_needs_a_tick']}; another check to tick: {w['other_flag_to_tick']}; "
          f"**nothing to tick: {w['no_flag_to_tick']}**.", "", f"Not stated ({who}): " + ", ".join(f"{f} {v['count']} of {v['denominator']}" for f, v in n.items()) + ".", "",
          f"Latency, {who} clips, decode to checked entries: median {real['all']['latency_s']['p50']} s, p95 {real['all']['latency_s']['p95']} s (n = {real['all']['latency_s']['n']}, {o['asr_device']}).", "",
          f"Piper dev entity F1 on all {o['piper_dev_check']['clips']} saved transcripts: {o['piper_dev_check']['f1']} (0.6462 at freeze-r22, 0.6404 since the comma fix of round 23).", "", "## The 15 worst prompts", "",
          "| Clip | Fields lost | WER | Said | Heard |", "|---|---|---|---|---|"]
    L += [f"| {x['clip']} | {', '.join(f'{k} {v}' for k, v in x['fields_lost'].items()) or 'none'} | {x['wer']} | {x['said']} | {x['heard'].strip()} |" for x in o["worst"][:15]]
    L += ["", "## The 5 largest causes", "", "Counted by the runner: a field that is read from the sentence as written but not from the transcript is put on the recogniser. The fix is a candidate and is not applied.", "",
          "| Cause | Fields lost | Candidate fix |", "|---|---|---|"]
    L += [f"| {a}: {f} | {k} | {FIXES[(a, f)]} |" for (a, f), k in o["causes"][:5]]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", default="real-dev-baseline")
    ap.add_argument("--refs", action="append", default=[], metavar="S0N=refs.tsv")
    ap.add_argument("--accent", action="append", default=[], metavar="S0N=accent")
    ap.add_argument("--root", type=Path, default=config.DATA_DIR, help="the data folder with recordings/ and real/ (another one for a test of this runner)")
    ap.add_argument("--out", type=Path, default=config.ROOT / "results")
    ap.add_argument("--label", default="DEV (real).", help="what the recordings are; a test of this runner must say that they are synthetic")
    a = ap.parse_args(argv)
    refs = {k: Path(v) for k, v in (r.split("=", 1) for r in a.refs)}
    accents = dict(r.split("=", 1) for r in a.accent)
    if unknown := (set(refs) | set(accents)) - set(SPEAKERS):
        ap.error(f"dev speakers are {', '.join(SPEAKERS)}, not {', '.join(sorted(unknown))}")
    from scripts.import_real import load_real

    imported = import_dev(a.root, refs)
    clips = [c for c in load_real("dev", a.root) if c["speaker"] in SPEAKERS and c.get("prompt_id")]
    if not clips:
        for s, v in imported.items():
            for r in v["rejected"]:
                print(f"rejected, {s}: {r}")
        print("no dev recordings: nothing from S01, S02 or S03 is in data/recordings or data/real/dev. The baseline was not run.")
        return 0

    from datagen.splits import load_split
    from eval import run as ev
    from eval.runlog import log_run
    from jatayu.asr import Transcriber
    from jatayu.extract.rules import RulesExtractor
    from jatayu.lexicon import Lexicon

    start = log_run(a.out, runner="scripts.run_real_baseline", split="real-dev" if a.root == config.DATA_DIR else "runner test, synthetic", tag=a.tag, n=len(clips))
    lex = Lexicon.load()
    x, asr = RulesExtractor(lex), Transcriber(lexicon=lex)
    gold = {u.id: u for u in load_split("dev")}
    from datagen.schema import GoldEntry

    real = [{**c, "file": a.root / "real" / "dev" / c["path"], "entries": [GoldEntry.model_validate(e) for e in c["entries"]]} for c in clips]
    asked = {c["prompt_id"] for c in clips}
    piper = [{"id": Path(r["path"]).stem, "prompt_id": r["utt_id"], "reference": gold[r["utt_id"]].text, "file": config.DATA_DIR / "audio" / "tts" / r["path"]}
             for r in ev._audio_rows(config.DATA_DIR, "dev", "audio") if r["utt_id"] in asked]
    run_clips(real[:1], asr, lex, x, gold)  # loads the model, so that the times below are warm
    rr, pp = run_clips(real, asr, lex, x, gold), run_clips(piper, asr, lex, x, gold)
    groups = defaultdict(list)
    for r in rr:
        for k in ("all", f"speaker {r['speaker']}", f"device {r.get('device', 'not stated')}", f"noise {r.get('condition', 'not stated')}", f"accent {accents.get(r['speaker'], 'not stated')}"):
            groups[k].append(r)
    worst, causes = losses(rr, lex, x)
    saved = config.ROOT / "results/r4-dev-audio-rules-no-asr-flag/transcripts.jsonl"
    s = ev.Scorer()
    rows = [r for r in map(json.loads, saved.read_text().splitlines()) if r["path"].startswith("tts/")]
    for r in rows:
        s.add(gold[r["utt_id"]], ev._extract(x, lex, r["text"], datetime.fromisoformat(gold[r["utt_id"]].capture_time)))
    o = {"commit": start["commit"], "label": a.label, "import": imported, "asr_device": config.ASR_DEVICE, "real": {k: summary(v, lex) for k, v in groups.items()}, "piper": {"all": summary(pp, lex)},
         "piper_dev_check": {"clips": len(rows), "f1": s.metrics()["entity"]["micro"]["f1"]}, "worst": worst[:15], "causes": causes.most_common()}
    out = a.out / a.tag
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(o, indent=1, default=str) + "\n", encoding="utf-8")
    (out / "transcripts.jsonl").write_text("".join(json.dumps({k: r[k] for k in ("id", "prompt_id", "reference", "transcript")} | {"set": n}) + "\n"
                                                   for n, v in (("real", rr), ("piper", pp)) for r in v), encoding="utf-8")
    (out / "report.md").write_text(report(a.tag, o, a.label), encoding="utf-8")
    print(f"{len(clips)} dev clips from {', '.join(sorted({c['speaker'] for c in clips}))} -> {out / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
