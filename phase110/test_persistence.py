"""Independent graph-distance and topology oracle for bounded leaf removal."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra,connected_components
from persistence import prune


def topology(x,e):
    n=len(x);i,j=e.T;g=csr_matrix((np.ones(2*len(e)),(np.r_[i,j],np.r_[j,i])),shape=(n,n));c=connected_components(g,directed=False,return_labels=False)
    return c,len(e)-n+c


def validate(g,r,tol):
    x,e=g['points'],g['edges'];i,j=e.T;l=np.linalg.norm(x[i]-x[j],axis=1)
    sparse=csr_matrix((np.r_[l,l],(np.r_[i,j],np.r_[j,i])),shape=(len(x),len(x)))
    d=dijkstra(sparse,directed=False,indices=np.flatnonzero(r['retained_vertices']),min_only=True)
    assert d.max()<=tol+1e-10 and abs(d.max()-r['max_removed_distance'])<1e-9
    assert topology(x,e)==topology(r['points'],r['edges'])
    assert all(r['retained_vertices'][g['roots']])


def main():
    rng=np.random.default_rng(110031)
    for i in range(128):
        n=int(rng.integers(5,30));x=rng.normal(size=(n,2));e=np.array([(j,int(rng.integers(j))) for j in range(1,n)])
        if i%2:e=np.vstack((e,[0,n-1])) if not any(set(z)=={0,n-1} for z in e) else e
        g={'status':'ok','points':x,'edges':e,'roots':[0]}
        for tol in (.05,.5,1.,3.,100.):validate(g,prune(g,tol),tol)
    print('640 bounded-distance and topology checks passed')


if __name__=='__main__':main()
