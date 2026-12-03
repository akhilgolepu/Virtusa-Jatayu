"""python -m scripts.make_invites --n 12 [--per-speaker 30] [--hours 72] [--base-url https://xyz.trycloudflare.com]
python -m scripts.make_invites --revoke S05            (or --revoke <token>)
python -m scripts.make_invites --delete S05            (a deletion request: revoke, then remove that speaker's clips)
python -m scripts.make_invites --sheet S05             (fallback: that speaker's numbered sentences for a phone recorder)
python -m scripts.make_invites --discard S04:63         (a wrong take submitted by mistake: set aside that speaker's 63rd clip,
                                                        so the page asks for that sentence again)
[--root data]

Creates invites for remote recording of the sealed TEST prompts (evaluator round 14). Each invite is an unguessable token
(192 random bits) for one anonymous speaker id (S04 onward, never a dev speaker), with about 30 prompts (about 10
minutes) balanced across prompt types, so every test prompt is covered by at least 2 speakers. Tokens expire after
--hours (72 by default) and can be revoked.

Stored (<root>/remote/invites.json, git-ignored): only the token's SHA-256, the speaker id and the assignment.
The tokens are written once to <root>/remote/invite_links.txt for you to send; delete that file once sent.
Printed: speaker ids and counts only — never a prompt."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jatayu import config
from scripts import remote_invites as ri


def delete_speaker(root: Path, speaker: str) -> int:
    """A deletion request: revoke the speaker's invite and remove their test clips and manifest rows (before the
    collection is closed; afterwards the manifest is frozen and the evaluator must be told)."""
    from scripts.import_real import _locked, _rows, test_is_closed

    if test_is_closed(root):
        raise PermissionError("the collection is closed and its manifest frozen: tell the evaluator before deleting")
    ri.revoke(root, speaker)
    base = root / "real" / "test"
    with _locked(base):
        rows = _rows(base / "manifest.jsonl")
        mine = [r for r in rows if r["speaker"] == speaker]
        for r in mine:
            (base / r["path"]).unlink(missing_ok=True)
        keep = [r for r in rows if r["speaker"] != speaker]
        if (base / "manifest.jsonl").exists():
            (base / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in keep), encoding="utf-8")
            (base / "manifest.sha256").write_text("".join(f"{r['sha256']}  {r['path']}\n" for r in keep), encoding="utf-8")
        d = base / speaker
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    return len(mine)


def discard_clip(root: Path, speaker: str, n: int) -> str:
    """A wrong take submitted by mistake: set aside the speaker's n-th submitted clip (1-based, in submit order, which is
    the page's sentence number) so the page asks for that sentence again. The audio is moved, not deleted, to
    <root>/remote/discarded/ (git-ignored) and logged in discarded.jsonl without its text; it is never played or read.
    Refused once the collection is closed. Returns the prompt id that is open again."""
    from datetime import datetime

    from scripts.import_real import _locked, _rows, test_is_closed

    if test_is_closed(root):
        raise PermissionError("the collection is closed and its manifest frozen: tell the evaluator instead")
    inv = next((i for i in ri.load(root) if i["speaker"] == speaker), None)
    if inv is None:
        raise ValueError(f"no invite for {speaker}")
    base = root / "real" / inv["split"]
    with _locked(base):
        rows = _rows(base / "manifest.jsonl")
        mine = [r for r in rows if r["speaker"] == speaker]
        if not 1 <= n <= len(mine):
            raise ValueError(f"{speaker} has {len(mine)} clip(s); there is no clip {n}")
        row = mine[n - 1]
        out = ri.remote_dir(root) / "discarded"
        out.mkdir(parents=True, exist_ok=True)
        (base / row["path"]).replace(out / f"{speaker}_{row['sha256'][:8]}.wav")
        keep = [r for r in rows if r is not row]
        (base / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in keep), encoding="utf-8")
        (base / "manifest.sha256").write_text("".join(f"{r['sha256']}  {r['path']}\n" for r in keep), encoding="utf-8")
        with open(out / "discarded.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"speaker": speaker, "split": inv["split"], "n": n, "prompt_id": row.get("prompt_id"),
                                 "sha256": row["sha256"], "at": datetime.now().astimezone().isoformat()}) + "\n")
    return row.get("prompt_id")


def write_sheet(root: Path, speaker: str) -> Path:
    """The phone-recorder fallback: the speaker's sentences numbered 01..NN, and a refs.tsv to fill with file paths.
    Written to <root>/remote/ (git-ignored), never printed."""
    from jatayu.corpus import CorpusStore

    inv = next((i for i in ri.load(root) if i["speaker"] == speaker), None)
    if inv is None:
        raise ValueError(f"no invite for {speaker}")
    prompts = CorpusStore(root / "recordings").prompts()
    d = ri.remote_dir(root)
    sheet = d / f"sheet_{speaker}.txt"
    lines = [f"Scribe108 recording sheet ({speaker}, {len(inv['prompt_ids'])} sentences). Your link shows these one at "
             "a time. Only if the link does not work: record each sentence as its own file, named 01, 02, ... (m4a or "
             "mp3 from the phone's voice recorder), and share the folder. Do not forward this list.", ""]
    lines += [f"{k:02d}. {prompts[pid]['text']}" for k, pid in enumerate(inv["prompt_ids"], 1)]
    sheet.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (d / f"refs_{speaker}.tsv").write_text("".join(f"<folder>/{k:02d}.m4a\t{pid}\n"
                                                    for k, pid in enumerate(inv["prompt_ids"], 1)), encoding="utf-8")
    return sheet


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, help="number of new invites (speakers)")
    ap.add_argument("--split", choices=["test", "dev"], default="test", help="test: S04 onward; dev: S01-S03")
    ap.add_argument("--min-coverage", type=int, default=2,
                    help="speakers per prompt at least (evaluator target 2; 1 only when that is a stated choice)")
    ap.add_argument("--per-speaker", type=int, default=30)
    ap.add_argument("--hours", type=float, default=72)
    ap.add_argument("--seed", type=int, default=14)
    ap.add_argument("--base-url", default="", help="the tunnel URL, to write full links (it changes per tunnel run)")
    ap.add_argument("--revoke")
    ap.add_argument("--delete")
    ap.add_argument("--sheet")
    ap.add_argument("--discard", metavar="SPEAKER:N", help="set aside that speaker's N-th submitted clip")
    ap.add_argument("--root", type=Path, default=config.DATA_DIR)
    args = ap.parse_args(argv)
    if args.revoke:
        print(f"revoked {ri.revoke(args.root, args.revoke)} invite(s)")
        return 0
    if args.discard:
        speaker, _, n = args.discard.partition(":")
        pid = discard_clip(args.root, speaker, int(n))
        print(f"{speaker}: clip {n} set aside (prompt {pid}); reload the page and that sentence comes back")
        return 0
    if args.sheet:
        print(f"written (secret, do not commit): {write_sheet(args.root, args.sheet)} and refs_{args.sheet}.tsv")
        return 0
    if args.delete:
        print(f"{args.delete}: invite revoked, {delete_speaker(args.root, args.delete)} clip(s) deleted")
        return 0
    if not args.n:
        ap.error("--n is required to create invites")
    from jatayu.corpus import CorpusStore

    prompts = list(CorpusStore(args.root / "recordings").prompts().values())
    made = ri.create(args.root, prompts, args.n, args.per_speaker, args.hours, args.seed, args.split,
                     args.min_coverage)
    links = ri.remote_dir(args.root) / "invite_links.txt"
    base = args.base_url.rstrip("/")
    with open(links, "a", encoding="utf-8") as fh:
        for token, inv in made:
            fh.write(f"{inv['speaker']}\t{base}/r/{token}\texpires {inv['expires']}\n")
    tests = {p["prompt_id"] for p in prompts if p.get("split") == args.split}
    cover = {pid: 0 for pid in tests}
    for i in ri.load(args.root):
        if not i["revoked"] and i["split"] == args.split:
            for pid in i["prompt_ids"]:
                cover[pid] = cover.get(pid, 0) + 1
    print(f"created {len(made)} invite(s): {', '.join(inv['speaker'] for _, inv in made)}; "
          f"{len(made[0][1]['prompt_ids'])} prompts each; expire in {args.hours:g} h")
    print(f"{args.split} prompts covered: min {min(cover.values())} / max {max(cover.values())} speakers per prompt "
          f"({len(tests)} prompts)")
    print(f"links (secret; delete after sending): {links}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
