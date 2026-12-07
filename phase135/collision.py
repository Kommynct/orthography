"""Collision-directed joint region restoration; duplicate slots remain provisional.
All 36 slots are present in every transaction. No completed-shape bank or historical seeds.
"""
from pathlib import Path
import sys,json,itertools,argparse
import numpy as np
import shapely as S
from shapely.geometry import Polygon,Point
from shapely.affinity import scale as scale_geom
from scipy.stats import qmc
from direct import Direct
from freepatch import patch_options
from full import free_region,mapping,digit_key
from medial import Canvas,parts,SetObserver,ROOT
from controls import font

N=36

def groups(gs):
    out={}
    for i,g in enumerate(gs):out.setdefault(S.to_wkb(g),[]).append(i)
    return list(out.values())

def save(path,d,gs,labels,trace,ref):
    t=path.with_suffix('.tmp');t.write_text(json.dumps({'width':d.c.w,'regions':[S.to_geojson(g) for g in gs],'labels':labels,'trace':trace,'ref':ref},indent=2)+'\n');t.replace(path)

def pair(d,g,h):
    a,aa=d.obs.descriptor(g);b,bb=d.obs.descriptor(h);p=d.obs.pair(a,b,aa,bb);q=d.obs.pair(b,a,bb,aa);e=d.eq.distance(g,h)
    return min(p[1],p[3],q[1],q[3]),min(p[2],q[2]),e

def blank(d,g):
    a,aa=d.obs.descriptor(g);b,bb=d.obs.descriptor(d.empty);p=d.obs.pair(a,b,aa,bb);return float(min(p[1],p[3])),float(p[2])

def reference(d):
    f=font(d.c,'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf');v=np.array([blank(d,g) for g in f]);return {'blank':v.min(0).tolist(),'rows':v.tolist()}

def init(out,w):
    d=Direct(N,w);ref=reference(d);base=[d.empty]*N;g0=d.state(base);opts=[]
    # Common finite restoration directions; all identities remain identical.
    # The broad positive regions are numerical support, not assigned glyphs.
    for a in (.7,1.4,2.1):
        for b in (1.3,2.6,3.9):
            q=S.box(a,b,w-a,24-b);opts.extend([q,q.buffer(-1.2).buffer(1.2,quad_segs=16)])
    opts+=d.patches(d.empty,16)
    cand=[]
    for h in opts:
        q=d.clip(h)
        if q.is_empty or not q.is_valid:continue
        p,n=blank(d,q);cand.append((n,p,q))
    n,p,h=max(cand,key=lambda z:(z[0],z[1]));gs=[h]*N;z=d.state(gs);r={'operation':'joint common positive support from empty','live':z['live'],'unique':1,'blank':[p,n],'width':w,'empty_live':g0['live'],'physical':z['guards'].tolist(),'trial_count':len(cand),'no_individual_shape_acceptance':True};save(out/f'common_{w}.json',d,gs,list(range(N)),[r],ref);print(w,'common',p,n,'font blank',ref['blank'],flush=True)

def choose(out):
    a=[json.loads(p.read_text()) for p in sorted(out.glob('common_*.json'))];r=max(a,key=lambda v:(v['trace'][0]['blank'][1],v['trace'][0]['blank'][0],-v['width']));(out/'design.json').write_text(json.dumps(r,indent=2)+'\n');print('selected common support',r['width'],flush=True)

def read(path):
    j=json.loads(path.read_text());d=Direct(N,j['width']);gs=[S.from_geojson(g) for g in j['regions']];return d,gs,j['labels'],j['trace'],j['ref']

