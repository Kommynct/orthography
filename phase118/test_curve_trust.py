"""Frozen geometry-only fixtures. No alphabet identities, no seed reuse."""
import json
import math
import platform
import time
from pathlib import Path
import numpy as np
import scipy
import shapely as S
from curve_trust import Problem,Native,MultiNative,HOLD,C


def ellipse(cx,cy,rx,ry,angle=0.,reverse=False):
    # Four standard free cubics approximate the ellipse. Diagnostic only.
    k=4*(math.sqrt(2)-1)/3
    m=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]])
    p=np.array([[1.,0.],[1.,k],[k,1.],[0.,1.]])
    rot=np.array([[0.,-1.],[1.,0.]])
    out=[]
    for _ in range(4):
        c=(p*np.array([rx,ry]))@m.T+[cx,cy]
        out.append((True,c));p=p@rot.T
    # Ensure exact shared endpoints and hole orientation.
    if reverse:out=[(b,c[::-1].copy()) for b,c in out[::-1]]
    for i,(_,c) in enumerate(out):c[3]=out[(i+1)%len(out)][1][0]
    return out


def mixed(knot,handles):
    out=[]
    for i,(a,b) in enumerate(zip(knot,knot[1:]+knot[:1])):
        h=handles[i];a,b=np.array(a,float),np.array(b,float)
        out.append((True,np.vstack((a,np.array(h),b))) if h is not None else (False,C.line_controls(a,b)))
    return out


def fixtures():
    # Initial and target programs specified separately. Only target coverage
    # reaches Problem. These are geometry fixtures, never proposed glyphs.
    initial=[
      [[ellipse(6.6,10.4,3.8,6.7,.12)]],
      [[ellipse(6.8,11.2,4.8,8.0,-.08),ellipse(6.9,10.7,2.4,4.3,.1,True)]],
      [[mixed([(2.2,5.2),(10.8,6.0),(9.6,17.1),(3.1,15.5)],[[(4.2,2.8),(8.3,4.5)],None,[(8.0,19.1),(4.8,17.4)],None])]],
      [[ellipse(5.3,8.0,3.1,4.2,.38)],[ellipse(9.2,16.8,1.6,2.1,-.22)]]
    ]
    target=[
      [[ellipse(7.1,10.8,4.25,6.25,-.23)]],
      [[ellipse(7.05,10.9,4.45,8.35,.12),ellipse(7.3,11.5,2.65,4.0,-.18,True)]],
      [[mixed([(2.6,4.9),(10.5,6.7),(10.2,16.6),(2.7,15.9)],[[(4.6,1.9),(8.0,5.1)],None,[(8.4,19.5),(4.4,17.0)],None])]],
      [[ellipse(5.7,7.6,3.35,4.0,-.17)],[ellipse(8.6,16.5,1.8,1.9,.45)]]
    ]
    return initial,target


def main():
    t=time.monotonic();initial,target=fixtures();w,h=14,22
    train=Native(w,h);hold=MultiNative(w,h,HOLD)
    # Independent finer target tessellation; no target controls are supplied.
    target=[C.region(c,.0003125) for c in target]
    assert all(g.is_valid for g in target)
    p=Problem(initial,[train.render(g) for g in target],[hold.render(g) for g in target],w,h)
    lin=p.linearize(p.x);rng=np.random.default_rng(118001);reference=p.render(p.x);errors=[];fresh_errors=[]
    for _ in range(8):
        d=rng.normal(size=p.x.size);d/=np.linalg.norm(d);eps=1e-5
        a=p.frozen_value(p.x+eps*d,reference);b=p.frozen_value(p.x-eps*d,reference)
        c=p.evaluate(p.x+eps*d);e=p.evaluate(p.x-eps*d)
        for ka,va,kb,vb,ja in ((a.primary,b.primary,c.primary,e.primary,lin.primary_jac),(a.guards,b.guards,c.guards,e.guards,lin.guard_jac)):
            for key in ka:
                g=float(ja[key]@d);errors.append(abs(g-(ka[key]-va[key])/(2*eps)));fresh_errors.append(abs(g-(kb[key]-vb[key])/(2*eps)))
    assert max(errors)<1e-6,max(errors)
    first=p.advance(p.x,.25);full=p.advance(p.x,.25,full=True)
    assert abs(first.trace['predicted_gain']-full.trace['predicted_gain'])<1e-7
    # Explicit invalid region trial with a displaced shared knot.
    bad=p.x.copy();bad[0]=-2
    try:p.evaluate(bad)
    except ValueError as e:invalid=str(e)
    else:raise AssertionError('invalid trial accepted')
    entire=p.run(8);half=p.run(4);replay=p.run(4,json.loads(json.dumps(half)))
    assert entire==replay
    x=np.asarray(entire['x']);end=p.evaluate(x);start=p.evaluate(p.x)
    assert max(end.primary.values())<=max(start.primary.values())
    assert all(end.guards[k]<=p.ceiling[k] for k in p.ceiling)
    accepted=sum(r['accepted'] for r in entire['trace'])
    shapes=p.render(x);fine=[{'topology':C.topology(q),'source_target_iou':q.intersection(g).area/q.union(g).area,'tessellation_symdiff':q.symmetric_difference(f).area,'max_coverage_difference':float(np.max(np.abs(train.render(q)-train.render(f)))),'path':C.path_data(c)} for (c,_,q,f),g in zip(shapes,target)]
    report={'versions':{'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'shapely':S.__version__},'seed':118001,'fixture_signature':p.signature,'variables':p.x.size,'target_topologies':[C.topology(g) for g in target],'initial':{'primary':start.primary,'guards':start.guards},'final':{'primary':end.primary,'guards':end.guards},'max_frozen_derivative_error':max(errors),'max_fresh_derivative_error':max(fresh_errors),'invalid_trial':invalid,'first_exchange':{'accepted':first.accepted,'reason':first.reason,**first.trace},'first_full':{'accepted':full.accepted,'reason':full.reason,**full.trace},'accepted':accepted,'restart_equal':entire==replay,'checkpoint':entire,'shapes':shapes and fine,'seconds':time.monotonic()-t}
    out=Path(__file__).with_name('curve-trust-evidence.json');out.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('checkpoint','shapes')},indent=2))

if __name__=='__main__':main()
