"""Compact independent render shards, identical finite conditions to the development oracle.

Only verification is partitioned. All shards use the same ordered native geometry,
configuration and source fingerprint. Missing, stale or unresolved shards cannot
certify feasibility. This does not add production acceptance conditions.
"""
from dataclasses import asdict
from itertools import product,combinations
from hashlib import sha256
import json
import numpy as np
from shapely import affinity as A
import shapely as S
from native_conditions import SCALES,SIGMAS,CONTEXT_SIGMAS,OFFSETS,FRACTION,EPS,cover,position,condition_keys,contexts,coefficients,nearest
from contour_solver import native_transform
from structural_admission import compare as structural
from thin_feature import stressed
from interior_topology import topology
from optical_exchange import select_cuts
from checkpoint_io import fingerprint
from pathlib import Path

PLAN=tuple(product(SCALES,range(len(OFFSETS))))


def identity(p,c):
    h=sha256(json.dumps(asdict(c),sort_keys=True,separators=(',',':')).encode());h.update(json.dumps(fingerprint(),sort_keys=True,separators=(',',':')).encode());h.update(Path(__file__).read_bytes())
    for q in p:
        b=S.to_wkb(q,byte_order=1);h.update(len(b).to_bytes(8,'little'));h.update(b)
    return h.hexdigest()


def geometry(p,c):
    if len(p)!=c.identities:raise ValueError('wrong identity count')
    res={};cuts=[];struct=[];cell=S.box(0,0,c.width,c.height);d=[];meta=[]
    for i,q in enumerate(p):
        valid=q.is_valid and not q.is_empty and q.area>0 and q.geom_type in ('Polygon','MultiPolygon');res.update({f'valid/{i}':0. if valid else 1.,f'area-low/{i}':c.area_low-q.area,f'area-high/{i}':q.area-c.area_high,f'cell/{i}':q.difference(cell).area if valid else None,f'contact/{i}':float(bool(topology(q)['contacts'])) if valid else None});a,b=stressed(q) if valid else (None,None);d.append(a);meta.append(b)
    for i,j in combinations(range(len(p)),2):
        key=f'structure/{i}/{j}';res[key]=None
        if d[i] is None or d[j] is None:continue
        z=structural(d[i],d[j],max_boxes=c.max_boxes);res[key]=0. if z['status']=='separated' else 1. if z['status']=='near' else None;struct.append({'i':i,'j':j,'result':z})
        for t in z['comparisons']:
            q=t['certificate'];m=q.get('matrix')
            if q['status']!='absent' and m is not None:
                a=next(x for x in d[i] if x.label==t['states'][0]);b=next(x for x in d[j] if x.label==t['states'][1]);cuts.append({'i':i,'j':j,'matrix':native_transform(a,b,m),'states':t['states'],'status':q['status']})
    return {'identity':identity(p,c),'residuals':res,'cuts':cuts,'structural':struct,'visible_states':meta}


def render(p,c,scale,k,workers=1):
    if (scale,k) not in PLAN or len(p)!=c.identities:raise ValueError('invalid render shard')
    n=len(p);offset=OFFSETS[k];cell=(c.width+16,c.height+16);pad=[A.translate(x,8,8) for x in p];a=cover(pad,cell,scale,offset);v=[coefficients(a,s*scale) for s in SIGMAS];lo=np.zeros((2,n,n));hi=lo.copy();at=np.zeros((2,n,n,2));cells=np.zeros(n,dtype=np.int64)
    for i in range(n):
        r=[j for j in range(n) if j!=i];coef=np.concatenate([q[i]-q[r] for q in v]);l,u,x,count=position(pad[i],cell,coef,FRACTION*a[i].sum(),scale,offset,limit=c.position_boxes);lo[:,i,r]=l.reshape(2,-1);hi[:,i,r]=u.reshape(2,-1);at[:,i,r]=x.reshape(2,-1,2);cells[i]=count
    raw=cover(p,(c.width,c.height),scale,offset);offsets=tuple((y*scale,x*scale) for y,x in contexts.OFFSETS);cd=np.zeros((2,2,n+1,n+1));cw=np.zeros((2,2,n+1,n+1,4),dtype=np.int64);td=[];tr=[];dd=[];dr=[]
    for s,sig in enumerate(CONTEXT_SIGMAS):
        z=contexts.audit(raw,sig*scale,offsets=offsets)
        for m,mode in enumerate(('global','center')):
            cd[s,m],cw[s,m]=z[mode];np.fill_diagonal(cd[s,m],0.)
        base=contexts.basis(raw,sig*scale,offsets=((0.,0.),))[0];seq=nearest(base,workers);td.append(seq['distance']);tr.append(seq['rival'])
        if n==36:
            digit=nearest(base[:,26:36],workers);dd.append(digit['distance']);dr.append(digit['rival'])
    return {'identity':identity(p,c),'scale':scale,'offset':k,'lower':lo,'upper':hi,'position':at,'cells':cells,'context':cd,'context_witness':cw,'trigram':np.array(td),'trigram_rival':np.array(tr),'digits':np.array(dd),'digits_rival':np.array(dr,dtype=np.int64)}


