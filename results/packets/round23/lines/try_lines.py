import sys, tempfile, random, numpy as np, json
from pathlib import Path
from datetime import datetime, timedelta
from collections import Counter
from datagen.scenes import _speech, _noise_track
from datagen.voices import VOICES
from eval.blind2_scenes import INDIAN, US, gb_voices
from eval import scenes as es, r20
from jatayu.asr import Transcriber
from jatayu.lexicon import Lexicon
from jatayu.session.engine import Settings
LINES=json.loads(Path(sys.argv[1]).read_text()); N=int(sys.argv[2])
lex=Lexicon.load(); asr=Transcriber(lexicon=lex)
pool=INDIAN+US+gb_voices()+VOICES
per=Counter(); full=0
for k in range(N):
    rng=random.Random(k); va,vb=rng.sample(pool,2)
    parts=[(int((1+t)*16000),_speech(va if r=="lead" else vb,x)) for t,r,x in LINES]
    n=max(a+len(x) for a,x in parts)+32000; y=np.zeros(n,np.float32)
    for a,x in parts: y[a:a+len(x)]+=x
    p=float(np.mean(np.concatenate([x for _,x in parts])**2)); tr=_noise_track("engine",n,rng); y=y+tr*np.sqrt(p/(float(np.mean(tr**2))*100))
    y*=0.9/max(0.9,float(np.abs(y).max())); pcm=(y*32767).astype(np.int16)
    app=es.app_at(Path(tempfile.mkdtemp()),asr); eng=app.state.session_engine; t0=datetime(2026,12,8,10,0).astimezone()
    sid=eng.start(consent=True,settings=Settings(),started_at=t0)["session_id"]
    for i in range((len(pcm)+es.CHUNK-1)//es.CHUNK):
        c=pcm[i*es.CHUNK:(i+1)*es.CHUNK]; eng.add_chunk(sid,i,es.wav_bytes(c),t0+timedelta(seconds=30*i),partial=len(c)<es.CHUNK)
    es.finish(eng,sid,[])
    from fastapi.testclient import TestClient
    v=TestClient(app).get(f"/api/sessions/{sid}").json()
    got=[]
    for e in sorted(r20.all_entries(v),key=lambda e:e["segment"]["start_sample"]):
        x=e["entry"]; d=x.get("drug") or x.get("procedure"); s=e.get("suggestion")
        got.append((e["patient"],d["value"],(s or {}).get("drug"),(x.get("dose_value") or {}).get("value"),(x.get("dose_unit") or {}).get("value"),(x.get("route") or {}).get("value"),e["intent"],e["basis"]))
    want=json.loads(Path(sys.argv[3]).read_text())
    ok=[any(g[0]==w[0] and (g[1]==w[1] or g[2]==w[1]) and list(g[3:6])==w[2:5] and g[6]=="given" for g in got) for w in want]
    chip=any(g[2]=="nitroglycerin" for g in got)
    for w,o in zip(want,ok): per[w[1]]+=o
    per["chip"]+=chip; per["no extra"]+=len(got)==len(want); good=all(ok) and chip and len(got)==len(want); full+=good
    if not good: print(k,va.id,vb.id,got); print("     ",[s["transcript"] for s in v["segments"]])
print("ALL RIGHT",full,"of",N,dict(per))
