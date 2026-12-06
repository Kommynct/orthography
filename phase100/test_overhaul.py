"""Regression tests only; no 36-identity alphabet synthesis."""
import copy,json
from pathlib import Path
import numpy as np
import torch as T
from joint_graph import GraphBatch,propose,residuals
from gate import compare,assess_model,delivered_gate,Policy,geometry_raster
import family,context,observer

def policy(n):
    return Policy(tuple([.9]*5),tuple([n*.9]*5),tuple({3:.8} for _ in range(5)),{(s,m):(.01,.02) for s in (1.2,2.5) for m in ('global','center')},(.8,.6,.3,.1),4.,.01)

def main():
    T.set_num_threads(1);result={}
    # 36-way coordinated change: all isolated moves violate a constraint;
    # all simultaneous moves repair every violation. Acceptance is atomic.
    def fixture(x):
        return {f'p/{i}/{j}':(.3 if x[i]!=x[j] else (-.1 if x[i] else .1)) for i in range(36) for j in range(i)}
    x=np.zeros(36,int);old=fixture(x);reject=0
    for i in range(36):
        z=x.copy();z[i]=1;reject+=not compare(old,fixture(z))['accepted']
    assert reject==36 and compare(old,fixture(np.ones(36,int)))['accepted'];result['atomic_36_way']={'isolated_rejected':reject,'joint_accepted':True}
    assert not compare({'a':.3,'b':-.1},{'a':-.9,'b':.01})['accepted'];assert not compare({'a':.3,'b':.1},{'a':.01,'b':.11})['accepted'];result['compensating_regression_rejected']=True
    w=np.zeros((9,9));w[:6,:6]=.7;np.fill_diagonal(w,0);assert w.max()<.8 and abs(family.scan(w,(2,6))[6][0]-.7)<1e-12;result['family_below_pair_cap_detected']=True
    # Four arbitrary graph variables for tests, not alphabet output.
    m=GraphBatch(4,4,seed=7);assert all(x.is_empty for x in m.native()[0]);result['empty_native_initialization']=True
    before=m.xy.detach().clone();r=propose(m,steps=4);assert np.isfinite(r).all();changed=(m.xy.detach()-before).abs().sum((1,2));assert (changed>0).all();result['joint_gradient_updates']=int((changed>0).sum())
    # Finite differences on the actual differentiable raster.
    v=m.xy;direction=T.randn_like(v);direction/=direction.norm();out=m.raster().square().mean();ad=float((T.autograd.grad(out,v)[0]*direction).sum());eps=1e-5
    with T.no_grad():
        v.add_(direction*eps);p=float(m.raster().square().mean());v.add_(-2*eps*direction);q=float(m.raster().square().mean());v.add_(direction*eps)
    fd=(p-q)/(2*eps);assert abs(ad-fd)<1e-7,(ad,fd);result['gradient_check']={'analytic':ad,'finite_difference':fd,'error':abs(ad-fd)}
    # Synthetic closed graph, fill it and then independently deactivate its
    # strokes. A solid region no longer requires a ring primitive.
    with T.no_grad():
        m.edge[0]=T.tensor([5.,-5.,5.,5.,-5.,5.],dtype=T.float64);m.xy[0]=T.tensor([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]],dtype=T.float64);m.bend[0].zero_();m.smooth[0].fill_(-5.)
    assert m.discover_cycles()==1
    with T.no_grad():m.fill[0].fill_(5.);m.edge[0].fill_(-5.)
    sh,pr=m.native();assert sh[0].area>0 and not pr[0]['edges'] and len(pr[0]['faces'])==1
    assert m.raster(hard=True)[0].max()>.5;grown=m.grow(15);sh2,_=grown.native();assert sh[0].symmetric_difference(sh2[0]).area<1e-9;result['standalone_filled_region_and_growth']=True
    # Smooth chain with shared tangent axis, opposite outward directions.
    with T.no_grad():
        m.edge[1].fill_(-5.);m.edge[1,0]=5.;m.edge[1,3]=5.;m.xy[1]=T.tensor([[-1.,0.],[0.,0.],[1.,.2],[0.,1.]],dtype=T.float64);m.angle[1,1]=0.;m.smooth[1].fill_(-5.);m.smooth[1,1]=5.
    _,p=m.native();a=np.array(p[1]['edges'][0]['cubic']);b=np.array(p[1]['edges'][1]['cubic']);u=a[-1]-a[-2];v=b[1]-b[0];err=abs(u[0]*v[1]-u[1]*v[0]);assert err<1e-10 and u@v>0;result['shared_tangent_error']=float(err)
    with T.no_grad():
        m.xy[1,2,0]=-1.2
    try:m.native();raise AssertionError('cusp accepted')
    except ValueError as e:assert 'cusp' in str(e)
    result['smooth_cusp_rejected']=True
    # The exact gate runs on small independently constructed native shapes.
    with T.no_grad():
        m.xy[1,2,0]=1.;m.edge[2:,0]=5.
    a=assess_model(m,policy(4));assert len(a['residuals'])>0 and not a['release_qualified'];assert all(np.isfinite(x) for x in a['residuals'].values());result['native_gate_constraints']=len(a['residuals'])
    q=a['raster'].copy();q[1]=q[0]
    try:delivered_gate(a['raster'],q,policy(4));raise AssertionError('copy accepted')
    except ValueError as e:assert 'copy' in str(e)
    result['export_duplicate_rejected']=True;result['context_bruteforce_parity']=context.parity()
    (Path(__file__).parent/'regression_results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
