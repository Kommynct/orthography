"""Scenario-exchange coupled restoration for the existing four-glyph fixture.

Local models may rank proposals, never authorize them. Each working or eligible
state requires the complete unchanged finite-condition matrix.
"""
import argparse,json,sys,time
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
ROOT=Path(__file__).resolve().parents[1];DEST=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'phase106'))
from envelope import Evaluator,PROTOCOL,T,TOL,allowed,measure,summary,coverage,area_coverage
from restore_joint import live_blocks,atomic_npz,fingerprint


def mixture(current,probes):
    # Convex combination of measured simultaneous secants. No extrapolation.
    c=np.asarray(current).ravel();P=np.asarray(probes).reshape(len(probes),-1);D=(P-c).T;k=len(P);m=len(c)
    a=np.vstack((np.c_[D,-np.ones(m)],np.r_[np.ones(k),0.]));b=np.r_[-c,1.]
    lp=linprog(np.r_[np.zeros(k),1.],A_ub=a,b_ub=b,bounds=[(0,None)]*(k+1),method='highs')
    if not lp.success:raise ValueError('minimax mixture failed')
    ceiling=max(0.,float(lp.x[-1]))+1e-9
    # Secondary objective on all positive constraint/condition residuals.
    second=linprog(np.r_[np.zeros(k),np.ones(m)],A_ub=np.vstack((np.c_[D,np.zeros((m,m))],np.c_[D,-np.eye(m)],np.r_[np.ones(k),np.zeros(m)])),b_ub=np.r_[ceiling-c,-c,1.],bounds=[(0,None)]*(k+m),method='highs')
    w=(second.x if second.success else lp.x)[:k];return w,{'predicted_max':float(np.maximum(c+D@w,0).max()),'predicted_positive_sum':float(np.maximum(c+D@w,0).sum()),'second_stage':bool(second.success)}


def improves(a,b):
    x,y=measure(a),measure(b)
    return y[0]<x[0]-TOL or (y[0]<=x[0]+TOL and y[1]<x[1]-TOL)


class Scenarios:
    def __init__(self,e):self.e=e;self.cache={};self.count=0
    def one(self,x,index):
        key=(x.tobytes(),int(index))
        if key in self.cache:return self.cache[key]
        n=self.e.native;n.assign(x)
        try:
            shapes,_=n.m.native()
            if any(s.is_empty or not s.is_valid or min(s.bounds[:2])<0 or s.bounds[2]>n.m.cell[0] or s.bounds[3]>n.m.cell[1] for s in shapes):return None
            kind,samples,offset=PROTOCOL[index];r=area_coverage(shapes,n.m.cell,offset) if kind=='polygon_area' else coverage(shapes,n.m.cell,samples,offset);d=n.assess_raster(r)[0]
        except ValueError:return None
        if tuple(d)!=self.e.keys:raise ValueError('scenario residual keys changed')
        values=np.array([d[k] for k in self.e.keys]);self.count+=1
        if not np.isfinite(values).all():raise ValueError('nonfinite scenario')
        self.cache[key]=values;return values
    def subset(self,x,ids):
        rows=[self.one(x,i) for i in ids];return None if any(r is None for r in rows) else np.stack(rows)