def rows(z,c):
    n=c.identities;s,k=z['scale'],z['offset'];shapes={'lower':(2,n,n),'upper':(2,n,n),'position':(2,n,n,2),'cells':(n,),'context':(2,2,n+1,n+1),'context_witness':(2,2,n+1,n+1,4),'trigram':(2,(n+1)**3,2),'trigram_rival':(2,(n+1)**3,2),'digits':(2,1000,2) if n==36 else (0,),'digits_rival':(2,1000,2) if n==36 else (0,)}
    for key,shape in shapes.items():
        if z[key].shape!=shape or not np.isfinite(z[key]).all():raise ValueError('invalid shard array '+key)
    if np.any(z['lower']>z['upper']+1e-8):raise ValueError('invalid position interval')
    for l,sig in enumerate(SIGMAS):
        for i,j in product(range(n),repeat=2):
            if i==j:continue
            key=f'position/{s}/{k}/{sig}/{i}/{j}';lo=float(z['lower'][l,i,j]);hi=float(z['upper'][l,i,j]);v=EPS-lo if lo>EPS or hi<=EPS else None;yield key,v,{'key':key,'lower':lo,'upper':hi,'position':z['position'][l,i,j].tolist(),'cells':int(z['cells'][i])}
    for l,sig in enumerate(CONTEXT_SIGMAS):
        for m,mode in enumerate(('global','center')):
            for i,j in product(range(n+1),repeat=2):
                if i==j:continue
                key=f'context/{s}/{k}/{sig}/{mode}/{i}/{j}';d=float(z['context'][l,m,i,j]);w=z['context_witness'][l,m,i,j];
                if d<0 or np.any(w<0) or np.any(w[:2]>n) or np.any(w[2:]>=len(contexts.OFFSETS)):raise ValueError('invalid context witness')
                yield key,EPS-d,{'key':key,'distance':d,'witness':w.tolist()}
        for kind in ('trigram','digits') if n==36 else ('trigram',):
            count=len(z[kind][l]);base=10 if kind=='digits' else n+1
            for i,j in product(range(count),range(2)):
                d=float(z[kind][l,i,j]);r=int(z[kind+'_rival'][l,i,j]);h=sum(x!=y for x,y in zip(np.unravel_index(i,(base,)*3),np.unravel_index(r,(base,)*3))) if 0<=r<count else -1
                if d<0 or h<j+1:raise ValueError('invalid sequence witness')
                key=f'{kind}/{s}/{k}/{sig}/{i}/{j}';yield key,EPS-d,{'key':key,'distance':d,'rival':r}


def finalize(g,shards,p,c):
    h=identity(p,c);seen=set();expected=5*c.identities+c.identities*(c.identities-1)//2
    if g['identity']!=h or len(g['residuals'])!=expected:raise ValueError('geometry mismatch')
    keys={f'{k}/{i}' for i in range(c.identities) for k in ('valid','area-low','area-high','cell','contact')}|{f'structure/{i}/{j}' for i,j in combinations(range(c.identities),2)}
    if set(g['residuals'])!=keys:raise ValueError('incomplete geometry residuals')
    bad=sum(v is None or not np.isfinite(v) or v>0 for v in g['residuals'].values());unknown=sum(v is None for v in g['residuals'].values());count=expected;cuts=[]
    for z in shards:
        k=(z['scale'],z['offset'])
        if z['identity']!=h or k not in PLAN or k in seen:raise ValueError('stale or duplicate render shard')
        seen.add(k);local={};ev=[]
        for key,v,e in rows(z,c):
            count+=1
            if v is None or not np.isfinite(v) or v>0:bad+=1;local[key]=v;ev.append(e)
            if v is None:unknown+=1
        cuts+=select_cuts(local,ev)
        cuts=select_cuts({e['key']:1. for e in cuts},cuts)
    complete=seen==set(PLAN)
    # Domain sizes, not an allocated million-entry key set.
    n=c.identities;total=expected+len(PLAN)*(2*n*(n-1)+4*(n+1)*n+4*(n+1)**3+(4000 if n==36 else 0))
    if complete and count!=total:raise ValueError('condition count mismatch')
    return {'identity':h,'complete':complete,'conditions':count,'expected':total,'violations':bad,'unknown':unknown,'feasible':complete and bad==0,'cuts':g['cuts'],'optical_cuts':cuts,'scope':'compact finite development oracle, not production acceptance'}
