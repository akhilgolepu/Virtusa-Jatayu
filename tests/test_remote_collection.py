"""Round 14: remote voice collection, tested with DUMMY clients and synthetic tone clips in throwaway folders only.
No real clip is read; nothing here touches data/."""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from scripts import remote_invites as ri
from scripts.remote_record_server import Guard, create_remote_app

CONDS = ["quiet", "fan", "street", "siren-playback", "fast", "mumbled"]


# ---- fixtures ----------------------------------------------------------------------------------------------------
def _ffmpeg(out: Path, seconds: float, *codec_args: str) -> Path:
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    f"sine=frequency=440:duration={seconds}:sample_rate=48000", *codec_args, str(out)], check=True)
    return out


@pytest.fixture(scope="module")
def clips(tmp_path_factory):
    d = tmp_path_factory.mktemp("clips")
    return {"webm": _ffmpeg(d / "a.webm", 2, "-c:a", "libopus"),
            "webm2": _ffmpeg(d / "b.webm", 2.5, "-c:a", "libopus"),
            "mp4": _ffmpeg(d / "c.mp4", 2, "-c:a", "aac"),
            "m4a": _ffmpeg(d / "d.m4a", 2, "-c:a", "aac"),
            "mp3": _ffmpeg(d / "e.mp3", 2, "-c:a", "libmp3lame"),
            "wav": _ffmpeg(d / "f.wav", 2, "-c:a", "pcm_s16le"),
            "short": _ffmpeg(d / "g.wav", 0.2, "-c:a", "pcm_s16le"),
            "long": _ffmpeg(d / "h.wav", 31, "-c:a", "pcm_s16le", "-ar", "16000", "-ac", "1")}


def _root(tmp_path, dev_speakers=("S01",)) -> Path:
    root = tmp_path / "data"
    rec = root / "recordings"
    rec.mkdir(parents=True)
    prompts = [{"prompt_id": f"t{i:02d}", "split": "test", "lang": "hinglish" if i % 4 == 0 else "en",
                "condition_hint": CONDS[i % 6], "text": f"synthetic test sentence {i}", "entries": []} for i in range(12)]
    prompts += [{"prompt_id": f"d{i}", "split": "dev", "lang": "en", "condition_hint": "quiet",
                 "text": f"synthetic dev sentence {i}", "entries": []} for i in range(3)]
    (rec / "prompts.jsonl").write_text("".join(json.dumps(p) + "\n" for p in prompts))
    dev = root / "real" / "dev"
    dev.mkdir(parents=True)
    (dev / "manifest.jsonl").write_text("".join(json.dumps({"speaker": s, "sha256": "0" * 64, "path": "x"}) + "\n"
                                                for s in dev_speakers))
    return root


def _prompts(root):
    return [json.loads(l) for l in (root / "recordings" / "prompts.jsonl").read_text().splitlines()]


def _invite(root, n=4, per=6, hours=72):
    return ri.create(root, _prompts(root), n, per, hours)


def _post(c, token, pid, path, ctype, consent="yes", **meta):
    return c.post(f"/r/{token}/upload", data={"prompt_id": pid, "consent": consent, **meta},
                  files={"audio": (path.name if isinstance(path, Path) else "x", path.read_bytes() if isinstance(path, Path) else path, ctype)})


def _rows(root):
    f = root / "real" / "test" / "manifest.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


@pytest.fixture
def env(tmp_path):
    root = _root(tmp_path)
    (token, inv), *_ = _invite(root)
    return root, TestClient(create_remote_app(root, min_interval_s=0)), token, inv


