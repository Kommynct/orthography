"""Bounded all-rival rows for previously named historical conflict pairs."""
import sys,json
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
from contrast import old,contour,observe,Canvas,correspondence
from controls import frozen,font
LABELS='abcdefghijklmnopqrstuvwxyz0123456789 '
TARGETS='b4tw2iq'

def run(stage,method):
    c=Canvas();gs=(frozen(129) if stage=='129' else font(c,'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'))+[Polygon()]
    fn,of=(old.contour,old.observe) if method=='old' else (contour,observe)
    templates=[fn(c.raster(g),c.scale,24) for g in gs];out={}
    for ch in TARGETS:
        i=LABELS.index(ch);a=of(gs[i],c,24,transforms=False);rows={}
        for k,conds in [('structure',[('intact',a.image,a.core),*a.variants]),('group',[('intact',a.image,a.core),*a.variants,*[v for v in a.groups if v[0]!='lost_group']]),('full_group_loss',[('intact',a.image,a.core),*[v for v in a.groups if v[0]=='lost_group']])]:
            worst=(float('inf'),None,None)
            for name,x,d in conds:
                self_cost=correspondence(d,templates[i]);v=np.array([correspondence(d,t)-self_cost if j!=i else np.inf for j,t in enumerate(templates)]);j=int(v.argmin());candidate=(float(v[j]),LABELS[j],name)
                if candidate[0]<worst[0]:worst=candidate
            rows[k]=list(worst)
        out[ch]=rows;print(stage,method,ch,rows,flush=True)
    p=Path(__file__).parent/'results'/f'rows_{stage}_{method}.json';p.write_text(json.dumps(out,indent=2)+'\n')

if __name__=='__main__':run(*sys.argv[1:])