def run(dest,seed=108,radius=.24,directions=5,rounds=2):
    dest.mkdir(parents=True,exist_ok=True);old=np.load(ROOT/'phase107/native/checkpoint.npz',allow_pickle=False);e=Evaluator();e.keys=tuple(old['keys']);sc=Scenarios(e);baseline=old['baseline'];initial=old['initial'];x=old['working'].copy();current=old['current'].copy();eligible=baseline.copy();ev=initial.copy();committed=False;trace=[];rng=np.random.default_rng(seed)
    fp=fingerprint(e.native);fp['source']['phase108/scenario_solver.py']=sha256(Path(__file__).read_bytes()).hexdigest();fp['source']['phase106/envelope.py']=sha256((ROOT/'phase106/envelope.py').read_bytes()).hexdigest()
    def save():
        meta={'source_fingerprint':fp,'seed':seed,'radius':radius,'directions':directions,'rng':rng.bit_generator.state,'trace':trace,'has_eligible':committed,'scenario_evaluations':sc.count,'full_conditions':e.conditions_evaluated,'source_checkpoint_sha256':sha256((ROOT/'phase107/native/checkpoint.npz').read_bytes()).hexdigest()}
        atomic_npz(dest/'checkpoint.npz',baseline=baseline,initial=initial,working=x,current=current,eligible=eligible,eligible_values=ev,keys=np.array(e.keys),protocol=np.array(json.dumps(PROTOCOL)),meta=np.array(json.dumps(meta)))
        (dest/'report.json').write_text(json.dumps({'baseline':summary(initial,e.keys),'working':summary(current,e.keys),'eligible':summary(ev,e.keys) if committed else None,'trace':trace,'scenario_evaluations':sc.count,'full_conditions':e.conditions_evaluated,'qualified':False},indent=2)+'\n')
    save()
    for round_id in range(rounds):
        live=live_blocks(e.native,x);idx=np.flatnonzero(np.any(live,axis=0));dirs=[]
        for _ in range(directions):
            d=np.zeros_like(x)
            # Each identity has a live, nonzero geometry direction.
            for mask in live:
                d[mask]=rng.normal(size=mask.sum());d[mask]/=np.linalg.norm(d[mask])
            d/=np.linalg.norm(d);dirs.extend((d,-d))
        deltas=radius*np.stack(dirs);points=x+deltas
        positive=np.flatnonzero(current.max(0)>TOL);active=set(current[:,positive].argmax(0).tolist());active.add(int(np.maximum(current,0).max(1).argmax()));active=sorted(active)
        checked=set();accepted=False
        for exchange in range(3):
            start=sc.subset(x,active)
            if start is None or not np.array_equal(start,current[active]):raise ValueError('working subset does not replay')
            rows=[sc.subset(p,active) for p in points];ids=[i for i,r in enumerate(rows) if r is not None]
            if not ids:break
            w,model=mixture(start,[rows[i] for i in ids]);candidate=x+w@deltas[ids];choices=[('mixture',candidate,model)]
            ranked=sorted(ids,key=lambda i:measure(rows[i]));choices.extend(('probe',points[i],{'probe':i,'predicted_max':measure(rows[i])[0]}) for i in ranked[:3]);new_case=None
            for kind,proposal,model in choices:
                if proposal.tobytes() in checked or np.array_equal(proposal,x):continue
                checked.add(proposal.tobytes());order=[*active,*[i for i in np.argsort(-np.maximum(current,0).max(1),kind='stable') if i not in active]]
                mat,detail=e.evaluate(proposal,np.full(current.shape[1],measure(current)[0]),order)
                row={'round':round_id,'exchange':exchange,'active_cases':active.copy(),'kind':kind,'model':model,'valid_probes':len(ids),'radius':radius,'block_movement':[float(np.linalg.norm((proposal-x)[b])) for b in live],'working_accepted':False,'strict_commit':False}
                if mat is None:
                    row.update(detail)
                    case=detail.get('case')
                    if case is not None and case not in active:new_case=int(case)
                else:
                    row['actual']=summary(mat,e.keys)
                    if allowed(initial,mat) and (not committed or improves(ev,mat)):
                        eligible,ev=proposal.copy(),mat.copy();committed=True;row['strict_commit']=True
                    if improves(current,mat):x,current=proposal.copy(),mat.copy();row['working_accepted']=True;accepted=True
                trace.append(row);save();print(json.dumps(row,default=float),flush=True)
                if accepted or new_case is not None:break
            if accepted:break
            if new_case is None:break
            active=sorted({*active,new_case})
        if not accepted:radius*=.6
        if measure(current)[0]<=TOL:break
    save()


def test():
    # Two simultaneous secants each reduce a different active violation, yet
    # neither individually improves minimax; their combination does.
    c=np.array([[.2,.2,-.5]]);p=np.array([[[0,.2,-.5]],[[.2,0,-.5]]]);w,m=mixture(c,p)
    assert abs(m['predicted_max']-.1)<1e-8 and np.allclose(w,[.5,.5],atol=1e-7)
    assert np.all(w>=0) and w.sum()<=1+1e-9
    return {'coupled_mixture':w.tolist(),'predicted_maximum':m['predicted_max']}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,default=DEST/'native');a.add_argument('--rounds',type=int,default=2);a.add_argument('--directions',type=int,default=5);a.add_argument('--radius',type=float,default=.24);a.add_argument('--seed',type=int,default=108);args=a.parse_args();T.set_num_threads(1)
    try:print(json.dumps(test()),flush=True);run(args.output,args.seed,args.radius,args.directions,args.rounds)
    except Exception as ex:print('scenario restoration: '+str(ex).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