# ---- invites -----------------------------------------------------------------------------------------------------
def test_invites_are_unguessable_anonymous_balanced_and_cover_every_prompt_twice(tmp_path):
    root = _root(tmp_path, dev_speakers=("S01", "S04"))  # S04 is a dev speaker here: it must be skipped
    made = _invite(root, n=4, per=6)
    tokens = [t for t, _ in made]
    assert len(set(tokens)) == 4 and all(len(t) >= 32 for t in tokens)  # 192 random bits each
    speakers = [inv["speaker"] for _, inv in made]
    assert speakers == ["S05", "S06", "S07", "S08"] and not set(speakers) & {"S01", "S02", "S03", "S04"}
    stored = (root / "remote" / "invites.json").read_text()
    assert not any(t in stored for t in tokens) and all(ri.token_hash(t) in stored for t in tokens)
    for key in ("name", "email", "ip"):
        assert f'"{key}' not in stored
    cover = {}
    for _, inv in made:
        assert len(set(inv["prompt_ids"])) == 6 and inv["split"] == "test"
        assert len({p["condition_hint"] for p in _prompts(root) if p["prompt_id"] in inv["prompt_ids"]}) >= 4  # balanced
        for pid in inv["prompt_ids"]:
            cover[pid] = cover.get(pid, 0) + 1
    assert len(cover) == 12 and min(cover.values()) >= 2
    with pytest.raises(ValueError, match="cannot cover"):
        ri.assign([p for p in _prompts(root) if p["split"] == "test"], 3, 6)


def test_make_invites_cli_prints_counts_only(tmp_path, capsys):
    from scripts.make_invites import main
    root = _root(tmp_path)
    assert main(["--n", "4", "--per-speaker", "6", "--root", str(root), "--base-url", "https://x.trycloudflare.com"]) == 0
    out = capsys.readouterr().out
    assert "S04" in out and "min 2" in out and "synthetic" not in out
    links = (root / "remote" / "invite_links.txt").read_text().splitlines()
    assert len(links) == 4 and all("https://x.trycloudflare.com/r/" in l for l in links)


# ---- tokens ------------------------------------------------------------------------------------------------------
def test_a_valid_token_gets_the_consent_page_and_its_prompts(env):
    root, c, token, inv = env
    html = c.get(f"/r/{token}").text
    for needed in ("Cloudflare tunnel", "only to evaluate Scribe108", "stays on our machine", "send us this invite link",
                   'type="checkbox"', "Phone", "Noisy", "Indian English"):
        assert needed in html, needed
    j = c.get(f"/r/{token}/prompts").json()
    assert j["total"] == 6 and j["done"] == 0 and [p["prompt_id"] for p in j["prompts"]] == inv["prompt_ids"]
    assert set(j["prompts"][0]) == {"prompt_id", "text"}  # no gold entries, no split, no speaker id


def test_unknown_expired_and_revoked_tokens_are_refused(tmp_path, clips):
    root = _root(tmp_path)
    (live, inv), (gone, _), *_ = _invite(root)
    (old, old_inv), *_ = ri.create(root, _prompts(root), 4, 6, hours=-1)  # already expired
    ri.revoke(root, gone)
    c = TestClient(create_remote_app(root, min_interval_s=0))
    for token in (old, gone, "x" * 40, "short", "../../etc/passwd"):
        assert c.get(f"/r/{token}").status_code == 404
        assert c.get(f"/r/{token}/prompts").status_code == 404
        assert _post(c, token, old_inv["prompt_ids"][0], clips["webm"], "audio/webm").status_code == 404
    assert c.get(f"/r/{live}").status_code == 200
    assert ri.revoke(root, inv["speaker"]) == 1 and c.get(f"/r/{live}").status_code == 404  # revoke by speaker id


# ---- uploads -----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("kind,ctype,codec", [("webm", "audio/webm;codecs=opus", "opus"), ("mp4", "audio/mp4", "aac"),
                                              ("wav", "audio/wav", "pcm_s16le")])
def test_each_browser_format_is_converted_and_stored_with_codec_and_device(env, clips, kind, ctype, codec):
    root, c, token, inv = env
    r = _post(c, token, inv["prompt_ids"][0], clips[kind], ctype, device="phone", noise="quiet", accent="Indian English")
    assert r.status_code == 200 and r.json() == {"ok": True, "remaining": 5}
    [row] = _rows(root)
    assert (row["speaker"], row["prompt_id"], row["codec"], row["device"], row["source"]) == (
        inv["speaker"], inv["prompt_ids"][0], codec, "phone", "remote")
    import wave
    with wave.open(str(root / "real" / "test" / row["path"])) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
    assert 1.9 < row["duration_s"] < 2.1
    assert ri.load(root)[0]["meta"] == {"device": "phone", "noise": "quiet", "accent": "Indian English"}
    assert c.get(f"/r/{token}/prompts").json()["done"] == 1


