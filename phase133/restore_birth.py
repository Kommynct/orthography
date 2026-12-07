"""Finite feasibility restoration inside unaccepted joint birth transaction."""
import json,sys
from pathlib import Path
import numpy as np
import shapely as S
from construct import Design,spectral,encode,save
from observer import parts
from scipy.ndimage import distance_transform_edt,gaussian_filter


def birth_geometry(d,r):
    y,x=np.meshgrid((np.arange(d.c.shape[0])+.5)/d.c.shape[0]*2-1,(np.arange(d.c.shape[1])+.5)/d.c.shape[1]*2-1,indexing='ij')
    bar=2.2*(x**8+y**8)
    return [d.c.region(z-bar-r['threshold']) for z in spectral(d.c,d.n,r['mode'],r['phase'])]


def group_violation(a):return min(0.,a['guards'][3],a['guards'][6])

def restore(d,gs,a,maxsteps=5):
    trace=[];n=d.n
    for step in range(maxsteps):
        if min(a['guards'])>0:return gs,a,trace
        before=group_violation(a);active=set()
        for k in ['coarse','fine']:
            for family in ['structure','group']:
                v=a[k][family]
                if v['worst']<=0:active.update(i for i in v['pair'] if i<n)
        if not active:break
        shortlist=[];trials=[]
        for i in sorted(active):
            g=gs[i];opts=[]
            # Retain each region alternative, no largest-component selection.
            opts.extend((p,'retain_region') for p in parts(g))
            opts.extend((g.difference(p),'cut_component') for p in parts(g))
            for r in (.45,.8,1.3,1.9,2.5):
                opts.extend([(g.buffer(r).buffer(-r).intersection(d.c.domain),'close'),(g.buffer(-r).buffer(r).intersection(d.c.domain),'open'),(g.buffer(r*.6).intersection(d.c.domain),'grow'),(g.buffer(-r*.4),'shrink')])
            for r in (.6,1.2):
                for p in parts(g.buffer(-r)):opts.append((g.intersection(p.buffer(r+.6)),'retain_core'))
            a0=d.c.raster(g);ins=gaussian_filter(distance_transform_edt(a0>.5)/d.c.scale,.6*d.c.scale)
            for frac in (.5,.7,.85):
                try:p=d.c.region(ins-ins.max()*frac)
                except ValueError:continue
                opts.extend((g.difference(v),'interior_cut') for v in parts(p))
            seen=set()
            for q,k in opts:
                z=list(gs);z[i]=q
                if not d.valid(z) or q.equals(g):continue
                key=S.to_wkb(q)
                if key in seen:continue
                seen.add(key)
                try:p,_=d.event(z)
                except ValueError:continue
                if min(p)<=0:continue
                # First screen against actual coarse physical group and native rows.
                m=d.phys.evaluate([*z,d.blank]);v=min(float(m[3,:n].min()),0.)
                r={'identity':i,'kind':k,'coarse_event':list(p),'coarse_group':v};trials.append(r)
                if v>=before-1e-10 and float(m[1:3,:n].min())>0:shortlist.append((v,p,z,r))
        shortlist.sort(key=lambda t:(t[0],t[1]),reverse=True);best=None
        for v,p,z,r in shortlist[:14]:
            try:b=d.assess(z)
            except ValueError as e:r['failure']=str(e);continue
            r['verified']=b
            if b is None or min(b['guards'][j] for j in [0,1,2,4,5])<=0:continue
            violation=group_violation(b)
            feasible=min(b['guards'])>0
            if not feasible and violation<=before+1e-10:continue
            key=(feasible,violation,tuple(b['merit']))
            if best is None or key>best[0]:best=(key,z,b,r)
        if best is None:trace.append({'accepted_provisional':False,'trials':trials});break
        _,gs,a,r=best;trace.append({'accepted_provisional':True,'selected':r,'trials':trials});print('restoration',step,'group',before,'->',group_violation(a),'event',a['merit'][0],r['identity'],r['kind'],flush=True)
    return gs,a,trace


def main(out,width):
    src=json.loads((out/f'birth_{width}.json').read_text());candidates=sorted([r for r in src['trials'] if r.get('verified')],key=lambda r:(group_violation(r['verified']),r['verified']['merit']),reverse=True)
    records=[];best=None
    for j,r in enumerate(candidates):
        d=Design(src['count'],width);g=birth_geometry(d,r);a=r['verified'];g,a,t=restore(d,g,a);record={'source':r,'after':a,'trace':t,'regions':encode(g),'accepted':bool(min(a['guards'])>0 and min(a['merit'])>0)};records.append(record);save(out/f'restored_birth_{width}.json',{'width':width,'count':src['count'],'records':records});print('restored',width,j,record['accepted'],a['merit'][0],min(a['guards']),flush=True)
        if record['accepted'] and (best is None or tuple(a['merit'])>tuple(best['after']['merit'])):best=record
    if best:save(out/f'birth_restored_{width}.json',{'width':width,'count':src['count'],'accepted':True,'result':best['after'],'regions':best['regions'],'selected':{'original':best['source'],'restoration':best['trace']}})
if __name__=='__main__':main(Path(sys.argv[1]),int(sys.argv[2]))
