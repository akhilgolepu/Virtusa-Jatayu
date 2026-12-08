"""Round 23 headless check of the "sounds like" chip: two scenes as finished sessions on a throwaway database. python serve.py; port 8019."""
import json
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from eval import blind_scenes as bs, r20, scenes as es
from jatayu.session.engine import Settings

base, _ = es.transcriber(None)
work = Path(tempfile.mkdtemp(prefix="r23ui-"))
root = r20.ROOTS["blind2"]
app = es.app_at(work, es.CachedASR(base, root / r20.CACHE["blind2"]))
engine, ids = app.state.session_engine, {}
for name in ("C10_chatter_with_numbers", "C4_indian_names_and_routes"):
    scene, audio = es.read_scene(name, root)
    t0 = bs.scene_start(scene)
    sid = engine.start(consent=True, settings=Settings(), started_at=t0)["session_id"]
    for i in range((len(audio) + es.CHUNK - 1) // es.CHUNK):
        part = audio[i * es.CHUNK:(i + 1) * es.CHUNK]
        engine.add_chunk(sid, i, es.wav_bytes(part), t0 + timedelta(seconds=30 * i), partial=len(part) < es.CHUNK)
    es.finish(engine, sid, [])
    ids[name] = sid
Path(sys.argv[1]).write_text(json.dumps(ids))
uvicorn.run(app, host="127.0.0.1", port=8019, log_level="warning")
