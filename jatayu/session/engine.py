"""Hands-free incident session engine (round 16, milestones 1 and 2).

A session is an incident recorded continuously from Start (at the scene) to End (at the hospital).

Capture (item 1): the client sends 16 kHz mono audio in numbered 30 s chunks. Each chunk is written to disk (fsync),
hashed (SHA-256) and logged in the hash chain BEFORE any processing. Chain events are `edit` rows whose payload type is
session_start / chunk / session_end / asr_mode / assign_patient / set_intent / retention / review_complete /
audio_deleted, as reject and mark_unknown already are: the chain's three event types are unchanged. A chunk index can
be re-sent: the same audio is accepted once (idempotent); different audio for a stored index, or a gap, is refused.

Processing (items 2-7): one worker thread drains a queue. Chunks are fed in order to the voice segmenter; each closed
segment is transcribed (the same faster-whisper model and settings), extracted with the existing rules extractor and
validators, attributed to a patient, given an intent, checked against recent entries for a closed-loop repeat, and
written as one `draft` chain row (transcript, standing entries, merged evidence, session metadata). A segment with no
clinical content is still written: its transcript stays, with no entry.

Real time (item 3): backlog = audio received but not yet processed. Above `degrade_s` (default 30 s, one chunk) the beam
drops from 5 to 1; below `restore_s` (default 10 s) it returns. Each switch is a chain event. Audio is never dropped.

Recovery: everything needed is in the chain and on disk. After a crash, `resume()` rebuilds each session's state from
its chain rows (segments written, patient mentions, standing entries) and re-feeds audio from the end of the last
written segment, so no audio is lost and no segment is written twice.

Clock (item 2): recording-clock time of a sample = the device time the client stamped on its chunk (`started_at`, the
time of the chunk's first sample) + the sample's offset in the chunk / 16000. With no stamp, the session's start time +
the sample's position in the whole recording. A wrong device time shifts every recording-clock time by the same amount;
spoken times are compared with it and a mismatch is flagged (time_mismatch)."""
from __future__ import annotations

import io
import json
import logging
import os
import queue
import threading
import time
import wave
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path

import numpy as np

from jatayu.audio import decode_to_16k
from jatayu.audit import AuditLog, sha256_hex
from jatayu.extract import findings as fx
from jatayu.models import Entry, Utterance
from jatayu.output.fhir import to_bundle, validate_bundle
from jatayu.session import attribution as at
from jatayu.session import policy
from jatayu.session import routes as rt_variants
from jatayu.session.people import People
from jatayu.session.segmenter import RATE, StreamSegmenter

log = logging.getLogger(__name__)
CHUNK_S = 30
CONSENT_VERSION = "2026-12-04"
CONSENT_TEXT = ("Hands-free mode records everything said from Start until End. The audio and transcript stay on this "
                "device and are used only to draft the patient record for review. Nothing is sent anywhere.")
RETENTION = ("keep", "delete_after_review")
SESSION_EVENTS = {"session_start", "chunk", "session_end", "asr_mode", "assign_patient", "set_intent", "retention",
                  "review_complete", "audio_deleted", "finding_review"}


class SessionError(Exception):
    def __init__(self, status: int, detail):
        super().__init__(str(detail))
        self.status, self.detail = status, detail


@dataclass
class Settings:
    carry_over_s: float = at.WINDOW_S
    merge_s: float = at.MERGE_S
    retention: str = "keep"
    silent_dose_alert: bool = False
    pause_s: float = at.PAUSE_S  # a silence longer than this ends carry-over (round 17)

    def as_dict(self) -> dict:
        return {"carry_over_s": self.carry_over_s, "merge_s": self.merge_s, "retention": self.retention,
                "silent_dose_alert": self.silent_dose_alert, "pause_s": self.pause_s}


@dataclass
class Chunk:
    index: int
    sha256: str
    samples: int
    offset: int  # global sample position of its first sample
    started_at: datetime
    path: str


