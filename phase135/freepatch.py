"""Arbitrary free-boundary signed patch restoration of the active six-way state."""
import json,sys,time,itertools
from pathlib import Path
import numpy as np
import shapely as S
from shapely.geometry import Polygon,Point
from scipy.ndimage import distance_transform_edt
from scipy.stats import qmc
from direct import Direct,save
from medial import ROOT,Canvas,SetObserver,parts,whiten
sys.path.insert(0,str(ROOT/'phase134'))
from persistence import Persistence
sys.path.insert(0,str(ROOT/'phase132'))
from invariant import Equivalent

def patch_options(d,g,rival,seed,count=48):
    qmcgen=qmc.Halton(24,scramble=True,seed=seed);w=d.c.w;seen=set();out=[];support=d.support_points(g)
    for u in qmcgen.random(count):
        l,t,r,b=d.domain.bounds
        center=np.array([l+(r-l)*u[0],t+(b-t)*u[1]])
        if support is not None and u[2]<.65:
            p,cum=support;center=p[min(len(p)-1,np.searchsorted(cum,u[3]))].copy()
        if u[4]<.25 and not rival.is_empty:
            g0=g.intersection(rival) if u[5]<.5 else rival.difference(g)
            if g0.area>1e-8:
                p=g0.representative_point();center=np.array([p.x,p.y])
        n=3+int(u[6]*8);a=(np.arange(n)+.65*u[7:7+n])*2*np.pi/n+2*np.pi*u[19];rad=(.4+u[20]*4.5)*(.3+1.25*u[7:7+n]);p=center+np.column_stack((np.cos(a)*rad*(.55+u[21]),np.sin(a)*rad*(.65+u[22])))
        # Free polygon knots; no stroke/path semantics. All vertices free and
        # number of vertices adaptive across proposals. Exact Boolean surgery.
        patch=Polygon(p)
        if not patch.is_valid:continue
        opts=[g.union(patch),g.difference(patch)]
        if u[23]<.45:opts.append(g.buffer(.55,quad_segs=8).difference(patch))
        for q in opts:
            q=d.clip(q)
            if q.is_empty or not q.is_valid or q.equals(g) or q.area<2:continue
            k=S.to_wkb(q)
            if k not in seen:seen.add(k);out.append(q)
    return out

def stage(path,operation):
    j=json.loads(path.read_text());gs=[S.from_geojson(g) for g in j['regions']];w=j['width'];out=path.parent;d=Direct(len(gs),w);p=Persistence(72,72);base=p.matrix(gs);i,k=np.unravel_index(base[1].argmin(),base[1].shape);b=d.state(gs);print('base',i,k,float(base[1].min()),b['guards'],b['eq'],flush=True)
    if operation.startswith('propose'):
        trial=[];allcount=0
        for idx in ([int(i)] if operation=='propose_target' else [int(k)] if operation=='propose_rival' else [int(i),int(k)]):
            g=gs[idx];r=gs[k if idx==i else i];d.rng.fast_forward(5+idx)
            opts=patch_options(d,g,r,135100+idx,18)+d.patches(g,10,r)
            for h in opts:
                allcount+=1;v=list(gs);v[idx]=h;z=d.state(v)
                if np.any(z['guards']<b['guards']-1e-10) or z['eq']<b['eq']-1e-10:continue
                trial.append((z['eq'],float(z['guards'][0]),idx,h))
        trial.sort(key=lambda a:(a[0],a[1]),reverse=True);print('options',allcount,'coarse feasible',len(trial),flush=True)
        p0=out/'freepatch_candidates.json';rows=json.loads(p0.read_text()) if p0.exists() else []
        for a,b0,idx,h in trial[:10]:
            try:
                v=list(gs);v[idx]=h;m=p.matrix(v);r=float(m[1].min())
            except (ValueError,AssertionError,S.GEOSException) as e:
                print('persistence failure',str(e)[:100],flush=True);continue
            rows.append({'identity':idx,'region':S.to_geojson(h),'persistence':r,'eq':a,'physical':b0});print('trial',len(rows),idx,r,flush=True)
            (out/'freepatch_candidates.json').write_text(json.dumps(rows,indent=2)+'\n')
        return
    if operation=='verify':
        rows=json.loads((out/'freepatch_candidates.json').read_text());f=Persistence(112,144);c=Canvas(w,scale=4);obs=SetObserver(c,n=64,transforms=False);m=obs.evaluate(gs+[Polygon()]);guards=np.array([m[1,:len(gs)].min(),m[2,:len(gs)].min(),m[3,:len(gs)].min()]);eq=Equivalent();e0=float(eq.matrix([whiten(g) for g in gs]).min());old=float(f.matrix(gs)[1].min());print('fine baseline',old,guards,e0,flush=True)
        for r in sorted(rows,key=lambda x:x['persistence'],reverse=True)[:10]:
            v=list(gs);v[r['identity']]=S.from_geojson(r['region']);m=obs.evaluate(v+[Polygon()]);q=np.array([m[1,:len(gs)].min(),m[2,:len(gs)].min(),m[3,:len(gs)].min()]);e=float(eq.matrix([whiten(g) for g in v]).min())
            if np.any(q<guards-1e-10) or e<e0-1e-10:print('guard fail',r['identity'],q,e,flush=True);continue
            x=float(f.matrix(v)[1].min());print('fine',r['identity'],r['persistence'],x,q,e,flush=True)
            if x>old and r['persistence']>float(base[1].min()):
                result={'width':w,'regions':[S.to_geojson(g) for g in v],'trace':j['trace']+[{'restoration':r,'fine_persistence':x,'fine_guards':q.tolist(),'fine_equivalence':e}]};(out/'restored.json').write_text(json.dumps(result,indent=2)+'\n');break
if __name__=='__main__':stage(Path(sys.argv[1]),sys.argv[2])
