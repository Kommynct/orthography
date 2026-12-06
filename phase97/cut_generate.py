"""Joint geometric synthesis with lazy exact contextual conflict constraints."""
import argparse,json,time
from pathlib import Path
import numpy as np
import strict_generate as S
from solver_compact import solve
G=S.G;Q=S.Q;C=S.C;IDX=S.IDX;I,J=S.I,S.J;N=36

def exact_cuts(a,choice,floors=None,limit=24):
    raw=np.stack(a).reshape(N,29,2,15,2).mean((2,4));out=[];bad=[];x=np.indices((37,36,37)).reshape(3,-1).T
    for k,s in enumerate((2.5,1.2)):
        try:op=S.Optics(raw,s)
        except S.Collision:return np.zeros((2,2)),[tuple(choice)]
        minimum=np.full(2,np.inf)
        for z in np.array_split(x,100):
            d=op.substitutions(z)[:,1,:];d[np.arange(len(z)),z[:,1]]=np.inf;rival=d[:,:N].argmin(1);pair=d[np.arange(len(z)),rival];blank=d[:,N];minimum=np.minimum(minimum,[pair.min(),blank.min()])
            if floors is not None:
                for col,values in enumerate((pair,blank)):
                    for i in np.flatnonzero(values<floors[k,col]-1e-7):
                        # Only these concrete selected program alternatives
                        # cause this particular known-slot optical failure.
                        ids=set(z[i]);ids.add(int(rival[i]) if col==0 else N);ids.discard(N);cut=tuple(sorted(int(choice[j]) for j in ids));bad.append((float(values[i]/max(floors[k,col],1e-8)),cut))
        out.append(minimum.tolist())
    bad.sort();seen=set();cuts=[]
    for _,v in bad:
        if v not in seen:cuts.append(v);seen.add(v)
        if len(cuts)>=limit:break
    return np.asarray(out),cuts

def sampled_blank(a):
    from scipy.ndimage import gaussian_filter
    raw=np.stack(a).reshape(len(a),29,2,15,2).mean((2,4));n=len(raw);out=[]
    for s in (2.5,1.2):
        r=int(4*s+.5);b=gaussian_filter(np.pad(np.concatenate([raw,np.zeros_like(raw[:1])]),((0,0),(r,r),(r,r))),(0,s,s),mode='constant',radius=(0,r,r));flat=b.reshape(n+1,-1);g0=flat@flat.T;g1=b[:,:,15:].reshape(n+1,-1)@b[:,:,:-15].reshape(n+1,-1).T;g2=b[:,:,30:].reshape(n+1,-1)@b[:,:,:-30].reshape(n+1,-1).T if b.shape[-1]>30 else np.zeros_like(g0);diag=g0.diagonal();ids=np.r_[np.argsort(-diag[:N])[:6],n];m=np.ones(n)*2
        for l in ids:
            for rr in ids:
                c=diag[l]+diag[rr]+2*g2[l,rr];v=g1[l,:n]+g1[:n,rr];e=c+diag[:n]+2*v;d=2-2*(c+v)/np.sqrt(np.maximum(c*e,1e-12));m=np.minimum(m,d)
        out.append(np.maximum(m,0))
    return np.stack(out)

