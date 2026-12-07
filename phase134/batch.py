import sys,json,time
from pathlib import Path
import numpy as np
from controls import *

name=sys.argv[1];scale=int(sys.argv[2]);out=Path(__file__).parent/'results';out.mkdir(exist_ok=True)
c=Canvas();g,_,_=old.fixture(c)
sets={'coherent':lambda:g,'phase132':lambda:load(ROOT/'phase132/restored_curve/design.json'),'phase133':lambda:load(ROOT/'phase133/design/after_edit1.json'),'phase129':lambda:old.frozen(129),'font':lambda:old.font(c,'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')}
o=Persistence() if scale==0 else Persistence(112,144);gs=sets[name]();t=time.monotonic()
for i,g in enumerate(gs):
    o.descriptor(g);o.templates(g)
    if i%6==5: print(name,scale,'descriptors',i+1,'seconds',round(time.monotonic()-t,2),flush=True)
r=rec(o,gs);r['seconds']=time.monotonic()-t
(out/f'{name}_{scale}.json').write_text(json.dumps(r,indent=2)+'\n');print(name,scale,r,flush=True)