def generate(d,g,others,step,idx,count):
    # Generate continuous region directions at each active collision. Include
    # compound sign changes and fresh free regions as whole-region transactions.
    d.rng.fast_forward(step*83+idx+1)
    rival=min(others,key=lambda h:d.eq.distance(g,h),default=None)
    out=d.patches(g,count,rival)+patch_options(d,g,rival if rival is not None else g,135850+step*71+idx,max(6,count//2))
    # Additional signed free-boundary surgery from active support, including
    # broad removals that are not limited to local thickness perturbations.
    gen=qmc.Halton(34,scramble=True,seed=135930+step*11+idx)
    for u in gen.random(max(6,count//2)):
        a=free_region(u[:17],d.c.w);b=free_region(u[17:],d.c.w)
        opts=[g.difference(a),g.difference(a).difference(b),g.union(a).difference(b),a.union(g.intersection(b)),a.difference(b)]
        for q in opts:
            h=d.clip(q)
            if h.is_valid and not h.is_empty and h.area>2 and not h.equals(g):out.append(h)
    out+=d.patches(d.empty,max(4,count//3))
    seen=set();res=[]
    for h in out:
        k=S.to_wkb(h)
        if k not in seen:seen.add(k);res.append(h)
    return res

def split(out,count=14):
    path=out/'design.json';d,gs,labels,trace,ref=read(path);cl=groups(gs);k=len(cl);step=len(trace)-1
    if k==N:print('all unique');return
    # All actual competing geometries constrain every split. Largest collision
    # class is active; both halves remain in the same 36-slot state.
    active=max(cl,key=lambda a:(len(a),-a[0]));idx=active[0];g=gs[idx];live=[gs[a[0]] for a in cl];other=[h for h in live if not h.equals(g)];base=d.state(gs)
    opts=generate(d,g,other,step,idx,count);candidates=[];checks=[]
    # Rank by the actual minimum invariant gap to every live group, then
    # verify physical/ownership/native margins. No individual shape score.
    for h in opts:
        try:
            b=blank(d,h);e=min(d.eq.distance(h,q) for q in live)
        except (ValueError,AssertionError,S.GEOSException):continue
        # Actual conventional blank floor where positive, never a proxy area quota.
        if min(b)<0 or b[1]<max(0.,ref['blank'][1])-1e-10:continue
        candidates.append((float(e),b,h))
    candidates.sort(key=lambda a:a[0],reverse=True);accepted=None
    for e,b,h in candidates[:32]:
        try:
            vals=np.array([pair(d,h,q) for q in live]);p,n,eq=vals.min(0);checks.append({'eq':float(eq),'physical':float(p),'native':float(n)})
        except (ValueError,AssertionError,S.GEOSException):continue
        if p<=0 or n<=0:continue
        # Split a real collision class, not add a selected completed glyph to a bank.
        # All 36 remain live and exactly scored. Balanced split improves the
        # largest set of zero pair constraints; later edits may alter any slot.
        subset=active[:max(1,len(active)//2)];q=list(gs)
        for i in subset:q[i]=h
        z=d.state(q)
        if min(z['guards'])<-1e-9:continue
        # Fine verification of new distinct pairs only; existing groups retained.
        fine=SetObserver(Canvas(d.c.w,scale=4),n=48,transforms=False);aa,A0=fine.descriptor(h);bb,B0=fine.descriptor(Polygon());bv=fine.pair(aa,bb,A0,B0)
        if min(bv[1],bv[2],bv[3])<=0:continue
        fs=[]
        for o in live:
            bb,B0=fine.descriptor(o);a=fine.pair(aa,bb,A0,B0);b0=fine.pair(bb,aa,B0,A0);fs.append(min(a[1],a[2],a[3],b0[1],b0[2],b0[3]))
        if min(fs)<=0:continue
        accepted=(q,z,subset,float(eq),float(p),float(n),float(min(fs)));break
    if accepted is None:
        trace.append({'step':step,'active':active,'changed':None,'unique':k,'trials':len(opts),'screened':len(candidates),'checks':checks});save(path,d,gs,labels,trace,ref);print('stalled',step,k,len(opts),len(candidates),len(checks),flush=True);return
    q,z,sub,e,p,n,fine=accepted;labels=mapping(z,labels);unique=len(groups(q));trace.append({'step':step,'active':active,'changed':sub,'unique':unique,'trials':len(opts),'screened':len(candidates),'checks':checks,'new_pair_eq':e,'new_physical':p,'new_native':n,'fine_new_pair':fine,'digit':list(digit_key(z,labels)[:3])});save(path,d,q,labels,trace,ref);print('split',step,'unique',unique,'group',len(active),'eq',round(e,5),'physical',round(p,5),'fine',round(fine,5),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('stage',choices=['init','choose','split']);p.add_argument('--width',type=int,default=14);p.add_argument('--count',type=int,default=14);p.add_argument('--steps',type=int,default=1);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    if a.stage=='init':init(a.out,a.width)
    elif a.stage=='choose':choose(a.out)
    else:
        for _ in range(a.steps):split(a.out,a.count)
if __name__=='__main__':main()