@dataclass
class Runtime:
    """In-memory processing state of one session; everything here can be rebuilt from the chain."""
    sid: str
    started_at: datetime
    settings: Settings
    chunks: list[Chunk] = field(default_factory=list)
    ended: bool = False
    fed_chunks: int = 0  # chunks fully fed to the segmenter
    seg_count: int = 0
    processed_upto: int = 0  # global sample position up to which audio has been processed
    segmenter: StreamSegmenter | None = None
    mentions: list[at.Mention] = field(default_factory=list)
    priors: list[at.Prior] = field(default_factory=list)
    history: list[tuple[str | None, Entry]] = field(default_factory=list)  # (patient, entry) of standing entries
    beam: int = 5
    max_backlog_s: float = 0.0
    finished: bool = False  # ended and everything processed
    timings: list[dict] = field(default_factory=list)
    prev_end: int | None = None  # end sample of the last written segment
    texts: dict[int, str] = field(default_factory=dict)  # what was heard, by segment
    somebody_named: bool = False  # a patient tag, a garbled one, or "the other patient" was heard in the session so far
    people: People = field(default_factory=People)  # round 21: who was described, and whether somebody new was since the last tag
    last_pause: datetime | None = None  # start of the segment that followed the latest pause longer than pause_s
    # round 27 part D: the standing medication entries a cancellation may reach (entry id, drug, patient, intent, seg, time),
    # and the ones cancelled
    recent: list[dict] = field(default_factory=list)
    cancelled: set[str] = field(default_factory=set)

    @property
    def received(self) -> int:
        return sum(c.samples for c in self.chunks)

    def backlog_s(self) -> float:
        return max(0.0, (self.received - self.processed_upto) / RATE)

    def time_at(self, sample: int) -> datetime:
        for c in reversed(self.chunks):
            if c.offset <= sample:
                return c.started_at + timedelta(seconds=(sample - c.offset) / RATE)
        return self.started_at + timedelta(seconds=sample / RATE)


def _wav16(samples_i16: np.ndarray) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(samples_i16.tobytes())  # noqa: E702
    return buf.getvalue()


def _read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0


def _parse_time(s: str | None, default: datetime) -> datetime:
    if not s:
        return default
    t = datetime.fromisoformat(s)
    return t if t.tzinfo else t.astimezone()


