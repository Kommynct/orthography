"""Recover the actual stalled-split observer disagreement; no new search."""
from pathlib import Path
import sys,json
import numpy as np
import shapely as S
from PIL import Image,ImageDraw,ImageFont
from collision import read,groups,generate,blank,pair
from observer import correspondence
p=Path(sys.argv[1]);d,gs,labels,trace,ref=read(p);last=trace[-1];step=last['step'];active=last['active'];idx=active[0];g=gs[idx];cl=groups(gs);live=[gs[a[0]] for a in cl];other=[h for h in live if not h.equals(g)];opts=generate(d,g,other,step,idx,10);cand=[]
for h in opts:
    b=blank(d,h);e=min(d.eq.distance(h,q) for q in live)
    if min(b)<0 or b[1]<max(0.,ref['blank'][1])-1e-10:continue
    cand.append((e,h))
cand.sort(key=lambda a:a[0],reverse=True)
assert abs(cand[0][0]-last['checks'][0]['eq'])<1e-9
h=cand[0][1];vals=np.array([pair(d,h,q) for q in live]);r=int(vals[:,0].argmin());v=live[r];a,aa=d.obs.descriptor(h);b,bb=d.obs.descriptor(v)
queries=[]
for target,rival,gt,gr in [(aa,bb,h,v),(bb,aa,v,h)]:
    queries.append((correspondence(target.core,rival.core)-correspondence(target.core,target.core),'intact',target.image,gt,gr))
    for name,x,z in [*target.variants,*target.groups]:
        if name=='lost_group':continue
        margin=correspondence(z,rival.core)-correspondence(z,target.core);queries.append((margin,name,x,gt,gr))
margin,name,x,t,rival=min(queries,key=lambda a:a[0]);assert abs(margin-vals[r,0])<1e-9
record={'step':step,'affine_proxy':float(cand[0][0]),'worst_physical':float(margin),'variant':name,'target':S.to_geojson(t),'rival':S.to_geojson(rival),'intact_margin':float(correspondence(d.obs.descriptor(t)[1].core,d.obs.descriptor(rival)[1].core)),'native_pair':float(vals[r,1])};p.with_name('witness.json').write_text(json.dumps(record,indent=2)+'\n');print({k:v for k,v in record.items() if k not in ['target','rival']})
# Render the exact observer rasters, not a reinterpretation of the geometry.
f=ImageFont.truetype('DejaVuSans.ttf',16);f0=ImageFont.truetype('DejaVuSans.ttf',18);w,h=d.c.shape[1],d.c.shape[0];factor=4;im=Image.new('RGB',(3*(w*factor+38)+22,h*factor+100),'#101010');draw=ImageDraw.Draw(im);draw.text((12,10),'Phase135: actual rejected discrimination',fill='white',font=f0)
for i,(title,a) in enumerate([('Target (intact)',d.c.raster(t)),('Rival (intact)',d.c.raster(rival)),('Stress query: '+name,x)]):
    xx=12+i*(w*factor+38);draw.text((xx,42),title,fill='white',font=f);a0=Image.fromarray(np.uint8(np.clip(a,0,1)*255)).resize((w*factor,h*factor),Image.Resampling.BILINEAR);im.paste(Image.merge('RGB',(a0,a0,a0)),(xx,70))
im.save(p.with_name('witness.png'))
