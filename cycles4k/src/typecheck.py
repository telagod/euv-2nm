# Validate compositor typography independently from scene rendering.
import numpy as np
import compose,titles,captions
from edit import ROOT
from pathlib import Path
from fontTools.ttLib import TTFont
from collections import defaultdict
from functools import lru_cache
import json
chars=defaultdict(set)
lines=set()
missing=defaultdict(set)
contexts=[]
@lru_cache(12)
def supported(path,index):return TTFont(path,fontNumber=index,lazy=True).getBestCmap()
def record(context,fn):
    def marked(text,size,*args):
        font=context.font(size,args[-1])
        face=Path(font.path).name
        new=set(text)-chars[face]
        allowed=supported(font.path,font.index)
        bad={c for c in new if ord(c) not in allowed}
        if bad:
            missing[face]|=bad
            contexts.append((n,reel,f,face,text))
        chars[face]|=new
        lines.add(text)
        return fn(text,size,*args)
    return marked
for m in (titles,captions):m.glyph=record(m,m.glyph)
img=np.zeros((432,768,3),'u1')
aux=np.zeros_like(img)
for n,(reel,f) in enumerate(compose.frames(),1):
    compose.caption(img,reel,f,aux)
    if n%480==0:print(n,'/',reel,f,flush=True)
print('frames',n,'captions',len(lines),'fonts',{k:len(v) for k,v in chars.items()})
print('missing',missing,contexts[:12])
assert not missing and n==compose.TOTAL
(ROOT/'typography.json').write_text(json.dumps(dict(frames=n,distinct_strings=len(lines),unique_characters={k:len(v) for k,v in chars.items()},missing=[]),indent=2)+'\n')