def test_consent_metadata_split_and_assignment_are_enforced(env, clips):
    root, c, token, inv = env
    pid = inv["prompt_ids"][0]
    assert _post(c, token, pid, clips["webm"], "audio/webm", consent="").status_code == 403
    assert _post(c, token, pid, clips["webm"], "audio/webm", device="tablet").status_code == 422
    assert _post(c, token, pid, clips["webm"], "audio/webm", accent="My Name").status_code == 422
    assert _post(c, token, "d0", clips["webm"], "audio/webm").status_code == 403  # a dev prompt: wrong split
    other = next(p["prompt_id"] for p in _prompts(root) if p["split"] == "test" and p["prompt_id"] not in inv["prompt_ids"])
    assert _post(c, token, other, clips["webm"], "audio/webm").status_code == 403  # not assigned to this invite
    assert _rows(root) == []


def test_bad_wrong_type_short_long_and_oversize_files_are_rejected(env, clips):
    root, c, token, inv = env
    pid = inv["prompt_ids"][0]
    assert _post(c, token, pid, b"\x1a\x45\xdf\xa3" + b"not audio" * 20, "audio/webm").status_code == 422
    assert _post(c, token, pid, clips["webm"], "image/png").status_code == 415
    assert _post(c, token, pid, clips["mp4"], "audio/webm").status_code == 415  # signature does not match the type
    assert _post(c, token, pid, clips["short"], "audio/wav").status_code == 422
    assert _post(c, token, pid, clips["long"], "audio/wav").status_code == 422
    big = b"\x1a\x45\xdf\xa3" + os.urandom(5 * 1024 * 1024)
    assert _post(c, token, pid, big, "audio/webm").status_code == 413
    assert _post(c, token, pid, big + os.urandom(1024 * 1024), "audio/webm").status_code == 413  # stopped at the door
    assert _rows(root) == []


def test_a_body_without_a_declared_length_is_refused():
    import asyncio
    sent = []

    async def app(scope, receive, send):  # must never be reached
        raise AssertionError("reached the app")

    async def run():
        async def receive():
            return {"type": "http.request", "body": b"x", "more_body": False}

        async def send(msg):
            sent.append(msg)
        await Guard(app)({"type": "http", "method": "POST", "headers": [(b"transfer-encoding", b"chunked")]}, receive, send)
    asyncio.run(run())
    assert sent[0]["status"] == 411


def test_retake_after_submit_and_duplicates_are_refused(env, clips):
    root, c, token, inv = env
    pid = inv["prompt_ids"][0]
    assert _post(c, token, pid, clips["webm"], "audio/webm").status_code == 200
    assert _post(c, token, pid, clips["webm2"], "audio/webm").status_code == 409  # no second take once submitted
    assert len(_rows(root)) == 1


def test_uploads_are_rate_limited_per_token(tmp_path, clips):
    root = _root(tmp_path)
    (a, inv_a), (b, inv_b), *_ = _invite(root)
    c = TestClient(create_remote_app(root, min_interval_s=30))
    assert _post(c, a, inv_a["prompt_ids"][0], clips["webm"], "audio/webm").status_code == 200
    assert _post(c, a, inv_a["prompt_ids"][1], clips["webm2"], "audio/webm").status_code == 429
    assert _post(c, b, inv_b["prompt_ids"][1], clips["webm2"], "audio/webm").status_code == 200  # another token is not slowed


