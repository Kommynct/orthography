"""Fresh joint graph growth with strict transaction checks and conflict-directed proposals."""
import argparse,copy,json,sys,time
from pathlib import Path
import numpy as np
import generate as G
import combined_junction as C
from solver_strict import solve
G.C=C;G.REF=C.references();Q=G.Q;N=G.N;IDX=G.IDX;I,J=G.I,G.J
sys.path.insert(0,str(G.ROOT/'orthography_phase85'));from context85 import Optics,Collision

def exact(a):
    raw=np.stack(a).reshape(36,29,2,15,2).mean((2,4));out=[]
    try:
        for s in (2.5,1.2):
            m=Optics(raw,s).stress();out.append([float(m[:36,:36].min()),float(m[:36,36].min())])
    except Collision:return np.zeros((2,2))
    return np.asarray(out)

def growth(g,r,step,rounds):
    # One or several *uncommitted* operators are composed in a single
    # proposal. No identity is optimized or accepted against frozen rivals.
    q=copy.deepcopy(g);p=np.asarray(q['p']);n=len(p)
    if not n:return G.primitive(r)
    mode=int(r.choice([0,0,0,0,1,1,2,3,4,5]))
    if mode==0 and n<12:
        j=int(r.integers(n))
        if q['e'] and r.random()<.4:
            k=int(r.integers(len(q['e'])));a,b=q['e'].pop(k);t=r.uniform(.3,.7);j=G.node(q,p[a]*(1-t)+p[b]*t,q['w'][a]*(1-t)+q['w'][b]*t);G.edge(q,a,j);G.edge(q,j,b);p=np.asarray(q['p'])
        # Construct in free physical space, avoid rejection-biased short arms.
        a=p[j];targets=r.uniform([2.6,4.5],[Q.A-2.6,Q.P-4.5],(16,2));d=np.linalg.norm(targets-a,axis=1);space=np.linalg.norm(targets[:,None]-p[None],axis=-1).min(1);good=(d>5)&(d<13)&(space>3.2)
        if not good.any():return None
        v=targets[int(r.choice(np.flatnonzero(good)))];d=v-a
        if r.random()<.40:
            ax=int(np.argmin(np.abs(d)));v[ax]=a[ax]
        k=G.node(q,v,r.uniform(1.05,2.3));G.edge(q,j,k,r.choice([0.,0.,r.uniform(-.30,.30)]))
    elif mode==1 and n<10:
        # Add an independently visible stroke component, not a dot quota.
        a=r.uniform([2.7,5],[Q.A-2.7,Q.P-5]);b=r.uniform([2.7,5],[Q.A-2.7,Q.P-5]);d=np.linalg.norm(a-b)
        if not 5<d<12:return None
        j=G.node(q,a,r.uniform(1.,2.15));k=G.node(q,b,q['w'][j]);G.edge(q,j,k)
    elif mode==2 and n>=3:
        j,k=map(int,r.choice(n,2,replace=False));e=sorted([j,k]);
        if e in [sorted(x) for x in q['e']]:return None
        G.edge(q,j,k)
    elif mode==3 and q['faces']:
        f=q['faces'].pop(int(r.integers(len(q['faces']))));ids=f['ids'];s=int(r.integers(len(ids)));ids=ids[s:]+ids[:s]
        for a,b in zip(ids[:-1],ids[1:]):
            if sorted([a,b]) not in [sorted(x) for x in q['e']]:G.edge(q,a,b)
    elif mode==4 and n>=3:
        ids=np.argsort(np.arctan2(*(p-p.mean(0))[:,::-1].T)).tolist();q['faces']=[{'ids':ids,'round':0.,'wall':0. if r.random()<.6 else float(r.uniform(1.35,2.4)),'tension':float(r.choice([0.,r.uniform(.5,1.4)])),'smooth':0.}];q['e']=q['e'][:int(r.integers(min(len(q['e']),2)+1))]
    else:return G.proposal(g,r,step,rounds)
    return G.E.D.canonical(q)

