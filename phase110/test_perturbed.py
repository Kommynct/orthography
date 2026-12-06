"""Independent topology and bounded-perturbation families, no human labels."""
import hashlib
import json
from pathlib import Path
import numpy as np
from route import compress,compare
from registered import compare as exact,full as exact_full

ROOT=Path(__file__).resolve().parents[1]


def family(rng,index):
    kind=index%4
    if kind==0:
        n=6;x=np.column_stack((np.arange(n)*4.,rng.uniform(-2,2,n)));e=[(j,j+1) for j in range(n-1)]
        for j in (1,3):e.append((j,len(x)));x=np.vstack((x,x[j]+[rng.uniform(-1,1),rng.uniform(3,5)]))
    elif kind==1:
        n=5;theta=np.arange(n)*2*np.pi/n;rad=rng.uniform(4,6,n);x=np.column_stack((rad*np.cos(theta),rad*np.sin(theta)));e=[(j,(j+1)%n) for j in range(n)]
        e.append((2,len(x)));x=np.vstack((x,x[2]+[-3,2]))
    elif kind==2:
        x=np.array([[0,0],[5,0],[2,3],[3,-3],[-3,0],[8,0]],float)+rng.uniform(-.5,.5,(6,2));e=[(0,2),(2,1),(0,3),(3,1),(0,4),(1,5)]
    else:
        # Dense nearby arms plus a remote disconnected chain. Distinct vertex
        # identity remains authoritative even when endpoints are within epsilon.
        x=np.array([[0,0],[5,0],[10,0],[5.12,.32],[4.88,.29],[5.17,-.27],[14,5],[17,8]],float)+rng.uniform(-.02,.02,(8,2));e=[(0,1),(1,2),(1,3),(1,4),(1,5),(6,7)]
    x=x+rng.uniform(-10,10,2);return x,np.array(e,int)


def subdivide(x,e,rng,eps):
    z=x+rng.uniform(-eps/8,eps/8,x.shape);edges=[];points=z.tolist()
    for i,j in e:
        t=rng.uniform(.2,.8);k=len(points);points.append((z[i]+t*(z[j]-z[i])).tolist());edges.extend([(int(i),k),(k,int(j))])
    order=rng.permutation(len(points));inverse=np.argsort(order)
    return np.array(points)[order],inverse[np.array(edges)[rng.permutation(len(edges))]]


def broken(x,e,index):
    # Split a graph vertex into a coincident but disconnected topological port.
    deg=np.bincount(e.ravel(),minlength=len(x));u=int(np.flatnonzero(deg>=2)[index%np.sum(deg>=2)]);k=int(np.flatnonzero(np.any(e==u,axis=1))[0]);z=np.vstack((x,x[u]));edges=e.copy();edges[k,edges[k]==u]=len(x)
    return z,edges


def complete(r):
    return r['status']=='witness' and not any(r[k]['unmatched_paths'] or r[k]['unmatched_isolated'] for k in ('a','b'))


def main():
    rows=[];eps=.25;fingerprints={}
    for split,seed in [('development',110031),('holdout',110041)]:
        rng=np.random.default_rng(seed);fingerprints[split]=[]
        for i in range(24):
            x,e=family(rng,i);fingerprints[split].append(hashlib.sha256(x.tobytes()+e.tobytes()).hexdigest());a=compress(x,e)
            for relation,(y,f),expected in [('bounded_perturbed_subdivision',subdivide(x,e,rng,eps),True),('coincident_detachment',broken(x,e,i),False)]:
                b=compress(y,f);r=compare(a,b,eps,max_states=12000,max_routes=2000,time_limit=1.);actual=complete(r)
                rows.append({'split':split,'family':i,'relation':relation,'expected':expected,'actual':actual,'pass':actual==expected,'a':{'points':x.tolist(),'edges':e.tolist()},'b':{'points':y.tolist(),'edges':f.tolist()},'result':r})
    assert not set(fingerprints['development'])&set(fingerprints['holdout'])
    a={'points':[[0,0],[5,0],[0,3]],'edges':[[0,1]]};b={'points':[[0,0],[5,0],[0,5]],'edges':[[0,1]]}
    q=compare(compress(a['points'],a['edges']),compress(b['points'],b['edges']),eps)
    assert not complete(q) and not exact_full(exact(a,b))
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True)
    (dest/'perturbed.json').write_text(json.dumps({'rows':rows,'fingerprints':fingerprints,'isolated':q,'scope':'known-topology perturbations; no human labels'},indent=2,allow_nan=False)+'\n')
    bad=[(r['split'],r['family'],r['relation']) for r in rows if not r['pass']]
    print(json.dumps({'total':len(rows),'errors':bad}));return bool(bad)


if __name__=='__main__':raise SystemExit(main())
