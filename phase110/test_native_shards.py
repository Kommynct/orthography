"""Compare compact shards to archived monolithic oracle, including fail-closed cases."""
import argparse,json,time
from pathlib import Path
import numpy as np
import torch as T
from contour_solver import Config,Solver
from checkpoint_io import load,decode,fingerprint,array_manifest
from native_shards import PLAN,geometry,render,rows,finalize,identity
DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'


def fixture():
    # Independently replay all residuals from exact checkpoint bytes; load()
    # itself is tested separately, avoid redundant whole-oracle work here.
    with np.load(DEST/'contour-four-checkpoint.npz',allow_pickle=False) as z:
        m=json.loads(str(z['manifest']));a={k:z[k].copy() for k in z.files if k!='manifest'}
    assert m['fingerprint']==fingerprint() and m['arrays']==array_manifest(a)
    data=decode(m['state'],a);assert not a;s=Solver.restore(data);assert s.eligible();return s


def run(start,count):
    T.set_num_threads(1);s=fixture();p=s.model.native();c=s.c;r=s.current;g=geometry(p,c);assert all(r['residuals'][k]==v for k,v in g['residuals'].items());assert g['cuts']==r['cuts'] and g['structural']==r['structural'];old={x['key']:x for x in r['optical']};t=time.monotonic()
    for scale,k in PLAN[start:start+count]:
        z=render(p,c,scale,k);n=0
        for key,v,e in rows(z,c):
            assert v==r['residuals'][key],(key,v,r['residuals'][key]);assert e==old[key],(key,e,old[key]);n+=1
        np.savez_compressed(DEST/f'native-shard-{scale}-{k}.npz',**z);print('shard',scale,k,n,'exact parity',round(time.monotonic()-t,2),flush=True)


def collect():
    T.set_num_threads(1);s=fixture();p=s.model.native();c=s.c;g=geometry(p,c);zs=[]
    for scale,k in PLAN:
        with np.load(DEST/f'native-shard-{scale}-{k}.npz',allow_pickle=False) as f:z={k:(f[k].item() if f[k].ndim==0 else f[k].copy()) for k in f.files};zs.append(z)
    r=finalize(g,zs,p,c);assert r['feasible'] and r['conditions']==len(s.current['residuals']);q=finalize(g,zs[:-1],p,c);assert not q['complete'] and not q['feasible'];bad=dict(zs[0]);bad['identity']='stale'
    for arr in ([bad,*zs[1:]], [*zs,zs[0]]):
        try:finalize(g,arr,p,c)
        except ValueError:pass
        else:raise AssertionError('incorrect shard accepted')
    bad=dict(zs[0]);bad['lower']=bad['lower'].copy();bad['upper']=bad['upper'].copy();bad['lower'][0,0,1]=-1.;bad['upper'][0,0,1]=1.;q=finalize(g,[bad,*zs[1:]],p,c);assert q['complete'] and not q['feasible'] and q['unknown']==1
    out=r|{'missing_stale_duplicate_unknown_fail_closed':True,'exact_monolithic_parity':True};(DEST/'native-shards-summary.json').write_text(json.dumps(out,allow_nan=False,separators=(',',':'))+'\n');print(out,flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('start',type=int);a.add_argument('count',type=int,nargs='?',default=7);v=a.parse_args();collect() if v.start==-1 else run(v.start,v.count)