def test_hourly_cap_is_per_token_and_above_a_full_invite(tmp_path, clips):
    import inspect
    assert inspect.signature(create_remote_app).parameters["max_per_hour"].default >= 2 * 90  # a 90-sentence list fits
    root = _root(tmp_path)
    (a, inv_a), (b, inv_b), *_ = _invite(root)
    c = TestClient(create_remote_app(root, min_interval_s=0, max_per_hour=1))
    assert _post(c, a, inv_a["prompt_ids"][0], clips["webm"], "audio/webm").status_code == 200
    assert _post(c, a, inv_a["prompt_ids"][1], clips["webm2"], "audio/webm").status_code == 429
    assert _post(c, b, inv_b["prompt_ids"][0], clips["webm2"], "audio/webm").status_code == 200


def test_concurrent_uploads_never_lose_or_double_a_clip(env, clips):
    root, c, token, inv = env
    results = {}

    def race(jobs):
        results.clear()

        def go(name, pid, path, ctype):
            results[name] = _post(c, token, pid, path, ctype).status_code
        threads = [threading.Thread(target=go, args=job) for job in jobs]
        [t.start() for t in threads]
        [t.join() for t in threads]

    p0, p1, p2 = inv["prompt_ids"][:3]
    race([("a", p0, clips["webm"], "audio/webm"), ("b", p1, clips["webm2"], "audio/webm")])
    assert results == {"a": 200, "b": 200}  # two prompts at once: both stored
    race([("c", p2, clips["mp4"], "audio/mp4"), ("d", p2, clips["wav"], "audio/wav")])
    assert sorted(results.values()) == [200, 409]  # the same prompt twice at once: exactly one stored
    rows = _rows(root)
    assert sorted(r["prompt_id"] for r in rows) == sorted([p0, p1, p2]) and len({r["sha256"] for r in rows}) == 3
    assert len((root / "real" / "test" / "manifest.sha256").read_text().splitlines()) == 3


# ---- isolation and sealing ---------------------------------------------------------------------------------------
def test_no_main_app_route_is_reachable(env):
    root, c, token, inv = env
    inner = create_remote_app(root).app
    assert sorted(r.path for r in inner.routes) == ["/r/{token}", "/r/{token}/prompts", "/r/{token}/upload"]
    for path in ("/", "/api/health", "/api/incidents", "/api/audit", "/api/audit/verify", "/api/utterances",
                 "/api/incidents/x/note.pdf", "/api/incidents/x/bundle", "/api/corpus/prompts", "/record", "/skeleton",
                 "/docs", "/redoc", "/openapi.json", "/assets/", "/r/", f"/r/{token}/../../api/audit", "/readback-test"):
        assert c.get(path).status_code in (404, 405), path
    assert c.post("/api/utterances", data={"text": "x"}).status_code == 404
    r = c.get(f"/r/{token}")
    assert "access-control-allow-origin" not in r.headers and r.headers["referrer-policy"] == "no-referrer"
    assert r.headers["cache-control"] == "no-store" and "microphone=(self)" in r.headers["permissions-policy"]
    assert "access-control-allow-origin" not in c.options(f"/r/{token}/upload", headers={"Origin": "https://evil.example",
                                                         "Access-Control-Request-Method": "POST"}).headers


def test_sealed_uploads_create_no_transcript_and_say_nothing_about_the_clip(env, clips, monkeypatch):
    import jatayu.asr

    def boom(*a, **k):
        raise AssertionError("speech recognition must never run on a test upload")
    monkeypatch.setattr(jatayu.asr.Transcriber, "__init__", boom)
    monkeypatch.setattr(jatayu.asr.Transcriber, "transcribe", boom)
    root, c, token, inv = env
    r = _post(c, token, inv["prompt_ids"][0], clips["webm"], "audio/webm", device="laptop")
    assert r.status_code == 200 and set(r.json()) == {"ok", "remaining"}
    files = sorted(p.relative_to(root / "real" / "test").as_posix() for p in (root / "real" / "test").rglob("*") if p.is_file())
    assert files[-2:] == ["manifest.jsonl", "manifest.sha256"] and all(f.endswith(".wav") for f in files[1:-2])
    [row] = _rows(root)
    assert not {"transcript", "asr_text", "wer", "hypothesis", "words"} & set(row)


