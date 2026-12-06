"""Coherent arc-length registration of principal tree paths.

Constructive witnesses only: a reused path is not a reused glyph. Retain the
full native geometry and graph; topology, native area, and path evidence differ.
"""
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from native_backbone import describe, directed_bounds
from native_invariant import graph as intrinsic
from persistence import prune
from route import arc,compress,compare as routes
from registration import describe as canonical


def parameter(p):
    p=np.asarray(p,float)
    if p.ndim!=2 or p.shape[1]!=2 or len(p)<2 or not np.isfinite(p).all():raise ValueError('invalid path')
    p=p[np.r_[True,np.any(np.diff(p,axis=0)!=0,axis=1)]]
    s=arc(p)
    if len(s)<2 or s[-1]<=0:raise ValueError('empty path')
    return p,s/s[-1]


def sample(p,s,t):return np.column_stack([np.interp(t,s,p[:,i]) for i in range(2)])


def integral(z,w,h):
    # Exact integral of product of two piecewise linear complex fields.
    return np.sum(h*(2*z[:-1]*w[:-1]+z[:-1]*w[1:]+z[1:]*w[:-1]+2*z[1:]*w[1:])/6)


def fit(a,b,reverse=False,reflect=False):
    a,sa=parameter(a);b,sb=parameter(b[::-1] if reverse else b)
    t=np.unique(np.r_[sa,sb]);h=np.diff(t)
    x=sample(a,sa,t)@np.array([1,1j]);y=sample(b,sb,t)@np.array([1,1j]);y=y.conj() if reflect else y
    mx=np.sum(h*(x[:-1]+x[1:])*.5);my=np.sum(h*(y[:-1]+y[1:])*.5)
    zx,zy=x-mx,y-my;den=float(integral(zy,zy.conj(),h).real)
    c=integral(zx,zy.conj(),h)/den
    if abs(c)<1e-12:return None
    tr=mx-c*my;d=x-(c*y+tr);rms=float(np.sqrt(max(0.,integral(d,d.conj(),h).real)))
    r=-1 if reflect else 1
    matrix=[c.real,-r*c.imag,c.imag,r*c.real,tr.real,tr.imag]
    return {'matrix':matrix,'reverse':bool(reverse),'reflect':bool(reflect),'scale':float(abs(c)),'rms':rms,'maximum':float(np.max(abs(d))),'breakpoints':len(t)}


def transform_points(x,m):return np.asarray(x)@np.array(m[:4]).reshape(2,2).T+np.array(m[4:])


def fits(a,b):
    return [z for r in (False,True) for f in (False,True) if (z:=fit(a,b,r,f)) is not None]


def tree_paths(g,max_paths=16):
    x,e=g['points'],g['edges'];n=len(x)
    if n<2 or len(e)!=n-1:return None,'not a nontrivial tree'
    degree=np.bincount(e.ravel(),minlength=n);leaves=np.flatnonzero(degree==1)
    length=np.linalg.norm(x[e[:,0]]-x[e[:,1]],axis=1);i,j=e.T
    mat=csr_matrix((np.r_[length,length],(np.r_[i,j],np.r_[j,i])),shape=(n,n));d,prev=dijkstra(mat,indices=leaves,return_predecessors=True,directed=False)
    q=d[:,leaves];diam=float(q.max());pairs=np.argwhere(np.triu(abs(q-diam)<=1e-10,1));paths=[]
    if not np.isfinite(diam) or not len(pairs):return None,'disconnected tree'
    if len(pairs)>max_paths:return None,'too many tied diameter paths'
    for a,b in pairs:
        src=int(leaves[a]);v=int(leaves[b]);ids=[v]
        while v!=src:
            v=int(prev[a,v]);ids.append(v)
        paths.append(x[ids[::-1]])
    return paths,None


def inscribed_mass(p,path):
    # Sampled disks underfill; no unsupported inference about omitted ink.
    d=arc(path);t=np.unique(np.r_[d,np.linspace(0,d[-1],max(2,int(np.ceil(d[-1]/.0125))+1))]);z=sample(path,d,t)
    points=S.points(z);rad=S.distance(points,p.boundary);disks=S.buffer(points,np.maximum(0.,rad-1e-11),quad_segs=8)
    return float(S.union_all(disks).intersection(p).area/p.area)


def descriptor(p):
    p=canonical(p).p;raw=describe(p,.025,extractor=intrinsic)
    if raw['status']!='ok':return {'status':'unavailable','reason':raw['reason']}
    if raw['topology']!=(1,0):return {'status':'unavailable','reason':'non-tree topology','topology':raw['topology']}
    g=prune(raw,.025);paths,err=tree_paths(g)
    if err:return {'status':'unavailable','reason':err,'topology':raw['topology']}
    return {'status':'ok','polygon':p,'raw':raw,'graph':g,'paths':paths,'path_mass':[inscribed_mass(p,q) for q in paths],'path_share':[float(arc(q)[-1]/g['retained_length']) for q in paths]}


def mapped_graph(g,m):return {'points':transform_points(g['points'],m),'edges':g['edges']}


def compare(a,b,graph=True,route=False):
    if a['status']!='ok' or b['status']!='ok':return {'status':'unavailable','a':a.get('reason'),'b':b.get('reason')}
    all_fits=[]
    for i,p in enumerate(a['paths']):
        for j,q in enumerate(b['paths']):
            for z in fits(p,q):
                z.update(a_path=i,b_path=j,symmetric_rms=max(z['rms'],z['rms']/z['scale']),symmetric_max=max(z['maximum'],z['maximum']/z['scale']))
                all_fits.append(z)
    if not all_fits:return {'status':'unavailable','reason':'degenerate fit'}
    # Both original normalized frames matter; a small fitted scale cannot hide a miss.
    z=min(all_fits,key=lambda v:(v['symmetric_rms'],v['symmetric_max']));m=z['matrix'];s=z['scale'];pa,pb=a['polygon'],A.affine_transform(b['polygon'],m);i,j=z['a_path'],z['b_path']
    z.update(status='witness',principal_path_share=[a['path_share'][i],b['path_share'][j]],principal_ink_share=[a['path_mass'][i],b['path_mass'][j]],raw_graph_length=[float(a['raw']['length'].sum()),float(b['raw']['length'].sum())],retained_graph_length=[a['graph']['retained_length'],b['graph']['retained_length']],native_common_ink_loss=float(1-pa.intersection(pb).area/max(pa.area,pb.area)),candidates=len(all_fits))
    if graph:
        g=a['graph'];h=mapped_graph(b['graph'],m)
        tol=[.025,.05,.10];z['support']=[directed_bounds(g,h,tol,.00625),directed_bounds(h,g,[x*s for x in tol],.00625*s)]
        if route:
            z['routes']=routes(compress(g['points'],g['edges']),compress(h['points'],h['edges']),.05*min(1.,s),max_states=5000,max_routes=1000,time_limit=.25)
    return z
