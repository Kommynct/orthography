"""Native enclosing-loop correspondence with one coherent transform for attachments.

Medial loop proposals are obtained from actual polygon holes. Under a single
cyclic Procrustes fit, compare the ring-supported ink and the complement. This
is a deterministic common-template hypothesis, not a Bayesian likelihood.
"""
import sys,itertools,json
from pathlib import Path
import numpy as np
import shapely as S
from shapely.ops import polygonize
from shapely.affinity import translate
from coherent import canonical,apply,evidence,inverse
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'phase107'),str(ROOT/'phase106')]
from native_graph import graph
N=32


def describe(shape,spacing=.012):
    p,_=canonical(shape);parts=list(p.geoms) if p.geom_type=='MultiPolygon' else [p];loops=[];missing=0;count=0
    for part in parts:
        pts,g,info=graph(part,spacing,filter_ridges=False);pts+=np.array(part.bounds).reshape(2,2).mean(0)
        h=[S.Polygon(r) for r in part.interiors];count+=len(h)
        coo=g.tocoo();faces=list(polygonize([S.LineString(pts[[i,j]]) for i,j in zip(coo.row,coo.col) if i<j]));candidates=[]
        for face in faces:
            ids=[i for i,q in enumerate(h) if face.covers(q) or q.difference(face).area<=1e-9]
            if len(ids)!=1 or len(face.interiors):continue
            c=S.get_coordinates(face.exterior);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))];length=t[-1]
            if length<=0:continue
            sample=lambda n:np.stack([np.interp(np.arange(n)*length/n,t,c[:,k]) for k in range(2)],1)
            q=sample(N);xy=sample(max(N,int(np.ceil(length/(spacing/2)))));points=S.points(xy);r=S.distance(points,part.boundary);ink=S.union_all(S.buffer(points,r,quad_segs=12)).intersection(part)
            if ink.area<=0:continue
            candidates.append({'hole':ids[0],'xy':q,'ink':ink,'radius':float(np.sqrt(face.area/np.pi)),'fraction':float(ink.area/p.area)})
        unique=[x for x in candidates if sum(y['hole']==x['hole'] for y in candidates)==1]
        missing+=len(h)-len(unique);loops.extend(unique)
    return {'shape':p,'loops':loops,'holes':count,'missing':missing}


def transforms(a,b,k=6):
    # All sampled cyclic orderings, both path directions and reflection choices.
    x=a[:,0]+1j*a[:,1];y=b[:,0]+1j*b[:,1];xc=x-x.mean();den=np.sum(abs(xc)**2)
    if den<=0:raise ValueError('degenerate cycle')
    fits=[]
    for r in (1,-1):
        yy=y if r==1 else -np.conj(y);m=yy.mean();yc=yy-m;ss=np.sum(abs(yc)**2)
        if ss<=0:raise ValueError('degenerate cycle')
        for reverse in (False,True):
            q=yc[::-1] if reverse else yc
            for shift in range(len(q)):
                z=np.roll(q,shift);u=np.vdot(z,xc)/ss;s=abs(u)
                if s<=1e-8:continue
                e=float(np.sqrt(np.sum(abs(xc-u*z)**2)/den));t=x.mean()-u*m
                fits.append((e,np.array([np.angle(u),s,r,t.real,t.imag])))
    fits.sort(key=lambda x:x[0]);return fits[:k]


def matched(a,b,i,j,t,err):
    A,B=a['shape'],apply(b['shape'],t);x,y=a['loops'][i],b['loops'][j];u,v=x['ink'],apply(y['ink'],t)
    # Tolerance in shared loop-scale units; not a whole-glyph magnification reward.
    radius=.1*np.sqrt(x['radius']*y['radius']*t[1]);shared=u.intersection(v).area
    exact=[shared/A.area,shared/B.area]
    tol=[u.intersection(v.buffer(radius,quad_segs=12)).area/A.area,v.intersection(u.buffer(radius,quad_segs=12)).area/B.area]
    ar,br=A.difference(u),B.difference(v);inter=ar.intersection(br).area
    whole=A.intersection(B).area
    return {'loop_exact':float(min(exact)),'loop_near':float(min(tol)),'loop_support':float(min(u.area/A.area,v.area/B.area)),'loop_pair_error':float(err),'ring_fractions':[u.area/A.area,v.area/B.area],'ring_unexplained':[max(0.,u.area/A.area-tol[0]),max(0.,v.area/B.area-tol[1])], 'attachment_unmatched':[max(0.,ar.area-inter)/A.area,max(0.,br.area-inter)/B.area], 'whole_dice':float(2*whole/(A.area+B.area)),'whole_unmatched':[1-whole/A.area,1-whole/B.area], 'partition_error':float(max(abs(A.area-u.area-ar.area),abs(B.area-v.area-br.area))),'transform':t.tolist(),'loops':[i,j]}


def compare(a,b):
    if not a['loops'] or not b['loops']:return None
    hypotheses=[]
    for i,x in enumerate(a['loops']):
        for j,y in enumerate(b['loops']):
            for err,t in transforms(x['xy'],y['xy']):hypotheses.append(matched(a,b,i,j,t,err))
            for err,t in transforms(y['xy'],x['xy']):hypotheses.append(matched(a,b,i,j,inverse(t),err))
    # The winning witness must actually explain ink in both glyphs. Preserve
    # correspondence error and the unmatched attachments at that same witness.
    return max(hypotheses,key=lambda x:(x['loop_near'],x['loop_exact'],x['whole_dice']))
