import json,sys,hashlib,subprocess
from pathlib import Path
import numpy as np
import torch as T
from scipy.ndimage import affine_transform
from shapely.geometry import LinearRing,Polygon
from solve import *
import outline58 as O

def curvecheck(g):
    rings=[];bad=[]
    for i,c in enumerate(g):
        t=np.linspace(0,1,33)[:-1];u=1-t;pts=np.concatenate([u[:,None]**3*q[0]+3*u[:,None]**2*t[:,None]*q[1]+3*u[:,None]*t[:,None]**2*q[2]+t[:,None]**3*q[3] for q in (O.edge(c,k) for k in range(len(c)))]);r=LinearRing(pts);rings.append(r)
        if not r.is_simple or not Polygon(r).is_valid or Polygon(r).area==0:bad.append(i)
    crossings=[(i,j) for i in range(len(rings)) for j in range(i) if rings[i].intersects(rings[j])];return {'invalid_contours':bad,'boundary_intersections':crossings}
def shape_eval(a,A,P0):
    z=T.tensor(a);A=T.tensor(float(A));P0=T.tensor(float(P0));f=structural(z,A,P0);masks=core_masks(z);out={}
    for name,b in [('upright',z),('dominant',z*masks),('half_satellites',z*(.5+.5*masks)),('mirror_x',z.flip(-1)),('mirror_y',z.flip(-2)),('blur',F.avg_pool2d(z[:,None],5,1,2)[:,0]),('translate',T.roll(z,2,dims=-1))]:
        sim=structural(b,A,P0)@f.T;own=sim.diag();sim.fill_diagonal_(-float('inf'));rival,ix=sim.max(1);margin=own-rival;out[name]={'wrong':int((margin<0).sum()),'min':float(margin.min()),'q10':float(T.quantile(margin,.1)),'worst':[(CH[i],CH[int(ix[i])],float(margin[i])) for i in T.argsort(margin)[:5]]}
    return out

def optical(a):
    result={}
    for s in (1.2,2.5):
        op=C.Optics(a,s);m=op.stress();tri=np.triu_indices(36,1);sym=np.minimum(m,m.T);v=sym[:36,:36][tri];ix=np.argsort(v)[:10];result[str(s)]={'min':float(v.min()),'q10':float(np.quantile(v,.1)),'median':float(np.median(v)),'worst_blank':float(sym[36,:36].min()),'closest':[(CH[tri[0][i]]+CH[tri[1][i]],float(v[i])) for i in ix],'parity':op.parity()}
    return result

def main():
    out={};sets=corpus(89);paths=[R/'89004'/'alphabet89.json',R/'89005'/'alphabet89.json',R/'89007'/'alphabet89.json',ROOT/'orthography_phase83'/'alphabet83004.json',ROOT/'orthography_phase88'/'alphabet88006.json'];ref,_=reference(sets,24,18)
    for p in paths:
        j=json.loads(p.read_text());A,P0=j['layout'];g=[[np.asarray(c) for c in j['mapping'][k]] for k in CH];w,h=round(A),round(P0);a=np.stack([O.raster(q,w,h,ss=6) for q in g]);b=np.stack([O.raster(q,54,78,ss=3) for q in g]);z=T.tensor(np.stack([O.raster(q,20,26,ss=8) for q in g]));m,l,_,_=evaluate(z,T.tensor(float(A)),T.tensor(float(P0)),sets,1);res={'layout':[A,P0],'optical':optical(a),'shape':shape_eval(b,A,P0),'common_grid_min':[float(v.min()) for v in m],'dev_losses':l.tolist(),'curve_checks':{c:curvecheck(q) for c,q in zip(CH,g)}};out[p.parent.name]=res;print(p.parent.name,res['shape']['dominant'],flush=True)
    for n in P.NAMES:
        path=subprocess.check_output(['fc-match','-f','%{file}',n],text=True);family=subprocess.check_output(['fc-match','-f','%{family}',n],text=True);assert n in family; a=P.control(n,29);w=a.shape[-1];b=F.interpolate(T.tensor(a)[:,None],size=(78,54),mode='bilinear',align_corners=False)[:,0].numpy();z=F.interpolate(T.tensor(a)[:,None],size=(26,20),mode='bilinear',align_corners=False)[:,0];m,l,_,_=evaluate(z,T.tensor(float(w)),T.tensor(29.),sets,1);out[n]={'layout':[w,29],'font':{'family':family,'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest()},'optical':optical(a),'shape':shape_eval(b,w,29),'common_grid_min':[float(v.min()) for v in m],'dev_losses':l.tolist()};print(n,out[n]['shape']['dominant'],flush=True)
    # All-pair near-copy controls: tiny perturbation is not an exact collision;
    # report continuous distances independently rather than silently pass it.
    j=json.loads(paths[0].read_text());g=[[np.asarray(c) for c in j['mapping'][k]] for k in CH];a=np.stack([O.raster(q,32,60,ss=4) for q in g]);pert=[]
    for i,q in enumerate(g):
        q=[c.copy() for c in q];q[0][0,1,0]+=.0005;pert.append(O.raster(q,32,60,ss=4))
    p=np.stack(pert);out['tiny_contour_perturbation']={'max_mae':float(np.mean(abs(p-a),axis=(1,2)).max()),'unchanged_at_sampling':int(np.sum(np.all(p==a,axis=(1,2)))),'note':'Exact gate cannot reject distinct rasters solely from tiny differences; compare continuous margins.'}
    (R/'comparison.json').write_text(json.dumps(out,indent=2));
if __name__=='__main__':main()