def main(seed,rounds,workers,resume=False):
    r=np.random.default_rng(seed);out=Path(__file__).parent/str(seed);out.mkdir(exist_ok=True);arrays=[Q.assign.stats(k,30000) for k in ('word','number_strict','mixed')];lex=arrays[0][0]+.05*arrays[1][0];lex=lex+lex.T;g=[G.empty() for _ in IDX];a=[];f=[];prev=None;trace=[];prior=None;risk=None
    def save(step):
        meta={'seed':seed,'round':step,'trace':trace,'channels':C.CHANNELS,'risk_version':C.RISK_VERSION,'layout':[Q.A,Q.P],'corpus_coverage':[x[-1] for x in arrays],'construction':'36 empty programs; temporary coupled local graph operations; compact simultaneous MILP with exact contextual lazy conflict cuts; no coordinate sweep or prior glyph seeds','limitations':'uncalibrated structural risk and known-slot optics; no reading or density validation; local rather than global topology search'}
        (out/'programs.json').write_text(json.dumps({'layout':[Q.A,Q.P],'mapping':dict(zip(Q.CH,g)),'meta':meta},indent=2));np.savez_compressed(out/'native_structural.npz',d=prev)
    start=0
    if resume:
        saved=json.loads((out/'programs.json').read_text());trace=saved['meta']['trace'];start=saved['meta']['round'];g=[saved['mapping'][c] for c in Q.CH];a=[Q.raster(Q.shape(q)) for q in g];f=[C.describe(x) for x in a];prev=np.load(out/'native_structural.npz')['d'];risk=C.risk(prev,G.REF);np.fill_diagonal(risk,0);prior=np.array(trace[-1]['exact_optical_after']);r=np.random.default_rng(np.random.SeedSequence([seed,start,98]));print('resumed checkpoint round',start,flush=True)
    for step in range(start,rounds):
        t=time.monotonic();gs=list(g) if step else [];aa=list(a);ff=list(f);owners=list(IDX) if step else []
        if step:pressure=risk.sum(1);crowded=set(np.argsort(-pressure)[:8]);
        else:crowded=set()
        if not step:
            for i in IDX:
                v=S.make(g[i],r,step,rounds,True)
                if v is None:raise RuntimeError(('initial primitive',i))
                q,x,y=v;gs.append(q);aa.append(x);ff.append(y);owners.append(i)
        for i in IDX:
            for j in range(1+int(i in crowded)):
                v=S.make(g[i],r,step,rounds,not step or i in crowded or r.random()<.82)
                if v is not None:q,x,y=v;gs.append(q);aa.append(x);ff.append(y);owners.append(i)
        owners=np.asarray(owners);d,rr,opt=G.matrices(aa,ff,owners,prev,workers);ctx=lex[owners[:,None],owners[None,:]]*np.exp(-opt[0]/.045);blank=sampled_blank(aa);floors=None if prior is None else np.minimum(prior,[[.020,.04],[.035,.065]]);cuts=[];attempts=[];p=IDX.copy();qexact=prior
        for trial in range(3 if step else 1):
            p,rec=solve(rr,opt,ctx,owners,IDX,initial=not step,seconds=4,exact_floors=None if floors is None else floors[:,0],blank=blank,blank_floors=None if floors is None else floors[:,1],exclude=cuts)
            if not rec['accepted']:attempts.append(rec);break
            qexact,witness=exact_cuts([aa[i] for i in p],p,floors);rec['exact_optical_proposed']=qexact.tolist();rec['context_cuts']=len(witness);attempts.append(rec)
            if not witness:break
            for w in witness:
                if w not in cuts:cuts.append(w)
            p=IDX.copy();qexact=prior
        if not step and (qexact is None or not attempts[-1]['accepted']):raise RuntimeError('initial joint solve failed')
        if step and (not attempts[-1]['accepted'] or attempts[-1].get('context_cuts',0)>0):p=IDX.copy();qexact=prior
        g=[gs[i] for i in p];a=[aa[i] for i in p];f=[ff[i] for i in p];prev=d[:,p[:,None],p[None,:]];risk=rr[np.ix_(p,p)];prior=qexact
        row={'round':step+1,'options':len(owners),'attempts':attempts,'lazy_cuts':cuts,'changed':int((p!=IDX).sum()),'exact_optical_after':prior.tolist(),'worst_risk':float(risk.max()),'max_load':float(risk.sum(1).max()),'mean_risk':float(risk[I,J].mean()),'seconds':round(time.monotonic()-t,2)};trace.append(row);save(step+1);print(json.dumps(row),flush=True)
    Q.export(out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=97003);p.add_argument('--rounds',type=int,default=12);p.add_argument('--workers',type=int,default=4);p.add_argument('--export',type=Path);p.add_argument('--resume',action='store_true');v=p.parse_args();Q.export(v.export) if v.export else main(v.seed,v.rounds,v.workers,v.resume)
