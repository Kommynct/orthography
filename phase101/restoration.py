"""Separate internal feasibility restoration from committed acceptance.
All variables move in a common space. A working iterate may trade violations
while decreasing max violation; only a feasible or strict Pareto improving
transaction is committed. No relaxation of the final constraint set."""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase100'))
from gate import compare

def measure(a):
    p=np.maximum(a,0.);return float(p.max(initial=0)),float(np.sum(p*p))

def restore(x,evaluate,directions,radius=.2,epsilon=.04,iterations=8,tol=1e-8):
    x=np.array(x,float);start=x.copy();initial=evaluate(x);keys=tuple(initial);history=[]
    def vec(z):
        r=evaluate(z)
        if r.keys()!=initial.keys():raise ValueError('unstable constraints')
        a=np.array([r[k] for k in keys]);
        if not np.isfinite(a).all():raise ValueError('nonfinite residual')
        return a,r
    a,cur=vec(x);best=start.copy();bestres=initial
    for it in range(iterations):
        if measure(a)[0]<=tol:break
        B=[];J=[]
        for v in directions(x,cur):
            v=np.asarray(v,float);n=np.linalg.norm(v)
            if n<1e-12:continue
            v=v/n
            try:l,_=vec(x-epsilon*v);r,_=vec(x+epsilon*v)
            except ValueError:continue
            B.append(v);J.append((r-l)/(2*epsilon))
        if not B:break
        B=np.stack(B);J=np.stack(J,1);n=len(B)
        # Minimize maximum positive residual in local model; no per-pair
        # nonincrease requirement on exploratory steps. Bound step in L1.
        # q = q+ - q-, last variable is nonnegative maximum violation.
        A=np.c_[J,-J,-np.ones(len(a))];A=np.vstack((A,np.r_[np.ones(2*n),0.]))
        sol=linprog(np.r_[np.zeros(2*n),1.],A_ub=A,b_ub=np.r_[-a,radius],bounds=[(0,None)]*(2*n+1),method='highs')
        if not sol.success:radius*=.5;continue
        d=(sol.x[:n]-sol.x[n:2*n])@B
        if np.linalg.norm(d)<1e-12:radius*=.5;continue
        accepted=False
        for frac in (1.,.5,.25):
            z=x+frac*d
            try:b,r=vec(z)
            except ValueError:continue
            before=measure(a);after=measure(b)
            if after[0]<before[0]-tol or (after[0]<=before[0]+tol and after[1]<before[1]-tol):
                x,a,cur=z,b,r;accepted=True;decision=compare(initial,r);history.append({'iteration':it,'before':before,'after':after,'commit_eligible':decision['accepted']});
                if decision['accepted']:best=z.copy();bestres=r
                break
        radius=radius*1.15 if accepted else radius*.5
    decision=compare(initial,bestres);return best,{'accepted':decision['accepted'],'feasible':decision['feasible'],'history':history,'initial':measure(np.array(list(initial.values()))),'committed':measure(np.array(list(bestres.values()))),'working':measure(a)}

if __name__=='__main__':
    # Two simultaneous variables. Constraint b must temporarily worsen from
    # its initial positive value to allow larger improvement in a. Final
    # feasibility is required before commit; the original strict step stalls.
    def f(x):
        t,u=x;return {'a':1-t,'b':.1+.5*t-u,'couple+':t-u-.4,'couple-':u-t-.4}
    x=np.zeros(2);y,r=restore(x,f,lambda *_:np.eye(2),radius=.3,iterations=20);assert r['accepted'] and r['feasible'];print(r)
