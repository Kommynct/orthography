"""Full-envelope working restoration; strict independent commit remains unchanged.
Only four fixed-topology regression identities. No production glyph generation.
"""
import argparse,json,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase106'))
from envelope import Evaluator,PROTOCOL,T,TOL,allowed,measure,summary
from restore_joint import live_blocks,atomic_npz,fingerprint


def improves(a,b):
    u,v=measure(a),measure(b)
    return v[0]<u[0]-TOL or (v[0]<=u[0]+TOL and v[1]<u[1]-TOL)

def restore(dest,budget,seed,step):
    dest.mkdir(parents=True,exist_ok=True);e=Evaluator();path=dest/'checkpoint.npz';base=np.load(ROOT/'phase106/native/checkpoint.npz',allow_pickle=False);start=base['baseline'];initial=base['initial'];e.keys=tuple(base['keys']);fp=fingerprint(e.native)
    for name in ('phase107/restoration.py','phase106/envelope.py','phase106/polygon_coverage.py','phase105/raster_stability.py','phase105/sampling_guard.py'):
        fp['source'][name]=sha256((ROOT/name).read_bytes()).hexdigest()
    rng=np.random.default_rng(seed);trace=[];working=start.copy();current=initial.copy();eligible=start.copy();eligible_values=initial.copy();has_eligible=False
    if path.exists():
        z=np.load(path,allow_pickle=False);meta=json.loads(str(z['meta']));assert meta['fingerprint']==fp and meta['seed']==seed and meta['step']==step and np.array_equal(initial,z['initial']) and tuple(z['keys'])==e.keys
        working=z['working'];current=z['current'];eligible=z['eligible'];eligible_values=z['eligible_values'];has_eligible=meta['has_eligible'];trace=meta['trace'];rng.bit_generator.state=meta['rng'];assert not has_eligible or allowed(initial,eligible_values)
    def save():
        meta={'fingerprint':fp,'seed':seed,'step':step,'rng':rng.bit_generator.state,'trace':trace,'has_eligible':has_eligible}
        atomic_npz(path,baseline=start,initial=initial,working=working,current=current,eligible=eligible,eligible_values=eligible_values,keys=np.array(e.keys),protocol=np.array(json.dumps(PROTOCOL)),meta=np.array(json.dumps(meta)))
        report={'scope':'four fixed-topology regression identities','baseline':summary(initial,e.keys),'working':summary(current,e.keys),'eligible':summary(eligible_values,e.keys) if has_eligible else None,'trace':trace,'working_has_strict_commit':allowed(initial,current),'production_qualified':False,'thresholds_unchanged':True}
        (dest/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    for _ in range(budget):
        trial=len(trace);blocks=live_blocks(e.native,working);active=np.any(blocks,axis=0);d=np.zeros_like(working);d[active]=rng.normal(size=active.sum());d/=np.linalg.norm(d);radius=step*(.5,1.,2.,4.)[trial%4];proposal=working+radius*d
        # A working minimax candidate may temporarily worsen other constraints.
        # Only a violation exceeding the current worst can conclusively rule out
        # working improvement before all 16 conditions have been evaluated.
        ceiling=np.full(current.shape[1],measure(current)[0]);order=np.argsort(-np.maximum(current,0).max(1),kind='stable');matrix,detail=e.evaluate(proposal,ceiling,order)
        row={'trial':trial,'radius':radius,'block_norms':[float(np.linalg.norm(d[b])) for b in blocks],'working_accepted':False,'strict_commit':False}
        if matrix is None:row.update(detail)
        else:
            row['proposal']=summary(matrix,e.keys);row['conditions']=len(PROTOCOL)
            if improves(current,matrix):
                working,current=proposal,matrix;row['working_accepted']=True
                if allowed(initial,current) and (not has_eligible or improves(eligible_values,current)):
                    eligible,eligible_values=working.copy(),current.copy();has_eligible=True;row['strict_commit']=True
            # A proposal not useful to the working trajectory can still be eligible.
            elif allowed(initial,matrix) and (not has_eligible or improves(eligible_values,matrix)):
                eligible,eligible_values=proposal.copy(),matrix.copy();has_eligible=True;row['strict_commit']=True
        trace.append(row);save();print(json.dumps(row,default=float),flush=True)
        if measure(current)[0]<=TOL:break
    return current

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--budget',type=int,default=4);parser.add_argument('--seed',type=int,default=106);parser.add_argument('--step',type=float,default=.12);parser.add_argument('--output',type=Path,default=ROOT/'phase107/native');a=parser.parse_args();T.set_num_threads(1)
    try:restore(a.output,a.budget,a.seed,a.step)
    except Exception as error:print('restoration: '+str(error).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
