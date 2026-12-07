"""Shared-knot free cubic control and complete-set minimax trust transaction.
Finite derivatives of exact scores, not a human-calibrated reader model.
"""
import json,sys,itertools
from pathlib import Path
import numpy as np
import shapely as S
from scipy.optimize import linprog
from construct import Design
from multires import VerifiedDesign
from observer import Canvas,SetObserver,summarize,sequence,parts
from invariant import Equivalent
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase130'))
from verify import fit,geom,topology,line

class SharedKnots:
    def __init__(self,curves):
        self.layout=[];p=[]
        for part in curves:
            rings=[]
            for ring in part:
                idx=[]
                for i,c in enumerate(ring):
                    assert np.array_equal(c[3],ring[(i+1)%len(ring)][0])
                    idx.append(len(p));p.extend(c[:3])
                rings.append(idx)
            self.layout.append(rings)
        self.x=np.array(p,float)
    def curves(self,x):
        return [[ [np.vstack((x[k:k+3],x[r[(j+1)%len(r)]])) for j,k in enumerate(r)] for r in part] for part in self.layout]
    def directions(self,x):
        # Select a long segment on the active boundary; both independent handles
        # and shared knots remain free throughout the parameterization.
        c=max(((np.linalg.norm(x[r[(j+1)%len(r)]]-x[k]),k,r[(j+1)%len(r)]) for p in self.layout for r in p for j,k in enumerate(r)),key=lambda t:t[0]);_,k,l=c
        t=x[l]-x[k];t/=np.linalg.norm(t);n=np.array([t[1],-t[0]])
        out=[]
        for i in (k,k+1,k+2):
            d=np.zeros_like(x);d[i]=n;out.append(d)
        return out