class SessionEngine:
    def __init__(self, audit: AuditLog, incidents, transcriber, lexicon, extractor, validator: Callable,
                 audio_root: Path, *, degrade_s: float = CHUNK_S, restore_s: float = 10.0, background: bool = True,
                 segmenter_kwargs: dict | None = None):
        self.audit, self.incidents, self.transcriber = audit, incidents, transcriber
        self.lexicon, self.extractor, self.validator = lexicon, extractor, validator
        self.audio_root = Path(audio_root)
        self.degrade_s, self.restore_s = degrade_s, restore_s
        self.background = background
        self.segmenter_kwargs = segmenter_kwargs or {}
        self.runtimes: dict[str, Runtime] = {}
        self.lock = threading.RLock()  # guards runtimes and chunk ingest
        self.work: queue.Queue[str] = queue.Queue()
        self.busy: set[str] = set()
        self.idle = threading.Condition(self.lock)
        self._thread: threading.Thread | None = None
        self.on_segment: Callable[[str, dict], None] | None = None  # test/eval hook

    # ---- capture --------------------------------------------------------------------------------------------------
    def start(self, *, consent: bool, settings: Settings | None = None, label: str | None = None,
              started_at: datetime | None = None) -> dict:
        if not consent:
            raise SessionError(403, "the consent notice must be acknowledged before recording")
        settings = settings or Settings()
        if settings.retention not in RETENTION:
            raise SessionError(422, f"retention must be one of {RETENTION}")
        inc = self.incidents.create(label or "Hands-free session")
        t0 = started_at or datetime.now().astimezone()
        self.audit.append("edit", inc["id"], {
            "type": "session_start", "session_id": inc["id"], "started_at": t0.isoformat(),
            "clock_source": "device clock stamped on each chunk (time of its first sample) + sample offset / 16000; "
                            "without a stamp: session start + position in the recording",
            "settings": settings.as_dict(), "consent": {"version": CONSENT_VERSION, "text": CONSENT_TEXT,
                                                        "acknowledged": True}})
        with self.lock:
            self.runtimes[inc["id"]] = Runtime(inc["id"], t0, settings)
        return {"session_id": inc["id"], "started_at": t0.isoformat(), "settings": settings.as_dict(),
                "chunk_seconds": CHUNK_S}

    def chunk_dir(self, sid: str) -> Path:
        return self.audio_root / "sessions" / sid

    def add_chunk(self, sid: str, index: int, audio: bytes, started_at: datetime | None = None,
                  partial: bool = False) -> dict:
        """Store, hash and log one chunk, then queue it. Same index + same audio again: accepted once."""
        rt = self.runtime(sid)
        samples, _ = decode_to_16k(audio)
        pcm = np.clip(samples * 32768.0, -32768, 32767).astype("<i2")
        wav = _wav16(pcm)
        sha = sha256_hex(wav)
        with self.lock:
            if index < len(rt.chunks):
                if rt.chunks[index].sha256 == sha:
                    return {"index": index, "sha256": sha, "duplicate": True, "next_index": len(rt.chunks)}
                raise SessionError(409, f"chunk {index} is already stored with different audio")
            if rt.ended:
                raise SessionError(409, "the session has ended")
            if index != len(rt.chunks):
                raise SessionError(409, {"message": "chunks must arrive in order", "next_index": len(rt.chunks)})
            if len(pcm) == 0:
                raise SessionError(422, "empty chunk")
            offset = rt.received
            stamp = started_at or (rt.started_at + timedelta(seconds=offset / RATE))
            d = self.chunk_dir(sid)
            d.mkdir(parents=True, exist_ok=True)
            path = d / f"chunk_{index:05d}.wav"
            tmp = path.with_suffix(".tmp")
            with open(tmp, "wb") as fh:  # written and synced to disk before it is logged or processed
                fh.write(wav)
                fh.flush()
                os.fsync(fh.fileno())
            tmp.replace(path)
            self.audit.append("edit", sid, {"type": "chunk", "index": index, "sha256": sha, "samples": int(len(pcm)),
                                            "sample_offset": offset, "started_at": stamp.isoformat(),
                                            "received_at": datetime.now().astimezone().isoformat(),
                                            "path": str(path.relative_to(self.audio_root)), "partial": partial},
                              audio_sha256=sha)
            rt.chunks.append(Chunk(index, sha, int(len(pcm)), offset, stamp, str(path.relative_to(self.audio_root))))
            rt.max_backlog_s = max(rt.max_backlog_s, rt.backlog_s())
        self._schedule(sid)
        return {"index": index, "sha256": sha, "duplicate": False, "next_index": len(rt.chunks)}

    def end(self, sid: str) -> dict:
        rt = self.runtime(sid)
        with self.lock:
            if not rt.ended:
                self.audit.append("edit", sid, {"type": "session_end", "ended_at": datetime.now().astimezone().isoformat(),
                                                "chunks": len(rt.chunks), "samples": rt.received})
                rt.ended = True
        self._schedule(sid)
        return self.status(sid)

    # ---- runtime ----------------------------------------------------------------------------------------------------
    def runtime(self, sid: str) -> Runtime:
        with self.lock:
            rt = self.runtimes.get(sid)
            if rt is None:
                rt = self._rebuild(sid)
                self.runtimes[sid] = rt
            return rt

    def _rebuild(self, sid: str) -> Runtime:
        """The runtime of a session from its chain rows (after a restart or crash)."""
        rows = self.audit.rows(sid)
        start = next((json.loads(r.payload_json) for r in rows if '"session_start"' in r.payload_json
                      and json.loads(r.payload_json).get("type") == "session_start"), None)
        if start is None:
            raise SessionError(404, "not a hands-free session")
        rt = Runtime(sid, datetime.fromisoformat(start["started_at"]), Settings(**start["settings"]))
        for r in rows:
            p = json.loads(r.payload_json)
            kind = p.get("type")
            if r.event_type == "edit" and kind == "chunk":
                rt.chunks.append(Chunk(p["index"], p["sha256"], p["samples"], p["sample_offset"],
                                       datetime.fromisoformat(p["started_at"]), p["path"]))
            elif r.event_type == "edit" and kind == "session_end":
                rt.ended = True
            elif r.event_type == "edit" and kind == "asr_mode":
                rt.beam = p["beam"]
            elif r.event_type == "draft" and "session" in p and not p.get("reviewer_added"):
                s = p["session"]
                rt.seg_count = max(rt.seg_count, s["segment"]["index"] + 1)
                rt.processed_upto = max(rt.processed_upto, s["segment"]["end_sample"])
                if rt.prev_end is not None and (s["segment"]["start_sample"] - rt.prev_end) / RATE > rt.settings.pause_s:
                    rt.last_pause = datetime.fromisoformat(s["segment"]["start_time"])
                rt.prev_end = s["segment"]["end_sample"]
                rt.texts[s["segment"]["index"]] = p["utterance"]["raw_transcript"]
                rt.somebody_named = rt.somebody_named or policy.names_somebody(p["utterance"]["raw_transcript"])
                rt.people.read(p["utterance"]["raw_transcript"])
                rt.mentions += [at.Mention(m["patient"], m["seg"], m["pos"], m["end"], datetime.fromisoformat(m["time"]))
                                for m in s.get("mentions", [])]
                from jatayu.incident import ENTRY

                for raw in p["entries"]:
                    e = ENTRY.validate_python(raw)
                    m = s["entries"][e.id]
                    rt.priors.append(at.Prior(e.id, m["patient"], m["basis"], tuple(m["key"]) if m["key"] else None,
                                              datetime.fromisoformat(m["segment_time"]), m["seg"], m["pos"], m.get("person")))
                    rt.history.append((m["patient"], e))
                    if e.kind == "medication":
                        rt.recent.append({"entry_id": e.id, "drug": e.drug.value, "patient": m["patient"], "intent": m["intent"],
                                          "seg": m["seg"], "time": datetime.fromisoformat(m["segment_time"])})
                for mg in p.get("merged", []):
                    _merged_intent(rt, mg["into"], mg["intent"])
                for c in s.get("cancels", []):
                    _cancel(rt, c["entry_id"])
            elif r.event_type == "edit" and kind == "session_processed":
                rt.processed_upto = max(rt.processed_upto, p["upto_sample"])
        rt.finished = False
        if rt.ended and rt.processed_upto >= rt.received:
            rt.finished = True
        return rt

    def resume(self) -> list[str]:
        """After a restart: queue every session that still has audio to process."""
        sids = []
        for inc in self.incidents.list():
            try:
                rt = self.runtime(inc["id"])
            except SessionError:
                continue
            if not rt.finished:
                self._schedule(inc["id"])
                sids.append(inc["id"])
        return sids

    # ---- processing -------------------------------------------------------------------------------------------------
    def _schedule(self, sid: str) -> None:
        if not self.background:
            self.process(sid)
            return
        with self.lock:
            self.busy.add(sid)
        self.work.put(sid)
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(target=self._loop, name="session-worker", daemon=True)
            self._thread.start()

    def _loop(self) -> None:
        while True:
            sid = self.work.get()
            try:
                self.process(sid)
            except Exception:  # keep the worker alive; the session can be resumed
                log.exception("session %s: processing failed", sid)
            finally:
                with self.lock:
                    if self.work.empty() or sid not in list(self.work.queue):
                        self.busy.discard(sid)
                    self.idle.notify_all()

    def wait_idle(self, sid: str, timeout: float = 600) -> bool:
        deadline = time.monotonic() + timeout
        with self.lock:
            while sid in self.busy:
                left = deadline - time.monotonic()
                if left <= 0:
                    return False
                self.idle.wait(left)
        return True

    def process(self, sid: str) -> None:
        """Feed every stored chunk not yet fed, write each closed segment, flush at the end."""
        rt = self.runtime(sid)
        if rt.finished:
            return
        if rt.segmenter is None:
            rt.segmenter = StreamSegmenter(start_sample=rt.processed_upto, **self.segmenter_kwargs)
            # re-feed from the end of the last written segment (after a restart, part of a chunk may be pending)
            rt.fed_chunks = 0
            for c in rt.chunks:
                if c.offset + c.samples <= rt.processed_upto:
                    rt.fed_chunks += 1
                else:
                    break
            if rt.fed_chunks < len(rt.chunks):
                c = rt.chunks[rt.fed_chunks]
                skip = max(0, rt.processed_upto - c.offset)
                t0 = time.perf_counter()
                samples = _read_wav(self.audio_root / c.path)[skip:]
                for seg in rt.segmenter.feed(samples):
                    self._segment(rt, seg)
                rt.fed_chunks += 1
                self._chunk_done(rt, c, time.perf_counter() - t0)
        while True:
            with self.lock:
                if rt.fed_chunks >= len(rt.chunks):
                    break
                c = rt.chunks[rt.fed_chunks]
            t0 = time.perf_counter()
            for seg in rt.segmenter.feed(_read_wav(self.audio_root / c.path)):
                self._segment(rt, seg)
            rt.fed_chunks += 1
            self._chunk_done(rt, c, time.perf_counter() - t0)
        with self.lock:
            done_feeding = rt.ended and rt.fed_chunks >= len(rt.chunks)
        if done_feeding and not rt.finished:
            for seg in rt.segmenter.flush():
                self._segment(rt, seg)
            rt.processed_upto = rt.received
            self.audit.append("edit", sid, {"type": "session_processed", "upto_sample": rt.received,
                                            "segments": rt.seg_count, "max_backlog_s": round(rt.max_backlog_s, 2)})
            rt.finished = True

    def _chunk_done(self, rt: Runtime, c: Chunk, seconds: float) -> None:
        rt.processed_upto = max(rt.processed_upto, min(rt.segmenter.buf_start, c.offset + c.samples))
        rt.timings.append({"chunk": c.index, "audio_s": c.samples / RATE, "process_s": round(seconds, 4),
                           "backlog_s": round(rt.backlog_s(), 2)})
        self._adjust_beam(rt)

    def _adjust_beam(self, rt: Runtime) -> None:
        b = rt.backlog_s()
        rt.max_backlog_s = max(rt.max_backlog_s, b)
        new = 1 if b > self.degrade_s else 5 if b < self.restore_s else rt.beam
        if new != rt.beam:
            self.audit.append("edit", rt.sid, {"type": "asr_mode", "beam": new, "backlog_s": round(b, 2),
                                               "reason": "behind real time: beam 5 -> 1" if new == 1 else "caught up: beam 1 -> 5"})
            rt.beam = new

    def _transcribe(self, samples: np.ndarray, beam: int):
        try:
            return self.transcriber.transcribe(samples, beam_size=beam)
        except TypeError:  # a transcriber without the per-call beam (tests): same settings
            return self.transcriber.transcribe(samples)

    def _segment(self, rt: Runtime, seg) -> None:
        from jatayu.asr_confidence import flag_low_confidence

        t_start = rt.time_at(seg.start)
        t_end = rt.time_at(seg.end)
        idx = rt.seg_count
        asr = self._transcribe(seg.samples, rt.beam)
        text = asr.text
        pcm = np.clip(seg.samples * 32768.0, -32768, 32767).astype("<i2")
        seg_sha = sha256_hex(_wav16(pcm))
        utt = Utterance(incident_id=rt.sid, capture_time=t_start, raw_transcript=text, audio_sha256=seg_sha)
        if text.strip():
            # round 17: route spellings ("I V", "eye em", "I am" after a unit) are rewritten to their code, same length,
            # so every span still points into the transcript as heard
            norm, variants = rt_variants.normalise(text)
            norm = at.hide_tag_numbers(norm)  # round 19: the number of "patient 1" is never a dose
            if hasattr(self.extractor, "extract_with_warnings"):
                entries, _ = self.extractor.extract_with_warnings(norm, t_start)
            else:
                entries = self.extractor.extract(norm, t_start)
            entries = [rt_variants.apply(e, variants, text) for e in entries]
        else:
            entries = []
        # round 26: vitals never make a drug entry ("glucose 5.6" is a reading, not dextrose; "oxygen saturation 94" is not oxygen given).
        # A drug whose word is inside the words of a vital is dropped; the chain row keeps what was dropped (session.not_drugs).
        vital_spans = [f.span for f in fx.read_vitals(text)] if text.strip() else []
        not_drugs = []
        for e in list(entries):
            if e.kind == "medication" and e.drug.span and any(a <= e.drug.span[0] < b for a, b in vital_spans):
                entries.remove(e)
                not_drugs.append({"drug": e.drug.value, "raw": e.drug.raw, "span": list(e.drug.span), "segment": idx,
                                  "message": "Read as a vital sign, not a drug: no entry."})
        # round 26 fix 3: a word that is not a known drug, inside the words of an injury or complaint, makes no entry
        # ("Female, 50, leg looks broken" made the drug "leg looks", 50 of it: the age as the dose). A known drug is never
        # dropped here.
        if text.strip() and any(e.kind == "medication" and any(f.code == "drug_not_in_lexicon" for f in e.flags) for e in entries):
            body_spans = [f.span for f in fx.read(text) if f.kind in ("injury", "complaint")]
            for e in list(entries):
                if (e.kind == "medication" and e.drug.span and any(f.code == "drug_not_in_lexicon" for f in e.flags)
                        and any(a <= e.drug.span[0] < b for a, b in body_spans)):
                    entries.remove(e)
                    not_drugs.append({"drug": e.drug.value, "raw": e.drug.raw, "span": list(e.drug.span), "segment": idx,
                                      "message": "Words of an injury or complaint, not a drug: no entry."})
        # round 27 part D: a drug said with a negation, or cancelled later in the same utterance, makes no entry. It is
        # recorded as not given with the words that said so (session.not_given), after its patient is read below.
        negated = []
        drug_spans = [e.drug.span for e in entries if e.kind == "medication" and e.drug.span]
        for e in [x for x in entries if x.kind == "medication"]:
            neg = at.negation(e, text, [sp for sp in drug_spans if sp != e.drug.span])
            if neg:
                entries.remove(e)
                negated.append((e, neg))
        # round 17: a drug named with no dose, no route and no action word makes no entry; it is listed as a mention
        kept, drug_mentions = [], []
        for e in entries:
            if at.creates_entry(e, text):
                kept.append(e)
            else:
                drug_mentions.append({"id": f"{utt.id}:{len(drug_mentions)}", "drug": e.drug.value, "raw": e.drug.raw,
                                      "span": list(e.drug.span) if e.drug.span else None, "segment": idx,
                                      "start_sample": seg.start, "end_sample": seg.end, "start_time": t_start.isoformat(),
                                      "transcript": text, "code": "mention_only",
                                      "message": "Named with no dose, route or action word: not recorded as given or ordered."})
        entries = kept
        words = getattr(asr, "words", None) or []
        if words:
            entries = flag_low_confidence(entries, words)
        gap_s = 0.0 if rt.prev_end is None else (seg.start - rt.prev_end) / RATE
        if gap_s > rt.settings.pause_s:
            rt.last_pause = t_start  # carry-over from before this silence is not trusted
        mentions = at.find_mentions(text, idx, t_start, words)
        prior_mentions = list(rt.mentions)
        all_mentions = prior_mentions + mentions
        rt.texts[idx] = text
        rt.somebody_named = rt.somebody_named or policy.names_somebody(text)
        new_before = rt.people.standing
        described = rt.people.read(text)
        standing, merged, meta = [], [], {}
        for e in entries:
            a = at.attribute(e, text, mentions, prior_mentions, t_start, rt.settings.carry_over_s, rt.last_pause, described, new_before)
            history = [x for p, x in rt.history if a.patient is None or p == a.patient]
            e = self.validator([e], history)[0]
            intent, iflags = at.intent(e, text)
            key, pos = at.merge_key(e, text), at.anchor(e)
            dec = at.merge_decision(key, a.patient, a.basis, idx, pos, t_start, rt.priors, all_mentions,
                                    rt.settings.merge_s, nobody_named=not rt.somebody_named, person=a.person,
                                    unsure=partial(policy.two_doses, basis=a.basis, seg=idx, pos=pos, texts=rt.texts))
            extra = list(a.flags) + iflags + at.time_flags(e, t_start, text)
            if dec and dec[0] == "duplicate":
                extra.append(at.duplicate_flag(dec[1], "drug" if e.kind == "medication" else "procedure"))
            e = e.model_copy(update={"flags": list(e.flags) + extra})
            m = {"patient": a.patient, "basis": a.basis, "intent": intent, "seg": idx, "pos": pos,
                 "key": list(key) if key else None, "segment_time": t_start.isoformat(),
                 "time_source": "spoken" if (e.time is not None and e.time.span is not None) else "recording_clock",
                 "mention": None if a.mention is None else {"patient": a.mention.patient, "seg": a.mention.seg,
                                                            "time": a.mention.time.isoformat()}}
            if any(f.code == "drug_not_in_lexicon" for f in e.flags) and e.drug.raw and hasattr(self.extractor, "suggest"):
                m["suggestion"] = self.extractor.suggest(e.drug.raw)  # round 22: shown on the card, never the value until a reviewer takes it
            if a.person is not None:
                m["person"] = a.person
            if a.basis == "carry_over" and a.mention is not None:
                gap = (t_start - a.mention.time).total_seconds()
                m["carry_over"] = {"gap_s": round(gap, 1), "confidence": at.carry_confidence(gap, rt.settings.carry_over_s)}
            if dec and dec[0] == "merge":
                merged.append({"into": dec[1], "entry": e.model_dump(mode="json"), **m})
                _merged_intent(rt, dec[1], intent)
                continue
            standing.append(e)
            meta[e.id] = m
            rt.priors.append(at.Prior(e.id, a.patient, a.basis, key, t_start, idx, pos, a.person))
            rt.history.append((a.patient, e))
            if e.kind == "medication":
                rt.recent.append({"entry_id": e.id, "drug": e.drug.value, "patient": a.patient, "intent": intent, "seg": idx,
                                  "time": t_start})
        not_given, cancels = [], []
        seg_info = {"segment": idx, "start_sample": seg.start, "end_sample": seg.end, "start_time": t_start.isoformat(),
                    "transcript": text}
        for k, (e, neg) in enumerate(negated):
            a = at.attribute(e, text, mentions, prior_mentions, t_start, rt.settings.carry_over_s, rt.last_pause, described, new_before)
            # "Hold the ondansetron" after "Ondansetron 4 mg IV, drawing it up": the earlier order of that drug is cancelled
            target = _cancel_target(rt, idx, t_start, e.drug.value, before_seg=True) if neg["where"] == "before" and e.dose_value.value is None else None
            if target:
                cancels.append({"entry_id": target, **seg_info, "cue": neg["cue"], "cue_span": neg["span"],
                                "message": f"Cancelled by \u201c{text.strip()}\u201d: recorded as not given, no entry."})
                _cancel(rt, target)
                continue
            not_given.append({"id": f"{utt.id}:ng{k}", "reason": neg["reason"], "drug": e.drug.value, "raw": e.drug.raw,
                              "dose": e.dose_value.value, "unit": e.dose_unit.value, "route": e.route.value,
                              "span": list(e.drug.span), "cue": neg["cue"], "cue_span": neg["span"], "where": neg["where"],
                              "patient": a.patient, "basis": a.basis, **seg_info,
                              "message": f"Said as not given (\u201c{neg['cue']}\u201d): recorded as not given, no entry."})
        cue = at.cancel_cue(text) if text.strip() else None
        if cue:  # "Cancel that." / "No, hold it." / "Don't give it.": the latest order not stated as given, by either medic
            target = _cancel_target(rt, idx, t_start, cue["drug"], before_seg=True)
            if target:
                cancels.append({"entry_id": target, **seg_info, "cue": cue["cue"], "cue_span": cue["span"],
                                "message": f"Cancelled by \u201c{text.strip()}\u201d: recorded as not given, no entry."})
                _cancel(rt, target)
        found = read_findings(text, idx, t_start, words, mentions, prior_mentions, rt, described, new_before, utt.id)
        bundle = to_bundle(utt, standing, self.lexicon)
        validate_bundle(bundle)
        session = {"segment": {"index": idx, "start_sample": seg.start, "end_sample": seg.end,
                               "start_time": t_start.isoformat(), "end_time": t_end.isoformat(),
                               "chunks": [c.index for c in rt.chunks if c.offset < seg.end and c.offset + c.samples > seg.start],
                               "beam": rt.beam, "asr_latency_s": round(getattr(asr, "latency_s", 0.0), 4),
                               "gap_before_s": round(gap_s, 2)},
                   "mentions": [{"patient": m.patient, "seg": m.seg, "pos": m.pos, "end": m.end, "time": m.time.isoformat()}
                                for m in mentions],
                   "described": [{"words": p.words, "pos": p.pos} for p in described],
                   "entries": meta, "drug_mentions": drug_mentions, "findings": found, "not_drugs": not_drugs,
                   "not_given": not_given, "cancels": cancels}
        payload = {"type": "draft", "utterance": utt.model_dump(mode="json"),
                   "entries": [e.model_dump(mode="json") for e in standing], "bundle": bundle, "session": session,
                   "merged": merged}
        self.audit.append("draft", rt.sid, payload, transcript=text, audio_sha256=seg_sha)
        rt.mentions += mentions
        rt.seg_count += 1
        rt.prev_end = seg.end
        rt.processed_upto = max(rt.processed_upto, seg.end)
        if self.on_segment:
            self.on_segment(rt.sid, payload)

    # ---- reviewer additions (round 17) -----------------------------------------------------------------------------
    def add_entry(self, sid: str, *, patient: str, drug: str, intent: str, audio_s: float, dose_value: float | None = None,
                  dose_unit: str | None = None, route: str | None = None, time: datetime | None = None,
                  from_mention: str | None = None) -> dict:
        """The reviewer adds a medication entry the system missed. It is a `draft` row of its own, flagged
        added_by_reviewer, linked to a time in the recording, source "user" on every field, and it stands unconfirmed like
        any other entry. Nothing here is heard or inferred by the system."""
        from jatayu.models import Field, Flag, MedicationEntry

        rt = self.runtime(sid)
        if not rt.ended:
            raise SessionError(409, "end the session first: entries are added at review")
        if intent not in ("ordered", "given"):
            raise SessionError(422, "intent must be ordered or given")
        canon = self.lexicon.lookup_drug(drug)
        if canon is None:
            raise SessionError(422, f"unknown drug '{drug}': choose a name from the list")
        unit = None if dose_unit in (None, "") else self.lexicon.canonical_unit(dose_unit)
        if dose_unit not in (None, "") and unit is None:
            raise SessionError(422, f"unknown unit '{dose_unit}'")
        rte = None if route in (None, "") else self.lexicon.canonical_route(route)
        if route not in (None, "") and rte is None:
            raise SessionError(422, f"unknown route '{route}'")
        if dose_value is not None and not dose_value > 0:
            raise SessionError(422, "the dose must be above zero")
        if not 0 <= audio_s <= rt.received / RATE:
            raise SessionError(422, f"the audio time must be inside the recording (0 to {rt.received / RATE:.0f} s)")
        sample = int(audio_s * RATE)
        when = time or rt.time_at(sample)
        user = lambda v: Field(value=v, span=None, confidence=1.0, source="user") if v is not None else Field.missing("user")  # noqa: E731
        flags = [Flag(code="added_by_reviewer", field=None, severity="low",
                      message="Added by the reviewer at review: the system did not hear this entry.")]
        for name, val, sev in (("dose_value", dose_value, "high"), ("dose_unit", unit, "high"), ("route", rte, "medium")):
            if val is None and not (name == "dose_unit" and dose_value is None):
                flags.append(Flag(code="field_missing", field=name, severity=sev,
                                  message=f"{name.replace('_', ' ').capitalize()} not stated."))
        entry = MedicationEntry(drug=user(canon), dose_value=user(dose_value), dose_unit=user(unit), route=user(rte),
                                time=Field(value=when, span=None, confidence=1.0, source="user"), flags=flags)
        history = [x for p, x in rt.history if p == patient]
        entry = self.validator([entry], history)[0]
        utt = Utterance(incident_id=sid, capture_time=when, raw_transcript="[entry added by the reviewer]")
        bundle = to_bundle(utt, [entry], self.lexicon)
        validate_bundle(bundle)
        meta = {"patient": patient, "basis": "reviewer", "intent": intent, "seg": -1, "pos": 0, "key": None,
                "segment_time": when.isoformat(), "time_source": "user", "mention": None, "added_by_reviewer": True,
                "audio": {"start_sample": sample, "end_sample": min(sample + 8 * RATE, rt.received),
                          "start_time": rt.time_at(sample).isoformat()}, "from_mention": from_mention}
        payload = {"type": "draft", "utterance": utt.model_dump(mode="json"), "entries": [entry.model_dump(mode="json")],
                   "bundle": bundle, "reviewer_added": True, "reviewer_entry": {"entry_id": entry.id, "meta": meta}}
        row = self.audit.append("draft", sid, payload, transcript=utt.raw_transcript)
        rt.history.append((patient, entry))
        return {"entry_id": entry.id, "seq": row.seq}

    # ---- status -----------------------------------------------------------------------------------------------------
    def status(self, sid: str) -> dict:
        rt = self.runtime(sid)
        return {"session_id": sid, "started_at": rt.started_at.isoformat(), "settings": rt.settings.as_dict(),
                "chunks": len(rt.chunks), "next_index": len(rt.chunks), "received_s": round(rt.received / RATE, 2),
                "processed_s": round(min(rt.processed_upto, rt.received) / RATE, 2), "backlog_s": round(rt.backlog_s(), 2),
                "max_backlog_s": round(rt.max_backlog_s, 2), "beam": rt.beam, "segments": rt.seg_count,
                "ended": rt.ended, "finished": rt.finished}

    def segment_audio(self, sid: str, start: int, end: int) -> bytes:
        rt = self.runtime(sid)
        parts = []
        for c in rt.chunks:
            lo, hi = max(start, c.offset), min(end, c.offset + c.samples)
            if lo >= hi:
                continue
            path = self.audio_root / c.path
            if not path.exists():
                raise SessionError(410, "the audio was deleted after review (its hashes are kept in the chain)")
            parts.append(_read_wav(path)[lo - c.offset:hi - c.offset])
        pcm = np.clip(np.concatenate(parts) * 32768.0, -32768, 32767).astype("<i2") if parts else np.zeros(0, "<i2")
        return _wav16(pcm)


