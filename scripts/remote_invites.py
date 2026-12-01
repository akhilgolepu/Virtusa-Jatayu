"""Shared logic for remote voice collection (evaluator round 14): invites, their prompt assignment, expiry, revocation
and closing. Used by make_invites.py, remote_record_server.py, collection_status.py and close_collection.py.

Everything lives under <root>/remote/ (data/remote/ for the real collection: git-ignored):
  invites.json      one record per invite: SHA-256 of the token (never the token), anonymous speaker id (S04 onward),
                    split "test", assigned prompt ids, created / expires, revoked, consent time and coarse metadata
                    (device phone|laptop, noise quiet|noisy, self-declared accent label). No names, emails or IPs.
  invite_links.txt  the tokens themselves, written once for the person sending the invites (delete after sending)
  CLOSED            written by close_collection.py: no new clip is accepted after it
Clips themselves go through scripts/import_real.add_clip into <root>/real/test/ (the existing manifest)."""
from __future__ import annotations

import fcntl
import hashlib
import json
import random
import re
import secrets
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

TOKEN_BYTES = 24  # 192 bits of randomness (>= 128 required)
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{32,64}$")
RESERVED_DEV_SPEAKERS = ("S01", "S02", "S03")  # the in-person dev speakers: never a test speaker
FIRST_REMOTE = 4
DEVICES = ("phone", "laptop")
NOISE = ("quiet", "noisy")
ACCENTS = ("Indian English", "British English", "American English", "Australian or NZ English", "African English",
           "Other")


