import sys, random, json, numpy as np
from collections import Counter
from datetime import datetime
from datagen.scenes import _speech, _noise_track
from datagen.voices import VOICES
from eval.blind2_scenes import INDIAN, US, gb_voices
from jatayu.asr import Transcriber
from jatayu.lexicon import Lexicon
from jatayu.extract.rules import RulesExtractor
from jatayu.session import attribution as at
from jatayu.session.people import People
lex=Lexicon.load(); asr=Transcriber(lexicon=lex); x=RulesExtractor(lex,never_guess=True); T=datetime(2026,12,8).astimezone()
voices=INDIAN+US+gb_voices()+VOICES
for line in open(sys.argv[1]):
    line=line.strip()
    if not line: continue
    want,t=line.split(" | "); ok=0; okin=0; bad=Counter()
    for i,v in enumerate(voices):
        y=_speech(v,t); a=np.concatenate([np.zeros(8000,np.float32),y,np.zeros(8000,np.float32)]); rng=random.Random(i)
        tr=_noise_track("engine",len(a),rng); a=a+tr*np.sqrt(float(np.mean(y**2))/(float(np.mean(tr**2))*100)); a/=max(1,float(np.abs(a).max()))
        txt=asr.transcribe(a.astype(np.float32)).text.strip()
        if want.startswith("tag"): good=[m.patient for m in at.find_mentions(txt,0,T)][:1]==[want.split()[1]]
        elif want=="new":
            p=People(); p.read("Patient one, driver, chest pain."); good=bool(p.read(txt))
        else:
            pat,d,q,u,r=want.split(","); es=x.extract(txt,T); good=False
            if len(es)==1 and es[0].kind=="medication":
                e=es[0]; s=x.suggest(e.drug.raw) if any(f.code=="drug_not_in_lexicon" for f in e.flags) else None
                name=("chip:"+s["drug"]) if s else e.drug.value
                good=name==d and e.dose_value.value==float(q) and e.dose_unit.value==u and e.route.value==r and at.intent(e,txt)[0]=="given"
            if pat!="-": good=good and [m.patient for m in at.find_mentions(txt,0,T)]==[pat]
        ok+=good; okin+=good and v.accent=="in"
        if not good: bad[txt]+=1
    print(f"{ok}/{len(voices)} (in {okin}/{sum(v.accent=='in' for v in voices)})  {t}   BAD: {[b for b,_ in bad.most_common(4)]}",flush=True)