def make(g,r,step,rounds,structural,tries=18):
    z=Q.shape(g) if g['p'] else None
    for _ in range(tries if step else 80):
        q=g;v=None
        # Up to three consecutive construction operations can be proposed
        # together, to cross a structural valley. Only geometry validity
        # is checked between operations, never similarity acceptance.
        count=int(r.integers(1,4)) if structural and step else 1
        for k in range(count):
            v0=growth(q,r,step,rounds) if structural else G.proposal(q,r,step,rounds)
            if v0 is None:continue
            try:
                a=Q.shape(v0)
                if a is not None and Q.valid(a):q=v0
            except (Q.GEOSException,ValueError):pass
        if q==g:continue
        v=G.record(q)
        if v is None:continue
        if structural and z is not None:
            a=Q.shape(q)
            if a.symmetric_difference(z).area<max(6.,.12*z.area):continue
        return q,*v
    return None

def main(seed,rounds,workers):
    r=np.random.default_rng(seed);out=Path(__file__).parent/str(seed);out.mkdir(exist_ok=True);arrays=[Q.assign.stats(k,30000) for k in ('word','number_strict','mixed')];lex=arrays[0][0]+.05*arrays[1][0];lex+=lex.T;g=[G.empty() for _ in IDX];a=[];f=[];prev=None;trace=[];prior=None;risk=None
    def save(step):
        meta={'seed':seed,'round':step,'trace':trace,'channels':C.CHANNELS,'risk_version':C.RISK_VERSION,'layout':[Q.A,Q.P],'corpus_coverage':[x[-1] for x in arrays],'construction':'36 empty programs; temporary coupled local alternatives; exact contextual optical transaction check; no coordinate sweep or reused seed','limitations':'heuristic structural risk and known-slot optics; no human or width validation; continuous coordinate perturbations, not full continuous optimizer'}
        (out/'programs.json').write_text(json.dumps({'layout':[Q.A,Q.P],'mapping':dict(zip(Q.CH,g)),'meta':meta},indent=2));np.savez_compressed(out/'native_structural.npz',d=prev)
    for step in range(rounds):
        t=time.monotonic();gs=list(g) if step else [];aa=list(a);ff=list(f);owners=list(IDX) if step else []
        if step:
            pressure=risk.sum(1);crowded=set(np.argsort(-pressure)[:12]);
        else:crowded=set()
        if not step:
            for i in IDX:
                v=make(g[i],r,step,rounds,True)
                if v is None:raise RuntimeError(('initial primitive',i))
                q,x,y=v;gs.append(q);aa.append(x);ff.append(y);owners.append(i)
        for i in IDX:
            for j in range(1+int(i in crowded)):
                structural=not step or i in crowded or r.random()<.75
                v=make(g[i],r,step,rounds,structural)
                if v is not None:q,x,y=v;gs.append(q);aa.append(x);ff.append(y);owners.append(i)
        owners=np.asarray(owners);d,rr,opt=G.matrices(aa,ff,owners,prev,workers);ctx=lex[owners[:,None],owners[None,:]]*np.exp(-opt[0]/.045)
        p,rec=solve(rr,opt,ctx,owners,IDX,initial=not step,seconds=6,exact_floors=None if prior is None else prior[:,0]);
        if not step and not rec['accepted']:raise RuntimeError('initial joint solve failed')
        qexact=exact([aa[i] for i in p]);rec['exact_optical_before']=None if prior is None else prior.tolist();rec['exact_optical_proposed']=qexact.tolist();rec['exact_pass']=bool(prior is None or np.all(qexact>=np.minimum(prior,[[.020,.04],[.035,.065]])-1e-7))
        if not rec['exact_pass']:
            p=IDX.copy();rec['accepted']=False;rec['changed']=0;rec['after']=rec['before'];qexact=prior
        g=[gs[i] for i in p];a=[aa[i] for i in p];f=[ff[i] for i in p];prev=d[:,p[:,None],p[None,:]];risk=rr[np.ix_(p,p)];prior=qexact
        rec.update(round=step+1,options=len(owners),seconds=round(time.monotonic()-t,2),exact_optical_after=prior.tolist());trace.append(rec);save(step+1);print(json.dumps(rec),flush=True)
    Q.export(out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=97002);p.add_argument('--rounds',type=int,default=14);p.add_argument('--workers',type=int,default=4);p.add_argument('--export',type=Path);v=p.parse_args();Q.export(v.export) if v.export else main(v.seed,v.rounds,v.workers)