def remote_dir(root: Path) -> Path:
    return Path(root) / "remote"


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@contextmanager
def _locked(root: Path):
    d = remote_dir(root)
    d.mkdir(parents=True, exist_ok=True)
    with open(d / ".invites.lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def load(root: Path) -> list[dict]:
    f = remote_dir(root) / "invites.json"
    return json.loads(f.read_text())["invites"] if f.exists() else []


def _save(root: Path, invites: list[dict]) -> None:
    f = remote_dir(root) / "invites.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({"version": 1, "invites": invites}, indent=1))
    tmp.replace(f)


def update(root: Path, fn) -> list[dict]:
    """Read-modify-write invites.json under a lock; fn(invites) changes them in place."""
    with _locked(root):
        invites = load(root)
        fn(invites)
        _save(root, invites)
        return invites


def is_closed(root: Path) -> bool:
    return (remote_dir(root) / "CLOSED").exists()


def now() -> datetime:
    return datetime.now().astimezone()


def find(root: Path, token: str, at: datetime | None = None) -> dict | None:
    """The live invite for this token, or None (unknown, malformed, revoked, expired, or the collection closed)."""
    if not TOKEN_RE.match(token or "") or is_closed(root):
        return None
    h = token_hash(token)
    inv = next((i for i in load(root) if secrets.compare_digest(i["token_sha256"], h)), None)
    if inv is None or inv["revoked"] or datetime.fromisoformat(inv["expires"]) <= (at or now()):
        return None
    return inv


# ---- assignment --------------------------------------------------------------------------------------------------
def _spread(prompts: list[dict], seed: int) -> list[dict]:
    """Interleave prompt types (language x condition) evenly, so any contiguous block of the order is balanced."""
    rng = random.Random(seed)
    groups: dict[tuple, list[dict]] = {}
    for p in sorted(prompts, key=lambda p: p["prompt_id"]):
        groups.setdefault((p.get("lang", ""), p.get("condition_hint", "")), []).append(p)
    keyed = []
    for g, members in sorted(groups.items()):
        rng.shuffle(members)
        n = len(members)
        offset = rng.random() / n
        keyed += [((i + 0.5) / n + offset, g, p["prompt_id"], p) for i, p in enumerate(members)]
    return [k[-1] for k in sorted(keyed, key=lambda k: k[:3])]


def assign(prompts: list[dict], n_speakers: int, per_speaker: int = 30, seed: int = 14,
           min_coverage: int = 2) -> list[list[str]]:
    """n_speakers lists of prompt ids: contiguous blocks of a balanced cyclic order, so every prompt is covered by at
    least min_coverage speakers (needs n_speakers * per_speaker >= min_coverage * len(prompts)) and no speaker gets a
    prompt twice. The evaluator's target is 2; 1 is allowed only when asked for explicitly (--min-coverage 1)."""
    if not prompts:
        raise ValueError("no prompts to assign")
    if min_coverage < 1:
        raise ValueError("min_coverage must be at least 1")
    m = min(per_speaker, len(prompts))
    if n_speakers * m < min_coverage * len(prompts):
        need = -(-min_coverage * len(prompts) // m)
        times = "twice" if min_coverage == 2 else f"{min_coverage} time(s)"
        raise ValueError(f"{n_speakers} speakers x {m} prompts cannot cover {len(prompts)} prompts {times}: "
                         f"use at least {need} speakers (or more prompts each)")
    order = _spread(prompts, seed)
    L = len(order)
    return [[order[(s * m + k) % L]["prompt_id"] for k in range(m)] for s in range(n_speakers)]


def used_speakers(root: Path) -> set[str]:
    out = set(RESERVED_DEV_SPEAKERS) | {i["speaker"] for i in load(root)}
    for split in ("dev", "test"):
        f = Path(root) / "real" / split / "manifest.jsonl"
        if f.exists():
            out |= {json.loads(l)["speaker"] for l in f.read_text().splitlines() if l.strip()}
    return out


def dev_speakers(root: Path) -> set[str]:
    f = Path(root) / "real" / "dev" / "manifest.jsonl"
    on_disk = {json.loads(l)["speaker"] for l in f.read_text().splitlines() if l.strip()} if f.exists() else set()
    return set(RESERVED_DEV_SPEAKERS) | on_disk


def create(root: Path, prompts: list[dict], n: int, per_speaker: int = 30, hours: float = 72, seed: int = 14,
           split: str = "test", min_coverage: int = 2) -> list[tuple[str, dict]]:
    """n new invites for one split. Returns [(token, invite)]; the tokens are not stored, only their hashes.
    Test invites get S04 onward (never a dev speaker); dev invites get the reserved dev ids S01-S03 not yet used.
    A speaker never gets both splits."""
    if split not in ("test", "dev"):
        raise ValueError("split must be test or dev")
    if split == "test" and is_closed(root):
        raise PermissionError("the collection is closed")
    chosen = [p for p in prompts if p.get("split") == split]
    blocks = assign(chosen, n, per_speaker, seed, min_coverage)
    made: list[tuple[str, dict]] = []

    def add(invites: list[dict]) -> None:
        if split == "test":
            taken = used_speakers(root) | {i["speaker"] for i in invites}
            free = (f"S{k:02d}" for k in range(FIRST_REMOTE, 1000) if f"S{k:02d}" not in taken)
        else:  # dev: the reserved in-person/dev ids, unless already used by a dev invite or any clip
            used = {i["speaker"] for i in invites} | {s for s in used_speakers(root) if s not in RESERVED_DEV_SPEAKERS}
            used |= _speakers_with_clips(root)
            pool = [s for s in RESERVED_DEV_SPEAKERS if s not in used]
            if len(pool) < len(blocks):
                raise ValueError(f"only {len(pool)} dev speaker id(s) left of {RESERVED_DEV_SPEAKERS}")
            free = iter(pool)
        for block in blocks:
            speaker = next(free)
            token = secrets.token_urlsafe(TOKEN_BYTES)
            created = now()
            inv = {"token_sha256": token_hash(token), "speaker": speaker, "split": split, "prompt_ids": block,
                   "created": created.isoformat(), "expires": (created + timedelta(hours=hours)).isoformat(),
                   "revoked": False, "consented_at": None, "meta": {}}
            invites.append(inv)
            made.append((token, inv))

    update(root, add)
    if split == "test":
        assert not ({inv["speaker"] for _, inv in made} & dev_speakers(root)), "a test speaker is also a dev speaker"
    return made


def _speakers_with_clips(root: Path) -> set[str]:
    out = set()
    for s in ("dev", "test"):
        f = Path(root) / "real" / s / "manifest.jsonl"
        if f.exists():
            out |= {json.loads(l)["speaker"] for l in f.read_text().splitlines() if l.strip()}
    return out


def revoke(root: Path, who: str) -> int:
    """Revoke by speaker id or by token. Returns how many invites changed."""
    h = token_hash(who)
    changed = 0

    def go(invites: list[dict]) -> None:
        nonlocal changed
        for i in invites:
            if (i["speaker"] == who or i["token_sha256"] == h) and not i["revoked"]:
                i["revoked"] = True
                i["revoked_at"] = now().isoformat()
                changed += 1

    update(root, go)
    return changed
