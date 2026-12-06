"""Deterministic multiscale family constraints, independent of motif categories.
Search high-cohesion sets using all pair seeds, then local swaps. Lower bounds
on maximum subset cohesion, not exact densest-subgraph certificates.
"""
import numpy as np

def cohesion(w,ids):
    ids=np.asarray(ids,int);k=len(ids)
    return float(w[np.ix_(ids,ids)].sum()/(k*(k-1))) if k>1 else 0.

def scan(w,sizes=(3,4,5,6,8,10,12,15,18)):
    w=np.asarray(w,float);n=len(w);w=(w+w.T)*.5;np.fill_diagonal(w,0.)
    sizes=tuple(sorted(k for k in sizes if 2<=k<=n));best={k:(-np.inf,()) for k in sizes}
    for i in range(n):
        for j in range(i):
            ids=[i,j];tot=w[i]+w[j];tot[ids]=-np.inf
            if 2 in best and w[i,j]>best[2][0]:best[2]=(float(w[i,j]),tuple(ids))
            for k in range(3,max(sizes,default=2)+1):
                a=int(np.argmax(tot));ids.append(a);tot+=w[a];tot[ids]=-np.inf
                if k in best:
                    val=cohesion(w,ids)
                    if val>best[k][0]:best[k]=(val,tuple(ids))
    for k,(val,ids) in best.items():
        ids=list(ids)
        while True:
            chosen=None;new=val
            for i in range(k):
                for j in set(range(n))-set(ids):
                    q=ids.copy();q[i]=j;s=cohesion(w,q)
                    if s>new+1e-12:new=s;chosen=q
            if chosen is None:break
            ids,val=chosen,new
        best[k]=(val,tuple(sorted(ids)))
    return best

def constraints(scores,caps,load_caps,cluster_caps):
    """Vector residuals, never averaged across pairs/channels. <=0 feasible."""
    n=scores.shape[-1];i,j=np.triu_indices(n,1)
    pair=scores[:,i,j]-np.asarray(caps)[:,None]
    load=(scores**4).sum(-1)-np.asarray(load_caps)[:,None]
    clusters={}
    for c,w in enumerate(scores):
        cs=scan(w,tuple(cluster_caps[c]))
        for k,(v,ids) in cs.items():clusters[c,k]=(v-cluster_caps[c][k],ids)
    return pair,load,clusters

if __name__=='__main__':
    # Shared motif distributed across 6 identities: each individual pair
    # below a pair cap, whole cluster nevertheless violates a family cap.
    w=np.zeros((9,9));w[:6,:6]=.7;np.fill_diagonal(w,0)
    assert w.max()<.8 and abs(scan(w,(6,))[6][0]-.7)<1e-12
    print('family regression passed')
