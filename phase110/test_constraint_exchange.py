"""Fixture evidence; does not claim the production solver gate passes."""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from constraint_exchange import Spec,Exchange,oracle,feasible


def main():
    tests=[]
    for n in (2,3,4):
        spec=Spec(n=n,cell=n+1.);a=Exchange(spec);assert not feasible(a.residuals,spec) and all(w==0 for _,w in a.parameters)
        assert a.step()=='working';assert a.trace[-1]['violations'] and not a.trace[-1]['active']
        # Omitting the inactive-rival constraints cannot create eligibility.
        incomplete={k:v for k,v in a.residuals.items() if k.startswith(('area:','cell:'))};assert all(v<=1e-9 for v in incomplete.values()) and not feasible(incomplete,spec)
        b=Exchange.restore(a.checkpoint());assert a.run()==b.run()=='toy_feasible';assert a.checkpoint()==b.checkpoint();assert feasible(oracle(b.parameters,spec),spec)
        clean=Exchange(spec);assert clean.run()=='toy_feasible';assert clean.checkpoint()==a.checkpoint()
        tests.append({'n':n,'initial_empty':True,'inactive_bypass_rejected':True,'restart_exact':True,'complete':json.loads(a.checkpoint())})
    # Independent 2-region LP agrees with analytical directed margins across
    # arbitrary intersecting native rectangles, not just solver successes.
    rng=np.random.default_rng(110121);errs=[];s=Spec(n=2,cell=5.)
    for _ in range(64):
        p=np.column_stack((rng.uniform(1,3,2),rng.uniform(.3,2,2)));r=oracle(p,s)
        for i,j in ((0,1),(1,0)):
            x,w=p[i];y,v=p[j];overlap=max(0.,min(x+w/2,y+v/2)-max(x-w/2,y-v/2));c=np.array([1/np.sqrt(w),1/np.sqrt(w)-1/np.sqrt(v)]);areas=np.array([w-overlap,overlap]);z=linprog(-c,A_ub=[[1,1]],b_ub=[s.removal*w],bounds=list(zip([0,0],areas)),method='highs');assert z.success
            vref=s.margin-(c@areas+z.fun);err=abs(vref-r[f'margin:{i}:{j}']);assert err<1e-9;errs.append(err)
    impossible=Exchange(Spec(n=2,cell=.5));assert impossible.run()=='certified_impossible_area';assert not feasible(impossible.residuals,impossible.spec)
    out={'scope':'analytic rectangle fixture only; no production solver qualification','tests':tests,'independent_oracle_cases':len(errs),'max_error':max(errs),'impossible':json.loads(impossible.checkpoint())};d=Path(__file__).resolve().parents[1]/'.ci-output/phase110';d.mkdir(parents=True,exist_ok=True);(d/'constraint_exchange.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print({k:v for k,v in out.items() if k not in ('tests','impossible')});print([(x['n'],len(x['complete']['trace'])) for x in tests]);print(impossible.status)

if __name__=='__main__':main()
