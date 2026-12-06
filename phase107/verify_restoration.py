"""Uncached replay of full finite envelope; no checkpoint promotion."""
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase106'))
from envelope import Evaluator,allowed,measure,T,summary
def improves(a,b):
    u,v=measure(a),measure(b)
    return v[0]<u[0]-1e-8 or (v[0]<=u[0]+1e-8 and v[1]<u[1]-1e-8)

def main():
    z=np.load(ROOT/'phase107/native/checkpoint.npz',allow_pickle=False);e=Evaluator();a,_=e.evaluate(z['baseline']);b,_=e.evaluate(z['working']);assert tuple(z['keys'])==e.keys
    assert a is not None and b is not None and np.array_equal(a,z['initial']) and np.array_equal(b,z['current'])
    meta=json.loads(str(z['meta']));assert not meta['has_eligible'];assert np.array_equal(z['eligible'],z['baseline']) and not allowed(a,b)
    # A valid temporary restoration step does not authorize a committed state.
    x=np.zeros_like(a);x[0,0]=.2;y=x.copy();y[0,0]=.1;y[0,1]=.05;assert improves(x,y) and not allowed(x,y)
    out={'baseline':summary(a,e.keys),'working':summary(b,e.keys),'replayed_residual_count':int(a.size+b.size),'maximum_replay_error':float(max(np.max(abs(a-z['initial'])),np.max(abs(b-z['current'])))),'strict_commit':False,'trials':len(meta['trace']),'working_steps':sum(r['working_accepted'] for r in meta['trace']),'production_qualified':False}
    (ROOT/'phase107/restoration_verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':T.set_num_threads(1);main()
