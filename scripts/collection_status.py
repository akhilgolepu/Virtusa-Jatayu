"""python -m scripts.collection_status [--root data]

Remote collection status — COUNTS ONLY (evaluator round 14): per speaker (invite state, clips received of assigned)
and per prompt (clips received, and how many prompts are still below 2 speakers). It never prints a sentence, a
transcript or anything about a clip's content; the test clips are sealed."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from jatayu import config
from scripts import remote_invites as ri


def status(root: Path) -> dict:
    root = Path(root)
    f = root / "real" / "test" / "manifest.jsonl"
    rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []
    remote = [r for r in rows if r.get("source") == "remote" or r.get("prompt_id")]
    invites = ri.load(root)
    now = ri.now()
    from datetime import datetime

    speakers = []
    for i in invites:
        state = ("revoked" if i["revoked"] else "expired" if datetime.fromisoformat(i["expires"]) <= now
                 else "closed" if ri.is_closed(root) else "active")
        got = sum(1 for r in remote if r["speaker"] == i["speaker"])
        speakers.append({"speaker": i["speaker"], "state": state, "clips": got, "assigned": len(i["prompt_ids"]),
                         "consented": bool(i.get("consented_at"))})
    per_prompt = Counter(r["prompt_id"] for r in remote if r.get("prompt_id"))
    assigned = sorted({pid for i in invites for pid in i["prompt_ids"]})
    return {"closed": ri.is_closed(root), "clips": len(remote), "speakers": speakers,
            "per_prompt": {pid: per_prompt.get(pid, 0) for pid in assigned},
            "prompts_below_2": sum(1 for pid in assigned if per_prompt.get(pid, 0) < 2)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=config.DATA_DIR)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    s = status(args.root)
    if args.json:
        print(json.dumps(s, indent=1))
        return 0
    print(f"collection {'CLOSED' if s['closed'] else 'open'} · {s['clips']} clip(s) received")
    print("speaker  state    clips/assigned  consented")
    for p in s["speakers"]:
        print(f"{p['speaker']:<8} {p['state']:<8} {p['clips']:>5}/{p['assigned']:<9} {'yes' if p['consented'] else 'no'}")
    hist = Counter(s["per_prompt"].values())
    print(f"per prompt ({len(s['per_prompt'])} assigned): " + ", ".join(f"{k} clip(s): {v}" for k, v in sorted(hist.items()))
          + f" · below 2 speakers: {s['prompts_below_2']}")
    for pid, n in s["per_prompt"].items():
        print(f"  {pid}  {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
