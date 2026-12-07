"""Compute each glyph descriptor once, then evaluate all rivals in one process."""
from pathlib import Path
import json,sys,time
from concurrent.futures import ProcessPoolExecutor
from controls import *


def descriptor(args):
    wkb,scale=args
    g=S.from_wkb(wkb);o=Persistence() if scale==0 else Persistence(112,144)
    k,d=o.descriptor(g);t=o.templates(g)
    return k,d,t


def main():
    name=sys.argv[1];scale=int(sys.argv[2]);out=Path(__file__).parent/'corrected';out.mkdir(exist_ok=True)
    c=Canvas();g,_,_=old.fixture(c)
    sets={'coherent':lambda:g,'phase132':lambda:load(ROOT/'phase132/restored_curve/design.json'),'phase133':lambda:load(ROOT/'phase133/design/after_edit1.json'),'phase129':lambda:old.frozen(129),'font':lambda:old.font(c,'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')}
    o=Persistence() if scale==0 else Persistence(112,144);gs=sets[name]();t=time.monotonic()
    with ProcessPoolExecutor(max_workers=4) as pool:
        for k,d,q in pool.map(descriptor,[(S.to_wkb(g),scale) for g in gs]):o.cache[k]=d;o.template_cache[k]=q
    print(name,scale,'descriptors',len(gs),round(time.monotonic()-t,2),flush=True)
    r=rec(o,gs);r['seconds']=time.monotonic()-t
    (out/f'{name}_{scale}.json').write_text(json.dumps(r,indent=2)+'\n');print(name,scale,r,flush=True)

if __name__=='__main__':main()
