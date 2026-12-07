"""Automatic multiscale part correspondence, provisional engineering observer."""
from dataclasses import dataclass
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, label
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from skimage.morphology import h_maxima
from skimage.segmentation import watershed

LEVELS=(.45,1.1,2.2)
@dataclass
class Parts:
    mass:np.ndarray
    pos:np.ndarray
    local:np.ndarray
    relation:np.ndarray

@dataclass
class Observation:
    levels:tuple
    ink:float
    edge:float


def extract(image,scale,height=24):
    a=np.asarray(image,dtype=float)
    if a.ndim!=2 or not np.isfinite(a).all() or a.min()<0 or a.max()>1+1e-9:raise ValueError('coverage')
    # Positive geometric coverage proposes support, not an intensity cutoff.
    a=np.pad(a,int(np.ceil(3*scale))+2);y,x=np.indices(a.shape);xy=np.stack((x,y),-1)/scale/height;xy-=(np.array(a.shape[::-1])-1)/2/scale/height
    support=a>0;area=1/scale**2/height**2;ink=float(a.sum()*area)
    blur=gaussian_filter(a,.55*scale);gy,gx=np.gradient(blur,1/scale);edge=np.hypot(gx,gy)*area*height
    if not support.any():return Observation((),0.,0.)
    dt=distance_transform_edt(support)/scale;conn,_=label(support);indices=distance_transform_edt(~support,return_distances=False,return_indices=True)
    partitions=[]
    for prominence in LEVELS:
        seeds,n=label(h_maxima(dt,prominence)&support)
        for k in range(1,int(conn.max())+1):
            m=conn==k
            if not np.any(seeds[m]):
                i=np.argmax(np.where(m,dt,-1));n+=1;seeds.flat[i]=n
        regions=watershed(-dt,seeds,mask=support);ext=regions[tuple(indices)]
        mass=[];positions=[];features=[]
        for k in np.unique(regions[support]):
            m=regions==k;v=a[m];p=xy[m];w=v/v.sum();center=w@p;d=p-center;cov=(d*w[:,None]).T@d
            e=ext==k;ang=np.arctan2(gy[e],gx[e]);ew=edge[e]
            orient=np.array([np.sum(ew*np.cos(2*j*ang)) for j in (1,2)]+[np.sum(ew*np.sin(2*j*ang)) for j in (1,2)])/max(ew.sum(),1e-15)
            ms=v.sum()*area
            local=np.r_[np.sqrt(np.maximum(cov.diagonal(),0))*4,cov[0,1]*16,np.sum(w*d[:,0]**3)*64,np.sum(w*d[:,1]**3)*64,orient*.25,np.log1p(ew.sum()/max(ms,1e-15))*.08]
            mass.append(ms);positions.append(center);features.append(local)
        mass=np.array(mass);pos=np.array(positions);local=np.array(features);assert abs(mass.sum()-ink)<1e-12
        delta=pos[None,:,:]-pos[:,None,:];r=np.linalg.norm(delta,axis=-1);ang=np.arctan2(delta[:,:,1],delta[:,:,0]);other=~np.eye(len(pos),dtype=bool)
        radial=np.exp(-.5*((r[:,:,None]-np.array([.15,.4,.75]))/.16)**2);angular=np.exp(2*np.cos(ang[:,:,None]-np.arange(8)*np.pi/4));angular/=angular.sum(-1,keepdims=True)
        rel=np.einsum('ijr,ija,j,ij->ira',radial,angular,mass,other).reshape(len(pos),-1)*4
        partitions.append(Parts(mass,pos,local,rel))
    return Observation(tuple(partitions),ink,float(edge.sum()))


def affinity(a,b,rel):
    d=cdist(a.pos,b.pos,'sqeuclidean')*12+cdist(a.local,b.local,'sqeuclidean')*3
    if rel:d+=cdist(a.relation,b.relation,'sqeuclidean')*8
    return np.exp(-d)


def match(a,b,rel=False,weights=None):
    # Optional exclusive assignment: all credits nonnegative, so adding zero
    # credit matches is equivalent to leaving those regions unmatched.
    credit=np.minimum(a.mass[:,None],b.mass[None,:])*affinity(a,b,rel)
    w=np.ones(len(b.mass)) if weights is None else weights
    i,j=linear_sum_assignment(credit*(1+w[None,:]),maximize=True)
    query=a.mass.sum()-credit[i,j].sum();missing=(b.mass*w).sum()-(credit[i,j]*w[j]).sum()
    return max(0.,float(query)),max(0.,float(missing))


def set_weights(refs):
    out=[]
    for j,b in enumerate(refs):
        levels=[]
        for k,v in enumerate(b.levels):
            common=np.zeros(len(v.mass))
            for i,a in enumerate(refs):
                if i!=j and a.levels:
                    u=a.levels[k];s=affinity(u,v,True)*np.minimum(1,u.mass[:,None]/v.mass[None,:]);common=np.maximum(common,s.max(0))
            levels.append(.25+.75*(1-common))
        out.append(tuple(levels))
    return out


def distances(a,b,weights=None):
    if not a.levels or not b.levels:
        
        d=abs(a.ink-b.ink)
        c=np.mean([np.dot(v.mass,w) for v,w in zip(b.levels,weights)]) if not a.levels and b.levels and weights is not None else d
        return np.array([d,d,c])
    local=[];relation=[];conditioned=[]
    for i,(u,v) in enumerate(zip(a.levels,b.levels)):
        local.append(sum(match(u,v)));relation.append(sum(match(u,v,True)));conditioned.append(sum(match(u,v,True,None if weights is None else weights[i])))
    return np.array([np.mean(local),np.mean(relation),np.mean(conditioned)])
