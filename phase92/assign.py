"""Bounded corpus assignment and crisp context-constrained graph/coordinate refinement."""
import sys,json,copy
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from search import A,P,CH,S,valid,raster,features,distances,rewrite,export
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'orthography_phase85'))
import context85 as C

def stats(kind,limit):
    rows=S.L.read(kind);total=sum(rows.values());items=sorted(rows.items(),key=lambda v:-v[1])[:limit];adj=np.zeros((36,36));risk=np.zeros_like(adj);freq=np.zeros(36);ctx=np.zeros((37,36,37));patterns={}
    for w,n in items:
        x=[CH.index(c) for c in w];z=[36]+x+[36]
        for i,k in enumerate(x):
            freq[k]+=n;ctx[z[i],k,z[i+2]]+=n;patterns.setdefault(w[:i]+'*'+w[i+1:],[]).append((k,n))
        for i,j in zip(x,x[1:]):adj[i,j]+=n
    for v in patterns.values():
        for i,n in v:
            for j,m in v:
                if i!=j:risk[i,j]+=min(n,m)
    return risk/max(risk.sum(),1),adj/max(adj.sum(),1),freq/max(freq.sum(),1),ctx,{'types':len(items),'total_types':len(rows),'mass':sum(n for w,n in items)/total}

def assign(g,images):
    arrays=[stats(k,30000) for k in ('word','number_strict','mixed')];a=np.stack(images);raw=a.reshape(36,29,2,15,2).mean((2,4));ops=[C.Optics(raw,s) for s in (1.2,2.5)];M=[o.stress()[:36,:36] for o in ops];d=np.minimum(M[0],M[1]);diag=np.diag(ops[1].G[0])[:36];cross=ops[1].G.get(1,np.zeros((37,37)))[:36,:36]/np.sqrt(diag[:,None]*diag[None,:]);np.fill_diagonal(d,np.inf)
    loss=np.exp(-d/.045);np.fill_diagonal(loss,0)
    def cost(p,t):
        risk,adj,_,_,_=arrays[t];return float((risk*loss[np.ix_(p,p)]).sum()+.5*(adj*cross[np.ix_(p,p)]).sum())
    freq=arrays[0][2];perm=np.empty(36,int);perm[np.argsort(-freq,kind='stable')]=np.argsort(-a.sum((1,2)),kind='stable');before=[cost(perm,t) for t in range(3)]
    # Prose primary. Numeric permutations do not affect the prose score.
    for t,ids in [(0,range(36)),(1,range(26,36))]:
        for _ in range(40):
            best=cost(perm,t);new=None
            for i in ids:
                for j in range(i+1,36):
                    q=perm.copy();q[i],q[j]=q[j],q[i];v=cost(q,t)
                    if v<best-1e-10:best=v;new=q
            if new is None:break
            perm=new
    return [g[i] for i in perm],arrays,{'before':before,'after':[cost(perm,t) for t in range(3)],'coverage':[x[-1] for x in arrays],'cost_order':['word','number_strict','mixed'],'perm':perm.tolist()}

def contexts(arrays,raw):
    rows=[];weights=[]
    for i in range(36):
        t=0 if i<26 else 1;freq=arrays[t][3][:,i,:];flat=freq.ravel();ids=np.argsort(flat)[-8:];ids=ids[flat[ids]>0]
        for v in ids:rows.append([int(v//37),i,int(v%37)]);weights.append(float(flat[v]/max(freq.sum(),1)))
        rows.append([36,i,36]);weights.append(0.)
    # Explicit adversarial contexts from the current worst known-slot margin.
    x=np.indices((37,37)).reshape(2,-1).T
    for s in (1.2,2.5):
        op=C.Optics(raw,s)
        for i in range(36):
            z=np.column_stack([x[:,0],np.full(len(x),i),x[:,1]]);d=op.substitutions(z)[:,1,:];d[:,i]=np.inf;k=np.argmin(d.min(1));rows.append(z[k].tolist());weights.append(0.)
    return np.asarray(rows,int),weights

def metrics(raw,ctx):
    margins=[];blank=[]
    for s in (1.2,2.5):
        op=C.Optics(raw,s);v=op.substitutions(ctx)[:,1,:];v[np.arange(len(ctx)),ctx[:,1]]=np.inf;margins.append(v[:,:36].min(1));blank.append(v[:,36])
    return np.asarray(margins),np.asarray(blank)

def refine(g,arrays,seed):
    rng=np.random.default_rng(seed);a=np.stack([raster(q) for q in g]);f=[features(x) for x in a];raw=a.reshape(36,29,2,15,2).mean((2,4));ctx,w=contexts(arrays,raw);m,b=metrics(raw,ctx);m0=m.copy();b0=b.copy();D=np.stack([distances(z,f) for z in f]);np.fill_diagonal(D,10);floor=D.min();trace=[];accepted=0
    # Bounded active inequalities: no global sampled context below initial per-scale
    # floor, no blank below initial per-scale floor, no structural pair below floor.
    # Maximize worst context for selected identity, with individual losses reported.
    for rad in (0.65,.35):
        for i in np.argsort([m[:,ctx[:,1]==k].min() for k in range(36)]):
            other=[k for k in range(36) if k!=i];mask=ctx[:,1]==i;best=m[:,mask].min();result=None
            for k in range(5):
                q=copy.deepcopy(g[i]);p=np.asarray(q['points']);j=int(rng.integers(len(p)));p[j,int(rng.integers(2))]+=rad*rng.choice([-1,1]);q['points']=p.tolist()
                if k==4:q=rewrite(g[i],rng)
                if not valid(q):continue
                x=raster(q);z=features(x);d=distances(z,[f[j] for j in other]);
                if d.min()<floor-1e-6:continue
                r=raw.copy();r[i]=x.reshape(29,2,15,2).mean((1,3));mm,bb=metrics(r,ctx);score=mm[:,mask].min()
                if np.any(mm.min(1)<m0.min(1)-1e-8) or np.any(bb.min(1)<b0.min(1)-1e-8) or score<=best+1e-7:continue
                best=score;result=(q,x,z,d,r,mm,bb)
            if result:
                g[i],a[i],f[i],d,raw,m,b=result;D[i,other]=D[other,i]=d;accepted+=1
        trace.append({'radius':rad,'minimum':m.min(1).tolist(),'blank_minimum':b.min(1).tolist(),'structural_minimum':float(D.min()),'accepted':accepted})
        print('context refine',trace[-1],flush=True)
    return g,{'contexts':ctx.tolist(),'weights_within_identity':w,'initial_minimum':m0.min(1).tolist(),'initial_blank_minimum':b0.min(1).tolist(),'initial_structural_minimum':float(floor),'final_minimum':m.min(1).tolist(),'final_blank_minimum':b.min(1).tolist(),'per_context_before':m0.tolist(),'per_context_after':m.tolist(),'trace':trace,'accepted':accepted}

if __name__=='__main__':
    src,dst=map(Path,sys.argv[1:3]);j=json.loads((src/'checkpoint.json').read_text());g=j['g'];g,arrays,am=assign(g,[raster(q) for q in g]);j['meta']['assignment']=am;print('assignment',am,flush=True);export(g,dst,j['meta']);g,rec=refine(g,arrays,j['meta']['seed']+1);(dst/'context_refinement.json').write_text(json.dumps(rec,indent=2));j['meta']['context_refinement']={k:v for k,v in rec.items() if k not in ('contexts','weights_within_identity','per_context_before','per_context_after')};export(g,dst,j['meta'])
