"""Noncompensatory atomic acceptance for direct graph transactions.
Policies require explicit experimental thresholds; a release gate additionally
requires independent delivered-outline and lexical checks. No default pass.
"""
from dataclasses import dataclass
import numpy as np
from shapely import contains_xy
import observer as O
import family as F
import context as C

@dataclass(frozen=True)
class Policy:
    pair_caps: tuple
    load_caps: tuple
    cluster_caps: tuple
    optical_floors: dict # (sigma,mode) -> (pair floor, blank floor)
    peak_floors: tuple
    area_floor: float
    export_tolerance: float
    def __post_init__(self):
        n=len(O.CHANNELS)
        if len(self.pair_caps)!=n or len(self.load_caps)!=n or len(self.cluster_caps)!=n or len(self.peak_floors)!=len(O.SCALES):raise ValueError('invalid policy dimension')
        if any(not np.isfinite(x) or x<=0 for x in (*self.pair_caps,*self.load_caps,*self.peak_floors,self.area_floor,self.export_tolerance)):raise ValueError('invalid positive thresholds')
        if set(self.optical_floors)!={(s,m) for s in (1.2,2.5) for m in ('global','center')}:raise ValueError('missing optical floor')
        if any(len(p)!=2 or not np.isfinite(p).all() or min(p)<=0 for p in self.optical_floors.values()):raise ValueError('invalid optical thresholds')
        if any(not c or any(k<2 or not np.isfinite(v) or v<=0 for k,v in c.items()) for c in self.cluster_caps):raise ValueError('invalid cluster threshold')

def compare(before,after,tol=1e-8):
    """Constraints are stable named signed residuals, <=0 means feasible.
    No feasible constraint can become violated; no existing violation can
    increase. This conservative rule may stall and is not global optimality.
    """
    if before.keys()!=after.keys():raise ValueError('constraint set changed')
    regress=[];better=[]
    for k,a in before.items():
        b=after[k]
        if not np.isfinite(a) or not np.isfinite(b):raise ValueError('nonfinite residual')
        if max(b,0)>max(a,0)+tol:regress.append(k)
        if b<a-tol:better.append(k)
    return {'accepted':bool(not regress and better),'regressed':regress,'improved':better,'feasible':all(x<=tol for x in after.values())}

def geometry_raster(shapes,cell,scale=2,ss=4):
    w,h=map(lambda x:round(x*scale),cell);step=scale*ss
    y,x=np.meshgrid((np.arange(h*ss)+.5)/step,(np.arange(w*ss)+.5)/step,indexing='ij');out=[]
    for p in shapes:
        if not p.is_valid or p.is_empty:raise ValueError('empty or invalid native glyph')
        if min(p.bounds[:2])<0 or p.bounds[2]>cell[0] or p.bounds[3]>cell[1]:raise ValueError('ink outside cell')
        out.append(contains_xy(p,x,y).reshape(h,ss,w,ss).mean((1,3)))
    return np.stack(out)

def assess(a,policy):
    a=np.asarray(a,float);n=len(a);I,J=np.triu_indices(n,1)
    if len({x.tobytes() for x in a})<n or not np.isfinite(a).all():raise ValueError('exact copy or invalid raster')
    f=[O.describe(x) for x in a];s,available=O.matrices(f);res={};witness={}
    if not available[0,I,J].all():raise ValueError('missing whole-shape evidence')
    # An optional motif channel with no shared feature is not a proof of
    # separation. No cross-channel sum/reward for absence; all constraints
    # remain independently enforced.
    for c,name in enumerate(O.CHANNELS):
        for i,j in zip(I,J):res[f'pair/{name}/{i}/{j}']=float(s[c,i,j]/policy.pair_caps[c]-1)
        for i in range(n):res[f'load/{name}/{i}']=float((s[c,i]**4).sum()/policy.load_caps[c]-1)
        for k,(v,ids) in F.scan(s[c],tuple(policy.cluster_caps[c])).items():
            key=f'cluster/{name}/{k}';res[key]=v/policy.cluster_caps[c][k]-1;witness[key]=ids
    for i,z in enumerate(f):
        for j,(p,t) in enumerate(zip(z['peak'],policy.peak_floors)):res[f'visibility/{i}/{j}']=float(1-p/t)
        res[f'area/{i}']=float(1-a[i].sum()/4/policy.area_floor)
    raw=a.reshape(n,a.shape[1]//2,2,a.shape[2]//2,2).mean((2,4))
    for sigma in (1.2,2.5):
        for mode,(d,w) in C.audit(raw,sigma).items():
            pf,bf=policy.optical_floors[sigma,mode]
            for i,j in zip(I,J):
                key=f'optical/{sigma}/{mode}/{i}/{j}';res[key]=float(1-d[i,j]/pf);witness[key]=w[i,j].tolist()
            for i in range(n):
                key=f'blank/{sigma}/{mode}/{i}';res[key]=float(1-d[i,n]/bf);witness[key]=w[i,n].tolist()
    return res,witness

def assess_model(model,policy):
    """Recheck hardened actual geometry, not the optimizer relaxation."""
    g,programs=model.native();a=geometry_raster(g,model.cell)
    residual,witness=assess(a,policy)
    return {'residuals':residual,'witnesses':witness,'programs':programs,'raster':a,'feasible':all(x<=1e-8 for x in residual.values()),'release_qualified':False}

def delivered_gate(native,exported,policy):
    """Actual cubic export must undergo same tests, plus independent export
    topology/intersection/lexical audits (not performed by this function)."""
    if native.shape!=exported.shape:raise ValueError('layout mismatch')
    old,_=assess(native,policy);new,witness=assess(exported,policy)
    change=float(np.max(np.mean(abs(native-exported),axis=(1,2))))
    return {'coverage_error':change,'coverage_pass':change<=policy.export_tolerance,'transaction':compare(old,new),'feasible':all(x<=1e-8 for x in new.values()) and change<=policy.export_tolerance,'release_qualified':False,'witnesses':witness}
