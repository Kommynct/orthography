"""Whole-sequence evidence accounting; engineering diagnostic, not human likelihood."""
from pathlib import Path
import json
import numpy as np
from scipy.optimize import linprog
from boundary import support,similarity,constraints,boundary_distance


def ownership(a,b,rel=True):
    # One complete query and one complete candidate sequence. Evidence has
    # capacity on both sides; no independent per-cell feature reuse.
    s=similarity(a,b,rel);n,m=s.shape;cap=np.r_[a.mass,b.mass]
    r=linprog(-s.ravel(),A_ub=constraints(n,m),b_ub=cap,bounds=(0,None),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if not r.success:raise ValueError(r.message)
    flow=r.x.reshape(n,m);credit=flow*s;used=flow.sum(1);covered=flow.sum(0)
    if np.max(used-a.mass)>1e-8 or np.max(covered-b.mass)>1e-8:raise ValueError('capacity violation')
    # Retain unexplained query evidence and missing expected template evidence
    # separately. Their relative perceptual consequences remain uncalibrated.
    return dict(flow=flow,credit=credit,query_unmatched=max(0.,float(a.mass.sum()-used.sum())),template_unmatched=max(0.,float(b.mass.sum()-covered.sum())),query_unexplained=max(0.,float(a.mass.sum()-credit.sum())),template_missing=max(0.,float(b.mass.sum()-credit.sum())))


def compare(query,template,scale,cell_width,height=24):
    a,am=support(query,scale,height);b,bm=support(template,scale,height)
    if not a or not b:return {'query_unexplained':am,'template_missing':bm,'query_unmatched':am,'template_unmatched':bm,'cross_cell_credit':0.,'total_credit':0.}
    rows=[];cells=template.shape[1]/scale/cell_width;assert cells==int(cells)
    # Cell labels summarize transport, not oracle query ownership. A support
    # crossing a boundary can contain more than one identity's mass.
    for u,v in zip(a,b):
        q=ownership(u,v);i=np.clip(np.floor(u.pos[:,0]*height/cell_width+cells/2),0,cells-1);j=np.clip(np.floor(v.pos[:,0]*height/cell_width+cells/2),0,cells-1)
        c=q['credit'];rows.append({**{k:x for k,x in q.items() if k not in ('flow','credit')},'cross_cell_credit':float(c[i[:,None]!=j[None,:]].sum()),'total_credit':float(c.sum())})
    return {k:float(np.mean([r[k] for r in rows])) for k in rows[0]}


def controls():
    from geometry_controls import Canvas
    from shapely.geometry import Point
    import shapely as S
    from shapely.affinity import translate
    out={}
    # Fresh diagnostic sequence, not glyph candidates or synthesis seeds.
    for scale in (2,4):
        w=14;c=Canvas(3*w,24,scale);central=Point(20,10).buffer(3.2,quad_segs=40);part=Point(25.8,17.2).buffer(1.8,quad_segs=40);left=S.box(4,5,7,20);right=S.box(32,4,35,20).union(S.box(31,10,39,12));a=left.union(central).union(part).union(right);b=left.union(central).union(right);ta=c.raster(a);tb=c.raster(b);rows=[]
        for dx in (0.,1.,2.5,4.):
            query=c.raster(b.union(translate(part,xoff=dx)));r1=compare(query,ta,scale,w);r2=compare(query,tb,scale,w);sl=slice(w*scale,2*w*scale);u=support(query[:,sl],scale);v=support(ta[:,sl],scale);z=support(tb[:,sl],scale);crop=boundary_distance(u,z)-boundary_distance(u,v)
            rows.append({'dx':dx,'crop_margin':crop.tolist(),'joint_margin':r2['query_unexplained']+r2['template_missing']-r1['query_unexplained']-r1['template_missing'],'target':r1,'rival':r2})
        out[str(scale)]=rows
    Path(__file__).with_name('sequence_controls.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out),flush=True)
if __name__=='__main__':controls()
