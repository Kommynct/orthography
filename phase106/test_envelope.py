"""Replay actual rejected Phase105 geometry and test atomic envelope rules."""
import json,sys
import numpy as np
from envelope import Evaluator,ROOT,T,PROTOCOL,allowed,summary
from sampling_guard import constraint_keys

def main():
    e=Evaluator(); saved=np.load(ROOT/'phase106/native/checkpoint.npz',allow_pickle=False)
    a=saved['initial']; x=np.load(ROOT/'phase105/native_poll/native_checkpoint.npz',allow_pickle=False)['parameters']
    b,w=e.evaluate(x)
    assert b.shape==a.shape==(16,115) and tuple(saved['keys'])==e.keys and set(e.keys)==constraint_keys(e.native.p)
    old=np.load(ROOT/'phase105/poll_sampling/raster_stability.npz',allow_pickle=False)
    assert tuple(old['keys'])==e.keys and np.array_equal(b[:9],old['residuals'])
    assert not allowed(a,b) and not allowed(a,a)
    a0=np.zeros((len(PROTOCOL),115));a0[0,0]=.2;a0[1,1]=.2
    c=a0.copy();c[0,0]=.1;c[1,1]=.21
    assert not allowed(a0,c) # better aggregate, but a new regression
    c[1,1]=.2; assert allowed(a0,c)
    c[2,2]=.001;assert not allowed(a0,c)
    for bad in (a0[:-1],a0[:,:-1],np.full_like(a0,np.nan)):
        try: allowed(a0,bad)
        except ValueError:pass
        else:raise ValueError('invalid matrix accepted')
    d,reason=e.evaluate(x,np.maximum(a.max(0),0))
    assert d is None and reason['reason']=='envelope regression'
    result={'baseline':summary(a,e.keys),'rejected_phase105':summary(b,e.keys),'rejected':True,'early_rejection':reason,'historical_nine_reproduced':True,'tests_passed':8,'production_qualified':False}
    (ROOT/'phase106/envelope_validation.json').write_text(json.dumps(result,indent=2)+'\n')
    np.savez_compressed(ROOT/'phase106/rejected105_replay.npz',parameters=x,keys=np.array(e.keys),residuals=b)
    print(json.dumps(result,indent=2))
if __name__=='__main__':
    T.set_num_threads(1)
    try:main()
    except Exception as error:
        print('envelope test: '+str(error or type(error).__name__).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