def _merged_intent(rt: Runtime, into: str, intent: str) -> None:
    for r in rt.recent:
        if r["entry_id"] == into:
            r["intent"] = at.merged_intent([r["intent"], intent])


def _cancel(rt: Runtime, entry_id: str) -> None:
    """A cancelled entry is out of reach of a later merge (a new order is never folded into it) and of another cancellation."""
    rt.cancelled.add(entry_id)
    rt.priors = [p for p in rt.priors if p.entry_id != entry_id]


def _cancel_target(rt: Runtime, idx: int, t: datetime, drug: str | None, before_seg: bool = False) -> str | None:
    """The latest medication entry, not cancelled, not stated as given, from at most two utterances back and CANCEL_S seconds
    (a cancellation said on its own reaches only earlier utterances); of `drug` if one was named."""
    for r in reversed(rt.recent):
        if r["entry_id"] in rt.cancelled or (before_seg and r["seg"] >= idx):
            continue
        if idx - r["seg"] > 2 or (t - r["time"]).total_seconds() > at.CANCEL_S:
            break
        if r["intent"] != "given" and (drug is None or r["drug"] == drug):
            return r["entry_id"]
    return None


def read_findings(text: str, idx: int, t_start: datetime, words: list[dict], mentions: list[at.Mention],
                  prior_mentions: list[at.Mention], rt: Runtime, described, new_before, utt_id: str) -> list[dict]:
    """Round 26: vitals, complaint, mechanism, injuries, age and sex said in this segment, each with its patient (the same
    rules as an entry: explicit, carry-over or unassigned), the time it was said and its words. They make no entry."""
    out = []
    for f in fx.read(text):
        a = at.attribute_at(f.span[0], f.span, text, mentions, prior_mentions, t_start, rt.settings.carry_over_s,
                            rt.last_pause, described, new_before)
        w = next((w for w in words if w.get("start_char", -1) <= f.span[0] < w.get("end_char", -1) + 1), None)
        said = t_start + timedelta(seconds=w["start_s"]) if w and "start_s" in w else t_start
        d = {"id": f"{utt_id}:f{len(out)}", **f.as_dict(), "display": f.display(), "patient": a.patient, "basis": a.basis,
             "flags": [x.model_dump() for x in a.flags], "segment": idx, "time": said.isoformat()}
        if a.person is not None:
            d["person"] = a.person
        if a.basis == "carry_over" and a.mention is not None:
            gap = (t_start - a.mention.time).total_seconds()
            d["carry_over"] = {"gap_s": round(gap, 1), "confidence": at.carry_confidence(gap, rt.settings.carry_over_s)}
        out.append(d)
    return out


def chunk_paths(engine: SessionEngine, sid: str) -> Sequence[Path]:
    return [engine.audio_root / c.path for c in engine.runtime(sid).chunks]
