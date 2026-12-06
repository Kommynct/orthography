"""Numerical and coupled-solver regression for Phase97's clipped risk tail."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase97'))
import combined as C
import combined_junction as J
from solver_compact import solve


def old_risk(d,refs):
    r=[]
    for a,b in zip(d,refs):
        v=np.interp(a,b,np.linspace(0,1,len(b)))
        beyond=np.maximum(a-b[-1],0)/max(b[-1]-b[0],1e-6)
        r.append(np.where(np.isfinite(a),np.exp(-(v+beyond)/.2),0))
    return np.max(r,axis=0)


def main():
    refs=J.references();i,j=np.triu_indices(36,1);ch='abcdefghijklmnopqrstuvwxyz0123456789'
    report={'version':C.RISK_VERSION,'channels':{},'checkpoints':{},'solver':{},'controls':{}}
    for name,b in zip(J.CHANNELS,refs):
        m=b[0];x=np.linspace(0,m,1001);y=C.channel_risk(x,b)
        assert m>0 and np.all(np.diff(y)<0) and y[0]==2 and y[-1]==1
        entire=np.linspace(0,b[-1]*2,10001);assert np.all(np.diff(C.channel_risk(entire,b))<0)
        assert C.channel_risk(np.nan,b)==0 and C.channel_risk(np.inf,b)==0
        for t in (m,b[-1]):
            y=C.channel_risk(np.array([t-1e-10,t,t+1e-10]),b)
            assert np.max(np.abs(np.diff(y)))<1e-5
        report['channels'][name]={'minimum':float(m),'tail_monotonic_steps':1000,'full_domain_monotonic_steps':10000}
    for b in ([0,0,.2,.5],[.1,.1,.1,.3],[.1,.1],[0,0],[.1]):
        b=np.array(b);x=np.linspace(-1e-9,1,1001);y=C.channel_risk(x,b);assert np.all(np.isfinite(y)) and np.all(np.diff(y)<0)
    assert C.channel_risk(0.,[1e-9,1.])==2.
    assert C.risk(np.array([[np.nan],[.025]]),[np.array([.05,.2]),np.array([.05,.2])])[0]==1.5
    for b in ([],[1,0],[np.nan]):
        try:C.channel_risk(0,b)
        except ValueError:pass
        else:raise AssertionError('invalid reference accepted')
    for k in ('97001','97002','97003'):
        d=np.load(ROOT/'phase97'/k/'native_structural.npz')['d'];ref=refs[:len(d)]
        before=old_risk(d,ref)[i,j];after=C.risk(d,ref)[i,j];s=before==1
        assert np.all(after[s]>1) and len(np.unique(after[s]))==s.sum()
        # Improve every below-minimum channel for each real saturated pair,
        # staying below the control minimum. No change to unrelated channels.
        tail=d[:,i[s],j[s]].copy()
        for c,b in enumerate(ref):
            mask=np.isfinite(tail[c])&(tail[c]<b[0]);tail[c,mask]=(tail[c,mask]+b[0])/2
        improved=C.risk(tail,ref);assert np.all(improved<after[s]) and np.all(improved>1)
        rows=[{'pair':ch[a]+ch[b],'old':float(o),'new':float(n),'after_half_tail_improvement':float(v)} for a,b,o,n,v in zip(i[s],j[s],before[s],after[s],improved)]
        report['checkpoints'][k]={'previously_saturated':int(s.sum()),'distinct_tail_costs':len(np.unique(after[s])),'improvements_detected':int((improved<after[s]).sum()),'old_worst':float(before.max()),'new_worst':float(after.max()),'pairs':rows}
    for k in C.FONTS:
        d=np.concatenate([np.load(ROOT/'phase96'/f'matrix_{k}.npz')['d'],np.load(ROOT/'phase97'/f'latent_{k}.npz')['d'],np.load(ROOT/'phase97'/f'junctions_{k}.npz')['d']]);o=old_risk(d,refs)[i,j];n=C.risk(d,refs)[i,j];t=np.exp(-.5)
        report['controls'][k]={'old_flags':int((o>t).sum()),'new_flags':int((n>t).sum()),'max_absolute_cost_change':float(np.max(np.abs(o-n)))}
        assert np.array_equal(o>t,n>t)
    # Real solver, not merely an isolated transform: every mixed choice is
    # worse, and the all-new alphabet is strictly better in the raw tail.
    n=36;owner=np.repeat(np.arange(n),2);base=np.arange(0,2*n,2);b=refs[0];m=b[0];d=np.zeros((2*n,2*n))
    for a in range(n):
        for c in range(a):
            d[2*a:2*a+2,2*c:2*c+2]=d[2*c:2*c+2,2*a:2*a+2]=m*np.array([[.25,.10],[.10,.50]])
    old=old_risk(d[None],[b]);new=C.risk(d[None],[b]);np.fill_diagonal(old,0);np.fill_diagonal(new,0);opt=np.ones((2,2*n,2*n));ctx=np.zeros_like(d)
    p,o=solve(old,opt,ctx,owner,base,seconds=10,gap=0.);q,r=solve(new,opt,ctx,owner,base,seconds=10,gap=0.)
    assert not o['accepted'] and np.array_equal(p,base)
    assert r['accepted'] and np.array_equal(q,base+1)
    report['solver']={'legacy':o,'fixed':r}
    (ROOT/'phase98'/'tail_regression.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:{x:y for x,y in v.items() if x!='pairs'} for k,v in report['checkpoints'].items()},indent=2))
    print('36-way coupled rewrite: old accepted',o['changed'],'new accepted',r['changed'])

if __name__=='__main__':main()
