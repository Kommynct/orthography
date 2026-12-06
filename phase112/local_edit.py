"""Exact local boundary moves and compensated discrete topology transactions."""
import numpy as np
import shapely as S
from shapely.geometry import Polygon,MultiPolygon
from signed_region import polygonal,rings_of


def local_step(n,g,target):
    loss=n.loss(g,target)
    if g.is_empty:return g,loss,{'gradient_norm':0.,'blocks':[]}
    rings=rings_of(g);weight=2*(n.render(g)-target)
    grad=[[n.gradient(r,weight) for r in part] for part in rings]
    flat=np.concatenate([v.ravel() for part in grad for v in part]);norm=float(np.linalg.norm(flat))
    all_blocks=[]
    for pi,part in enumerate(grad):
        for ri,v in enumerate(part):
            # A hierarchy of contiguous vertex intervals, not geometric families.
            pending=[(0,len(v))]
            while pending:
                a,b=pending.pop();score=float(np.linalg.norm(v[a:b]));all_blocks.append((score,pi,ri,a,b))
                if b-a>4:
                    m=(a+b)//2;pending.extend(((a,m),(m,b)))
    blocks=[None]+sorted(all_blocks,key=lambda z:(-z[0],z[1:]))[:8]
    best,bestloss=g,loss;logs=[]
    for block in blocks:
        if block is None: selected=grad;label='global'
        else:
            _,pi,ri,a,b=block;selected=[[np.zeros_like(v) for v in part] for part in grad];selected[pi][ri][a:b]=grad[pi][ri][a:b];label=[pi,ri,a,b]
        scale=max(float(np.linalg.norm(v,axis=1).max()) for part in selected for v in part)
        row={'block':label,'valid':0,'invalid':0,'delta':0.}
        if scale==0:logs.append(row);continue
        for j in range(8):
            step=.5/(scale*2**j)
            parts=[Polygon(p[0]-step*d[0],[r-step*v for r,v in zip(p[1:],d[1:])]) for p,d in zip(rings,selected)]
            q=MultiPolygon(parts) if len(parts)>1 else parts[0]
            if not q.is_valid or q.is_empty:
                row['invalid']+=1;continue
            q=polygonal(q.intersection(n.domain));row['valid']+=1
            value=n.loss(q,target)
            if value<loss-1e-12:
                row['delta']=value-loss
                if value<bestloss-1e-12:best,bestloss=q,value
                break
        logs.append(row)
    return best,bestloss,{'gradient_norm':norm,'blocks':logs}


def topology_proposals(g):
    for i,p in enumerate(S.get_parts(g)):
        if p.is_empty:continue
        yield f'delete-{i}',polygonal(g.difference(p))
        for j,h in enumerate(p.interiors):yield f'fill-{i}-{j}',polygonal(g.union(Polygon(h)))


def compensated(n,g,target,steps=4):
    loss=n.loss(g,target);best,bestloss=g,loss;rows=[]
    for kind,q in topology_proposals(g):
        start=n.loss(q,target);trace=[];value=start
        for _ in range(steps):
            r,new,log=local_step(n,q,target);trace.append({'loss':new,**log})
            if new>=value-1e-12:break
            q,value=r,new
        row={'kind':kind,'initial_loss':start,'final_loss':value,'delta':value-loss,'trace':trace,'output_wkt':q.wkt}
        if q.is_valid and value<bestloss-1e-12:best,bestloss=q,value
        rows.append(row)
    return best,bestloss,rows
