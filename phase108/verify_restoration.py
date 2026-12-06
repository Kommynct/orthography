"""Independent full-envelope replay of retained working state; never promotes it."""
from pathlib import Path
import sys,json
import numpy as np
ROOT=Path(__file__).resolve().parents[1];DEST=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'phase106'))
from envelope import Evaluator,allowed,summary,T

def main():
    e=Evaluator();z=np.load(DEST/'native/checkpoint.npz',allow_pickle=False);repeat=np.load(DEST/'native_two/checkpoint.npz',allow_pickle=False);old=np.load(ROOT/'phase107/native/checkpoint.npz',allow_pickle=False)
    for k in ('baseline','initial','working','current','eligible','eligible_values','keys','protocol'):assert np.array_equal(z[k],repeat[k])
    assert np.array_equal(z['baseline'],old['baseline']) and np.array_equal(z['initial'],old['initial'])
    a,_=e.evaluate(z['baseline']);b,_=e.evaluate(z['working']);assert a is not None and b is not None and tuple(z['keys'])==e.keys and np.array_equal(a,z['initial']) and np.array_equal(b,z['current'])
    assert not allowed(a,b);assert not json.loads(str(z['meta']))['has_eligible'] and np.array_equal(z['eligible'],z['baseline'])
    out={'baseline':summary(a,e.keys),'working':summary(b,e.keys),'replayed_residual_count':int(a.size+b.size),'maximum_replay_error':0.,'strict_commit':False,'first_round_repeat_identical':True,'production_qualified':False};(DEST/'restoration_verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':T.set_num_threads(1);main()
