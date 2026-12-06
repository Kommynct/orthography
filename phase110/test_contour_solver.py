"""Bounded independent development fixtures; never 36-glyph synthesis."""
import argparse,json,tempfile,time,shutil
from pathlib import Path
import numpy as np
import shapely as S
import torch as T
from contour_solver import Config,Solver,NativeOracle,export,exact_coverage
from native_conditions import condition_keys,feasible
from optical_exchange import loss as active_loss
from checkpoint_io import save,load,encode
from sequence_oracle import nearest,brute
import context as contexts
DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'


def sequence_tests():
    errors=[];rng=np.random.default_rng(110371)
    for n in (2,3,4,5):
        for i in range(4):
            b=rng.normal(size=(3,n,13));b[:,-1]=0
            if i==1:b[:,0]=b[:,1]
            if i==2:b=b[:,:,:3]
            z=nearest(b);v=brute(b);err=float(np.max(abs(v-z['distance'])));assert err<1e-10;errors.append(err)
    a=rng.random((2,5,4));off=((0.,0.),(.5,-1.));b=contexts.basis(a,1.2,off);states={'global':b,'center':[np.concatenate((b[0][:1],q[1:2],b[0][2:])) for q in b]};err=0.
    z=contexts.audit(a,1.2,off);n=len(a)+1
    for mode,ss in states.items():
        for i,j in np.ndindex(n,n):
            if i==j:continue
            best=np.inf
            for l,r in np.ndindex(n,n):
                for x in ss:
                    for y in ss:
                        u=x[np.arange(3),[l,i,r]].sum(0);v=y[np.arange(3),[l,j,r]].sum(0);u/=max(np.linalg.norm(u),1e-15);v/=max(np.linalg.norm(v),1e-15);best=min(best,float(np.sum((u-v)**2)))
            err=max(err,abs(best-z[mode][0][i,j]))
    assert err<1e-10
    return {'all_rival_cases':len(errors),'max_sequence_error':max(errors),'known_flank_error':err}


def bad_fixture():
    c=Config(identities=2,width=12,height=18,area_low=15,area_high=100,max_boxes=200,position_boxes=32)
    p=S.box(2,3,7,12);r=NativeOracle(c).evaluate([p,p]);bad=[k for k,v in r['residuals'].items() if v is None or v>0];assert not r['feasible'] and len(r['residuals'])==len(list(condition_keys(c)));assert {'structure','position','context','trigram'}<={k.split('/')[0] for k in bad};assert {'position','context','trigram'}=={x['key'].split('/')[0] for x in r['optical_cuts']}
    a=T.tensor(exact_coverage([p,S.box(2.1,3,7.1,12)],c),requires_grad=True,dtype=T.float64);v=active_loss(a,r['optical_cuts']);v.backward();assert T.isfinite(a.grad).all() and a.grad.abs().max()>0
    keys=list(condition_keys(c));fake=dict.fromkeys(keys,0.);assert feasible(fake,c);fake.pop(keys[0]);assert not feasible(fake,c);fake[keys[0]]=None;assert not feasible(fake,c);fake[keys[0]]=1.;assert not feasible(fake,c)
    return {'residuals':len(r['residuals']),'violations':len(bad),'families':sorted({k.split('/')[0] for k in bad}),'cuts':[x['key'] for x in r['optical_cuts']],'gradient_max':float(a.grad.abs().max()),'fail_closed_missing_unknown_positive':True}


def equal_state(a,b):
    aa={};bb={};x=encode(a.checkpoint(),aa);y=encode(b.checkpoint(),bb);return x==y and aa.keys()==bb.keys() and all(np.array_equal(aa[k],bb[k]) for k in aa)


def restart():
    c=Config(identities=3,warmup=8,check_every=12,max_boxes=1000,position_boxes=64);s=Solver(c);assert all(p.is_empty for p in s.model.native())
    for _ in range(12):s.step(check=False)
    before=s.model.native();s.expand(extra_rings=1);s.expand(refine=True);assert all(a.equals(b) for a,b in zip(before,s.model.native()));assert not s.eligible();export(s.model.native(),s.c)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'checkpoint.npz';save(p,s);t=load(p,Solver);assert equal_state(s,t);s.step(check=False);t.step(check=False);assert equal_state(s,t);assert all(a.equals(b) for a,b in zip(s.model.native(),t.model.native()))
        # Independent verification at the identical resumed geometry.
        r=s.oracle.evaluate(s.model.native());v=t.oracle.evaluate(t.model.native());assert r['residuals']==v['residuals'];s.current=r;s.checked_at=s.step_id;s.cuts=r['cuts'];s.optical_cuts=r['optical_cuts'];save(p,s);t=load(p,Solver);assert equal_state(s,t)
        check=s.eligible();shutil.copyfile(p,DEST/'contour-restart-checkpoint.npz');s.step(check=False);assert not s.eligible()
        return {'initial_empty':True,'growth':s.growth,'parameters_optimizer_rng_and_witnesses_identical':True,'native_equal_after_restart':True,'residuals':len(r['residuals']),'checked_feasible':check,'violations':sum(v is None or v>0 for v in r['residuals'].values()),'stale_result_not_eligible':True}


def four():
    s=Solver(Config());assert all(p.is_empty for p in s.model.native());t=time.monotonic()
    for _ in range(36):s.step(check=False)
    r=s.oracle.evaluate(s.model.native());(DEST/'contour-four-native.json').write_text(export(s.model.native(),s.c));s.current=r;s.checked_at=s.step_id;s.cuts=r['cuts'];s.optical_cuts=r['optical_cuts'];save(DEST/'contour-four-checkpoint.npz',s);return {'steps':36,'residuals':len(r['residuals']),'feasible':r['feasible'],'violations':{k:v for k,v in r['residuals'].items() if v is None or v>0},'native_areas':[p.area for p in s.model.native()],'seconds':time.monotonic()-t,'scope':'four abstract identities, not an alphabet'}

if __name__=='__main__':
    T.set_num_threads(1);p=argparse.ArgumentParser();p.add_argument('case',choices=['sequence','bad','restart','four']);a=p.parse_args().case;z={'sequence':sequence_tests,'bad':bad_fixture,'restart':restart,'four':four}[a]();(DEST/f'contour-{a}.json').write_text(json.dumps(z,indent=2,allow_nan=False)+'\n');print(a,json.dumps(z,separators=(',',':')),flush=True)