def run(out,coarse_replay=False):
    j=json.loads((out/'design.json').read_text());gs=[S.from_geojson(g) for g in j['regions']];w=j['width'];d=(Design if coarse_replay else VerifiedDesign)(len(gs),w);n=len(gs);guard=np.array(j['trace'][0]['after']['guards']);base,now,_=d.measure(gs)
    assert len(guard)==len(now) and np.all(now>=guard-1e-10) and min(now)>0, "restore multiresolution feasibility before curve motion"
    params=None;fitted=None;attempts=[]
    for tol in (.08,.04,.02,.01,.005,0.):
        if tol:
            P=[SharedKnots(fit(g,tol)) for g in gs]
        else:
            def exact(g):
                return [[[line(a,b) for a,b in zip(q,np.roll(q,-1,axis=0))] for q in [np.asarray(r.coords)[:-1] for r in (p.exterior,*p.interiors)]] for p in parts(S.orient_polygons(g))]
            P=[SharedKnots(exact(g)) for g in gs]
        Q=[geom(p.curves(p.x),.002) for p in P];fine=[geom(p.curves(p.x),.0005) for p in P]
        if not d.valid(Q) or not d.valid(fine) or any(topology(a)!=topology(b) or topology(b)!=topology(c) for a,b,c in zip(gs,Q,fine)):continue
        v,b,_=d.measure(fine);attempts.append({'tol':tol,'worst':float(v[0]),'guard':b.tolist(),'fit_delta':max(a.symmetric_difference(c).area for a,c in zip(gs,fine))})
        if np.all(b>=guard-1e-10) and v[0]>=base[0]-(.002 if coarse_replay else 1e-10):params=P;fitted=fine;break
    result={'fit_attempts':attempts,'original':d.record(gs),'curve_accepted':False}
    if params is None:
        result['reason']='fit failed exact guard/score check';(out/'curves_result.json').write_text(json.dumps(result,indent=2)+'\n');return
    x=[p.x.copy() for p in params];tops=[topology(g) for g in fitted];pairs=list(itertools.combinations(range(n),2));active=np.argsort(d.equiv.matrix(fitted).min(1))[:2];directions=[]
    for i in active:
        for v in params[i].directions(x[i]):directions.append((int(i),v))
    def score(q):
        m=d.o.evaluate(q+[d.empty]);inv=d.equiv.matrix(q);pr=np.array([-inv[i,j] for i,j in pairs]);gg=np.r_[-np.minimum(m[1,:n],m[3,:n]).min(1),-m[2,:n].min(1)]
        if not coarse_replay:
            f=d.fine.evaluate(q+[d.empty]);gg=np.r_[gg,-np.minimum(f[1,:n],f[3,:n]).min(1),-f[2,:n].min(1)]
        return pr,gg
    def render(a):
        z=[t.copy() for t in x]
        for coef,(i,v) in zip(a,directions):z[i]+=coef*v
        q=[geom(p.curves(v),.0005) for p,v in zip(params,z)]
        if not d.valid(q) or any(topology(g)!=t for g,t in zip(q,tops)):return None,None
        return q,z
    p,g=score(fitted);b=-np.repeat(guard,n);eps=.035;cols=[];G=[];used=[];derivative_attempts=[]
    for k in range(len(directions)):
        v=np.zeros(len(directions));v[k]=eps;qp,_=render(v);qm,_=render(-v)
        if qp is None and qm is None:derivative_attempts.append([k,'both invalid']);continue
        if qp is not None and qm is not None:
            pp,gp=score(qp);pm,gm=score(qm);cols.append((pp-pm)/(2*eps));G.append((gp-gm)/(2*eps));derivative_attempts.append([k,'central'])
        elif qp is not None:
            pp,gp=score(qp);cols.append((pp-p)/eps);G.append((gp-g)/eps);derivative_attempts.append([k,'forward'])
        else:
            pm,gm=score(qm);cols.append((p-pm)/eps);G.append((g-gm)/eps);derivative_attempts.append([k,'backward'])
        used.append(k)
    result['fit']=d.record(fitted);result['fit_segments']=sum(len(r) for z in params for part in z.layout for r in part);result['active']=active.tolist();result['derivative_attempts']=derivative_attempts;result['transactions']=[];best=None
    if cols:
        J=np.array(cols).T;K=np.array(G).T;m=len(used)
        for radius in (.3,.15,.075):
            A=np.r_[np.column_stack((J,-np.ones(len(p)))),np.column_stack((K,np.zeros(len(g))))]
            res=linprog(np.r_[np.zeros(m),1.],A_ub=A,b_ub=np.r_[-p,b-g],bounds=[(-radius,radius)]*m+[(None,None)],method='highs')
            row={'radius':radius,'lp_status':int(res.status)};result['transactions'].append(row)
            if not res.success:continue
            a=np.zeros(len(directions));a[used]=res.x[:-1];q,z=render(a)
            if q is None:row['reason']='invalid geometry';continue
            pp,gg=score(q);actual=float(p.max()-pp.max());pred=float(p.max()-(p+J@res.x[:-1]).max());row.update(predicted=pred,actual=actual,guards_ok=bool(np.all(gg<=b+1e-10)))
            if pred>0 and actual>0 and actual/pred>=.1 and np.all(gg<=b+1e-10):best=q,z,a;break
    final=fitted
    if best:
        final,z,a=best;result['curve_accepted']=True;result['motion_norm']=float(np.linalg.norm(a));result['handle_moves']=[{'identity':directions[k][0],'parameter':int(np.where(np.any(directions[k][1]!=0,axis=1))[0][0]),'amount':float(v)} for k,v in enumerate(a) if abs(v)>1e-10];x=z
    else:result['reason']='no exact feasible improvement in bounded local subspace'
    result['final']=d.record(final)
    result['curves']=[[[[seg.tolist() for seg in ring] for ring in part] for part in param.curves(v)] for param,v in zip(params,x)]
    result['fine']={}
    for name,q in [('polygon',gs),('curves',final)]:
        c=Canvas(w,scale=4);m=SetObserver(c,n=64).evaluate(q+[d.empty]);result['fine'][name]={'families':summarize(m,n),'invariant':float(Equivalent().matrix(q).min()),'sequences':sequence(q+[d.empty],Canvas(w,scale=2))}
    (out/'curves_result.json').write_text(json.dumps(result,indent=2)+'\n');print('curve accepted',result['curve_accepted'],'fit',result['fit']['merit'][0],'final',result['final']['merit'][0], 'segments',result['fit_segments'], 'trials',result['transactions'],flush=True);print('fine',result['fine'],flush=True)

if __name__=='__main__':run(Path(sys.argv[1]),'--coarse-replay' in sys.argv[2:])