def test_status_prints_counts_only(env, clips, capsys):
    from scripts.collection_status import main
    root, c, token, inv = env
    _post(c, token, inv["prompt_ids"][0], clips["webm"], "audio/webm")
    assert main(["--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "1 clip(s) received" in out and inv["speaker"] in out and "synthetic" not in out
    assert "below 2 speakers: 12" in out


def test_closing_revokes_everything_freezes_the_manifest_and_stops_new_clips(env, clips):
    from scripts.close_collection import close
    from scripts.import_real import import_clips
    root, c, token, inv = env
    assert _post(c, token, inv["prompt_ids"][0], clips["webm"], "audio/webm").status_code == 200
    h = close(root)
    assert all(i["revoked"] for i in ri.load(root)) and (root / "remote" / "CLOSED").exists()
    assert f"{h}  real/test/manifest.jsonl" in (root / "frozen.sha256").read_text()
    assert not (Path(__file__).parents[1] / "eval" / "real_test_release.json").exists()  # no release file, ever
    assert c.get(f"/r/{token}").status_code == 404
    assert _post(c, token, inv["prompt_ids"][1], clips["webm2"], "audio/webm").status_code == 404
    refs = root / "refs.tsv"
    refs.write_text(f"{clips['m4a']}\t{inv['prompt_ids'][1]}\n")
    with pytest.raises(PermissionError, match="closed"):
        import_clips("test", "S30", refs, root, prompt_ids=True)
    with pytest.raises(PermissionError):
        ri.create(root, _prompts(root), 4, 6)


def test_a_deletion_request_removes_that_speakers_clips(env, clips):
    from scripts.make_invites import delete_speaker
    root, c, token, inv = env
    _post(c, token, inv["prompt_ids"][0], clips["webm"], "audio/webm")
    assert delete_speaker(root, inv["speaker"]) == 1
    assert _rows(root) == [] and c.get(f"/r/{token}").status_code == 404


def test_a_mistaken_take_can_be_set_aside_and_the_sentence_comes_back(env, clips):
    from scripts.make_invites import discard_clip
    root, c, token, inv = env
    first, second = inv["prompt_ids"][:2]
    assert _post(c, token, first, clips["webm"], "audio/webm").status_code == 200
    assert _post(c, token, second, clips["webm2"], "audio/webm").status_code == 200
    with pytest.raises(ValueError):
        discard_clip(root, inv["speaker"], 3)
    assert discard_clip(root, inv["speaker"], 1) == first  # the first submitted clip, not the latest
    assert [r["prompt_id"] for r in _rows(root)] == [second]
    sha = (root / "real" / "test" / "manifest.sha256").read_text().splitlines()
    assert len(sha) == 1 and _rows(root)[0]["sha256"] in sha[0]
    assert len(list((root / "remote" / "discarded").glob("*.wav"))) == 1  # moved aside, not deleted
    j = c.get(f"/r/{token}/prompts").json()
    assert j["prompts"][0]["prompt_id"] == first and j["done"] == 1  # the page asks for it again
    assert _post(c, token, first, clips["webm"], "audio/webm").status_code == 200


# ---- fallback: phone voice-recorder files ------------------------------------------------------------------------
def test_phone_recorder_files_import_with_the_same_conversion_and_manifest(tmp_path, clips):
    from scripts.import_real import import_clips, main
    from scripts.make_invites import write_sheet
    root = _root(tmp_path)
    _, inv = _invite(root)[0]
    sheet = write_sheet(root, inv["speaker"]).read_text().splitlines()
    assert sheet[2].startswith("01. synthetic test sentence") and len(sheet) == 2 + 6 and "6 sentences" in sheet[0]
    assert len((root / "remote" / f"refs_{inv['speaker']}.tsv").read_text().splitlines()) == 6
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "take1.m4a").write_bytes(clips["m4a"].read_bytes())
    (shared / "take2.mp3").write_bytes(clips["mp3"].read_bytes())
    refs = shared / "refs.tsv"
    refs.write_text(f"{shared / 'take1.m4a'}\tt00\n{shared / 'take2.mp3'}\tt01\n")
    assert main(["--split", "test", "--speaker", "S20", "--refs", str(refs), "--root", str(root), "--prompt-ids",
                 "--device", "phone"]) == 0
    rows = _rows(root)
    assert [(r["prompt_id"], r["codec"], r["device"], r["reference"]) for r in rows] == [
        ("t00", "aac", "phone", "synthetic test sentence 0"), ("t01", "mp3", "phone", "synthetic test sentence 1")]
    refs.write_text(f"{shared / 'take1.m4a'}\td0\n")
    with pytest.raises(ValueError, match="not a test prompt"):
        import_clips("test", "S21", refs, root, prompt_ids=True)
    refs.write_text(f"{shared / 'take1.m4a'}\tt02\n")
    with pytest.raises(ValueError, match="disjoint"):  # S01 is a dev speaker
        import_clips("test", "S01", refs, root, prompt_ids=True)


# ---- the demo pre-flight refuses an open collection --------------------------------------------------------------
def test_preflight_fails_while_the_remote_server_or_a_tunnel_runs(tmp_path, monkeypatch):
    from scripts import start_demo
    monkeypatch.setattr(start_demo, "REMOTE_PORT", 1)  # nothing listens there
    assert start_demo.check_remote(procs=[])["pass"]
    sleeper = [sys.executable, "-c", "import time; time.sleep(30)"]
    server = subprocess.Popen([*sleeper, "scripts/remote_record_server.py"])
    fake = tmp_path / "cloudflared"
    fake.symlink_to(sys.executable)
    tunnel = subprocess.Popen([str(fake), "-c", "import time; time.sleep(30)"])
    try:
        time.sleep(0.3)
        r = start_demo.check_remote()
        assert not r["pass"] and "REMOTE COLLECTION IS OPEN" in r["detail"]
        assert f"remote recording server (pid {server.pid})" in r["detail"] and f"tunnel cloudflared (pid {tunnel.pid})" in r["detail"]
    finally:
        server.kill(), tunnel.kill()
    assert not any(p in start_demo.check_remote()["detail"] for p in (str(server.pid), str(tunnel.pid)))


def test_start_demo_never_starts_the_remote_server_or_a_tunnel():
    root = Path(__file__).parents[1]
    launcher = (root / "start_demo.sh").read_text()
    assert "remote_record_server" not in launcher and "cloudflared" not in launcher and "ngrok" not in launcher
    py = (root / "scripts" / "start_demo.py").read_text()
    assert "scripts.remote_record_server" not in py and "Popen([\"cloudflared" not in py  # it only looks for them


def test_three_people_can_cover_everything_with_dev_and_test_kept_apart(tmp_path):
    """The user's 3-person plan: one dev reader (S01) and two test readers (S04, S05), each prompt read once."""
    root = _root(tmp_path, dev_speakers=())
    (dev_tok, dev_inv), = ri.create(root, _prompts(root), 1, 3, split="dev", min_coverage=1)
    test = ri.create(root, _prompts(root), 2, 6, min_coverage=1)
    assert dev_inv["speaker"] == "S01" and dev_inv["split"] == "dev" and sorted(dev_inv["prompt_ids"]) == ["d0", "d1", "d2"]
    assert [inv["speaker"] for _, inv in test] == ["S04", "S05"]
    covered = [pid for _, inv in test for pid in inv["prompt_ids"]]
    assert sorted(covered) == sorted(f"t{i:02d}" for i in range(12))  # every test prompt exactly once
    with pytest.raises(ValueError, match="cannot cover"):
        ri.create(root, _prompts(root), 2, 6)  # the default still demands 2 speakers per prompt
    c = TestClient(create_remote_app(root, min_interval_s=0))
    assert c.get(f"/r/{dev_tok}/prompts").json()["total"] == 3
