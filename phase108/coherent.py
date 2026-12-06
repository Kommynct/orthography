"""Whole-outline common-template evidence, not a fitted human confusion model.

One orientation/reflection, scale and translation per witness. Approximate FFT
proposals; exact polygon overlap and geometric tolerance evidence at witnesses.
No independently aligned parts, no missing-channel reward, no alphabet quotas.
"""
from dataclasses import dataclass
import numpy as np
from scipy import fft,ndimage
from scipy.spatial.distance import pdist
from scipy.optimize import linear_sum_assignment
import shapely as S
from shapely import affinity as A

N=64
PITCH=.05
ANGLES=np.arange(16)*2*np.pi/16
SCALES=(.8,1.,1.25)
TOLERANCES=(0.,.025,.05,.10)
Y,X=np.mgrid[:N,:N]-N//2
GRID=np.stack([Y,X],axis=0)
TRANSFORMS=np.array([(a,s,r) for a in ANGLES for s in SCALES for r in (1,-1)])


def canonical(shape):
    if shape.is_empty or not shape.is_valid or shape.area<=0:
        raise ValueError('invalid shape')
    h=S.get_coordinates(shape.convex_hull.exterior)[:-1]
    diameter=float(pdist(h).max())
    if diameter<=0:raise ValueError('zero diameter')
    c=shape.centroid
    p=A.scale(A.translate(shape,-c.x,-c.y),1/diameter,1/diameter,origin=(0,0))
    return p,diameter


def apply(p,t):
    a,s,r,x,y=map(float,t);c=np.cos(a)*s;d=np.sin(a)*s
    return A.affine_transform(p,[r*c,-d,r*d,c,x,y])


def inverse(t):
    a,s,r,x,y=map(float,t);c=np.cos(a);d=np.sin(a)
    return np.array([-r*a,1/s,r,-r*(c*x+d*y)/s,(d*x-c*y)/s])


def raster(p):
    # Only proposes transforms; native polygon evaluation never uses this grid.
    a=np.zeros((N,N),float)
    for y in (-1/3,0.,1/3):
        for x in (-1/3,0.,1/3):
            a+=S.contains_xy(p,(X+x)*PITCH,(Y+y)*PITCH)
    return a/9


def field(a):
    return ndimage.gaussian_filter(a,.65,mode='constant')


@dataclass
class Descriptor:
    polygon: object
    diameter: float
    base: np.ndarray
    base_energy: float
    variants: np.ndarray
    energies: np.ndarray


def describe(p):
    p,d=canonical(p);a=raster(p);b=field(a)
    v=[];energy=[]
    for angle,scale,reflect in TRANSFORMS:
        # Coordinates in [y,x] order, inverse of the native affine map.
        c,d0=np.cos(angle)/scale,np.sin(angle)/scale
        m=np.array([[c,-d0],[reflect*d0,reflect*c]])
        q=ndimage.affine_transform(a,m,offset=np.array([N//2,N//2])-m@np.array([N//2,N//2]),order=1,mode='constant',prefilter=False)
        q=field(q);v.append(fft.rfft2(q.astype('float32')));energy.append(np.sum(q*q))
    return Descriptor(p,d,fft.rfft2(b.astype('float32')),float(np.sum(b*b)),np.stack(v),np.array(energy))


def propose(a,b,k=3):
    c=fft.irfft2(a.base[None,:,:]*b.variants.conj(),s=(N,N),axes=(-2,-1))
    c*= (2/(a.base_energy+b.energies))[:,None,None]
    # Grid supports translations within a full normalized diameter. No circular wrap.
    sy=np.where(np.arange(N)<=N//2,np.arange(N),np.arange(N)-N)*PITCH
    valid=np.abs(sy)<=1.
    c[:,~valid,:]=-np.inf;c[:,:,~valid]=-np.inf
    scores=c.reshape(len(TRANSFORMS),-1).max(1)
    best=np.argsort(-scores,kind='stable')[:k]
    result=[]
    for j in best:
        y,x=np.unravel_index(np.argmax(c[j]),(N,N));result.append(np.r_[TRANSFORMS[j],sy[x],sy[y]])
    return result


def exact(a,b):
    inter=a.intersection(b).area
    return 2*inter/(a.area+b.area)


def refine(a,b,t):
    # Coordinate refinement is alignment search, not glyph synthesis.
    t=t.copy();p=apply(b,t);best=exact(a,p)
    for step in (1.,.5,.25):
        for dim,delta in ((0,np.pi/16),(1,.10),(3,.05),(4,.05)):
            proposals=[]
            for s in (-1,1):
                q=t.copy();q[dim]+=s*step*delta
                if not .65<=q[1]<=1.54:continue
                proposals.append((exact(a,apply(b,q)),q))
            if proposals:
                score,q=max(proposals,key=lambda x:x[0])
                if score>best+1e-12:t,best=q,score
    return best,t


def components(p):return list(p.geoms) if p.geom_type=='MultiPolygon' else [p]

def holes(p):return [S.Polygon(r) for part in components(p) for r in part.interiors]


def region_evidence(a,b):
    # One-to-one assignment at already fixed alignment; no per-part transforms.
    if not a and not b:return [None,None,None,None]
    aa=sum(p.area for p in a);bb=sum(p.area for p in b)
    mat=np.array([[p.intersection(q).area for q in b] for p in a]).reshape(len(a),len(b))
    i,j=linear_sum_assignment(mat,maximize=True);shared=float(mat[i,j].sum())
    # Report unexplained absolute areas as well as fractional similarity.
    return [2*shared/(aa+bb),aa-shared,bb-shared,int(np.sum(mat[i,j]>0))]


def evidence(a,b,scale=1.):
    overlap=exact(a,b);out={'dice':float(overlap)}
    # One coherent transform for all radii. Unmatched original ink kept separately.
    residual=[];boundary=[]
    for radius in TOLERANCES:
        r=radius*np.sqrt(scale)
        x=b if r==0 else b.buffer(r,quad_segs=12)
        y=a if r==0 else a.buffer(r,quad_segs=12)
        residual.append([max(0.,1-a.intersection(x).area/a.area),max(0.,1-b.intersection(y).area/b.area)])
        boundary.append([a.boundary.difference(x).length/a.boundary.length,b.boundary.difference(y).length/b.boundary.length])
    out['unmatched']=residual
    out['near']=float(1-np.mean(np.max(residual,axis=1)))
    out['boundary_unmatched']=boundary
    # Zero-radius line-on-line containment is numerically ill-conditioned.
    # Retain it as raw evidence, but exclude it from positive-tolerance summary.
    out['boundary_near']=float(1-np.mean(np.max(boundary[1:],axis=1)))
    out['component']=region_evidence(components(a),components(b))
    out['hole']=region_evidence(holes(a),holes(b))
    return out


def compare(a,b,k=3,do_refine=True):
    # Bidirectional proposal union so direction of comparison cannot select
    # a different alignment merely from transform parameterization.
    p=[*propose(a,b,k),*[inverse(t) for t in propose(b,a,k)]]
    q=[(exact(a.polygon,apply(b.polygon,t)),t) for t in p]
    _,t=max(q,key=lambda x:x[0])
    if do_refine:
        # Refine both coordinate frames; keep the same final transform for all evidence.
        q=[refine(a.polygon,b.polygon,t)]
        z,u=refine(b.polygon,a.polygon,inverse(t));q.append((z,inverse(u)))
        _,t=max(q,key=lambda x:x[0])
    e=evidence(a.polygon,apply(b.polygon,t),t[1]);e['transform']=t.tolist()
    return e
