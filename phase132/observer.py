"""Phase132 diagnostic only: absolute contrast, relational contours, uncertain groups.
No human probability or qualification. All lengths are native pixel units.
"""
from dataclasses import dataclass
import itertools
import numpy as np
import shapely as S
from shapely.geometry import Polygon
from scipy.ndimage import gaussian_filter, map_coordinates, shift
from scipy.optimize import linear_sum_assignment
from skimage.measure import find_contours

H=24

class Canvas:
    def __init__(self,w=14,h=H,scale=2):
        self.w,self.h,self.scale=w,h,scale
        self.shape=(h*scale,w*scale)
        y,x=np.indices(self.shape);self.x=x/self.scale;self.y=y/self.scale
        self.cells=S.box(self.x.ravel(),self.y.ravel(),self.x.ravel()+1/scale,self.y.ravel()+1/scale)
        self.domain=S.box(0,0,w,h)
    def raster(self,g):
        a=np.zeros(self.shape)
        if not g.is_empty:
            l,t,r,b=g.bounds;m=(self.x+1/self.scale>l)&(self.x<r)&(self.y+1/self.scale>t)&(self.y<b)
            a[m]=S.area(S.intersection(self.cells[m.ravel()],g))*self.scale**2
        return np.clip(a,0,1)
    def region(self,field):
        g=Polygon()
        for q in find_contours(np.pad(field,1,constant_values=-max(1,np.abs(field).max())),0):
            p=Polygon((q[:,::-1]-.5)/self.scale)
            if not p.is_valid:raise ValueError('invalid contour')
            if p.area>1e-10:g=g.symmetric_difference(p)
        return S.orient_polygons(g.intersection(self.domain))

def parts(g):
    return [p for p in S.get_parts(g) if isinstance(p,Polygon) and not p.is_empty]

@dataclass(frozen=True)
class Contour:
    hist:np.ndarray
    weight:np.ndarray
    points:np.ndarray
    signal:float

def contour(a,scale=2,n=24,sigma=.55,relative=False):
    """Fixed physical edge threshold and unnormalized contrast weights.
    Relative mode is a separate transform-equivalence diagnostic only.
    """
    im=gaussian_filter(np.pad(a,3*scale),sigma*scale,mode='constant')
    segments=[]
    for c in find_contours(im,.5):
        if not np.allclose(c[0],c[-1]):raise ValueError('open contour')
        segments.append(np.stack((c[:-1],c[1:]),1))
    if not segments:return Contour(np.zeros((n,60)),np.zeros(n),np.zeros((n,2)),0.)
    seg=np.concatenate(segments);length=np.linalg.norm(seg[:,1]-seg[:,0],axis=1)
    seg=seg[length>1e-12];length=length[length>1e-12]
    cum=np.r_[0,np.cumsum(length)];t=(np.arange(n)+.5)*cum[-1]/n;j=np.searchsorted(cum,t,side='right')-1
    p=seg[j,0]+((t-cum[j])/length[j])[:,None]*(seg[j,1]-seg[j,0]);tang=(seg[j,1]-seg[j,0])/length[j,None]
    norm=tang[:,::-1]*np.array([-1,1]);d=.85*scale*norm
    u=map_coordinates(im,(p+d).T,order=1,mode='constant');v=map_coordinates(im,(p-d).T,order=1,mode='constant')
    # Contrast is in display units, not renormalized to the strongest surviving edge.
    strength=np.clip(abs(u-v),0,1)
    if relative:strength=np.ones(n)
    delta=p[None]-p[:,None];rad=np.linalg.norm(delta,axis=2)/scale;off=~np.eye(n,dtype=bool)
    extent=rad[off].mean() if relative else H*.25
    r=np.searchsorted([.25,.5,1,2],rad/max(extent,1e-9),side='right')
    ang=np.floor((np.arctan2(delta[:,:,0],delta[:,:,1])+np.pi)*12/(2*np.pi)).astype(int)%12
    idx=r*12+ang;hist=np.stack([np.bincount(idx[i,off[i]],weights=strength[off[i]],minlength=60)/max(strength[off[i]].sum(),1e-12) for i in range(n)])
    # Each sample represents a physical amount of visible boundary, not a unit feature.
    weight=strength/n if relative else strength*(cum[-1]/scale)/(n*2*H)
    return Contour(hist,weight,(p[:,::-1]-3*scale+.5)/scale,float(weight.sum()))

def correspondence(a,b):
    # Query-supported relational evidence. Fading reduces confidence, not a
    # penalty for mismatched total perimeter/contrast between candidate identities.
    if a.signal<=1e-12:return 0.
    if b.signal<=1e-12:return a.signal
    p=a.hist[:,None];q=b.hist[None];cost=.5*np.sum((p-q)**2/(p+q+1e-15),2)
    C=a.weight[:,None]*cost
    i,j=linear_sum_assignment(C)
    return float(C[i,j].sum())

def unit_shape_context(a,b):
    # Auxiliary unweighted histogram correspondence; no fitted recognition claim.
    p=a.hist[:,None];q=b.hist[None];C=.5*np.sum((p-q)**2/(p+q+1e-15),2);i,j=linear_sum_assignment(C)
    return float(C[i,j].mean())

def all_groups(g,gaps=(0.,1.25,2.5)):
    p=parts(g);n=len(p);found=set()
    for gap in gaps:
        parent=list(range(n))
        def root(i):
            while parent[i]!=i:i=parent[i]
            return i
        for i,j in itertools.combinations(range(n),2):
            if p[i].distance(p[j])<=gap:parent[root(i)]=root(j)
        groups={}
        for i in range(n):groups.setdefault(root(i),[]).append(i)
        for inds in groups.values():
            if len(inds)<n:found.add(tuple(inds))
    return [S.union_all([p[i] for i in k]) for k in sorted(found)]

def group_masks(g,c):
    a=c.raster(g);out=[];seen=set()
    def add(m):
        if m.sum()<=1e-9 or np.sum(a-m)<=1e-9:return
        k=np.round(m,8).tobytes()
        if k not in seen:seen.add(k);out.append(m)
    for group in all_groups(g):add(c.raster(group))
    # Thin bridges must not turn two uncertain objects into one infallible one.
    # Erode exact region at several physical scales, assign original ink to the
    # nearest surviving core. These are hypothetical ownership partitions only.
    for radius in (.6,1.2):
        cores=parts(g.buffer(-radius))
        if len(cores)<2:continue
        centers=S.points(c.x.ravel()+.5/c.scale,c.y.ravel()+.5/c.scale)
        distances=np.stack([S.distance(centers,p) for p in cores]).reshape(len(cores),*c.shape)
        owner=np.argmin(distances,axis=0)
        masks=[a*(owner==i) for i in range(len(cores))]
        assert np.allclose(np.sum(masks,axis=0),a,rtol=0,atol=1e-12)
        for m in masks:add(m)
    return out

@dataclass
class Observed:
    image:np.ndarray
    core:Contour
    variants:tuple
    groups:tuple
    transforms:tuple

def observe(g,c,n=24,full=True,transforms=True):
    a=c.raster(g);s=c.scale;core=contour(a,s,n)
    def make(name,x,sigma=.55):return name,x,contour(x,s,n,sigma)
    variants=tuple(make(name,x,sigma) for name,x,sigma in (
        ('blur',a,.95),('shiftx',shift(a,(0,.65*s),order=1,mode='constant'),.55),
        ('shifty',shift(a,(.65*s,0),order=1,mode='constant'),.55),('contrast',a*.75,.55),('erosion',c.raster(g.buffer(-.4)),.55),('dilation',c.raster(g.buffer(.4).intersection(c.domain)),.55)))
    groups=[]
    if full:
        for m in group_masks(g,c):
            groups.append(make('half_group',np.clip(a-.5*m,0,1)))
            groups.append(make('lost_group',np.clip(a-m,0,1)))
            groups.append(make('shift_group',np.clip(a-m+shift(m,(0,1.1*s),order=1,mode='constant'),0,1)))
    tr=[]
    if transforms:
        # Keep orientation equivalence separate from normal recognition.
        k=max(a.shape);b=np.zeros((k,k));y=(k-a.shape[0])//2;x=(k-a.shape[1])//2;b[y:y+a.shape[0],x:x+a.shape[1]]=a
        for f in (False,True):
            for r in range(4):tr.append(contour(np.rot90(b[:,::-1] if f else b,r),s,n,relative=True))
    return Observed(a,core,variants,tuple(groups),tuple(tr))

def native_dist(x,y,sigma,scale):
    d=gaussian_filter(x-y,sigma*scale,mode='constant');return float(np.sum(d*d)/scale**2/H**2)

class SetObserver:
    """Exact set-relative decision margins; no probability calibration.
    Cached directed pair rows allow finite edits without recomputing untouched pairs.
    """
    def __init__(self,c,n=24,groups=True,transforms=True):
        self.c,self.n,self.groups,self.transforms=c,n,groups,transforms
        self.cache={};self.pairs={}
    def descriptor(self,g):
        key=S.to_wkb(g)
        if key not in self.cache:self.cache[key]=observe(g,self.c,self.n,self.groups,self.transforms)
        return key,self.cache[key]
    def pair(self,ka,kb,a,b):
        k=ka,kb
        if k in self.pairs:return self.pairs[k]
        s=self.c.scale
        nominal=correspondence(a.core,b.core)
        st=nominal;nat=native_dist(a.image,b.image,.55,s);owner=st;lost=st;worst_name='intact'
        for name,x,d in a.variants:
            v=correspondence(d,b.core)-correspondence(d,a.core)
            if v<st:st=v;worst_name=name
            # The blur test compares to a matching blur of both templates.
            sig=.95 if name=='blur' else .55
            nat=min(nat,native_dist(x,b.image,sig,s)-native_dist(x,a.image,sig,s))
        for name,x,d in a.groups:
            v=correspondence(d,b.core)-correspondence(d,a.core)
            if name=='lost_group':lost=min(lost,v)
            else:owner=min(owner,v)
        owner=min(owner,st)
        # Transform margin is relative contour cost, not an orientation classifier.
        tr=min((correspondence(a.transforms[0],d) for d in b.transforms),default=nominal)
        result=(nominal,st,nat,owner,lost,tr,worst_name);self.pairs[k]=result
        return result
    def evaluate(self,gs):
        q=[self.descriptor(g) for g in gs];n=len(q);m=np.full((6,n,n),np.inf)
        for i,j in itertools.permutations(range(n),2):m[:,i,j]=self.pair(q[i][0],q[j][0],q[i][1],q[j][1])[:6]
        return m

FAMILIES=('intact','structure','native','group','full_group_loss','transform')

def summarize(m,n):
    # Blank participates as rival; no loss/shift stress on blank target.
    out={}
    for k,name in enumerate(FAMILIES):
        a=m[k,:n];i,j=np.unravel_index(a.argmin(),a.shape);v=a.min(1)
        out[name]={'worst':float(a[i,j]),'pair':[int(i),int(j)],'wrong_rows':int((v<=0).sum()),'median_nearest':float(np.median(v))}
    return out

def sequence(gs,c):
    """Exhaustive actual full-sequence alternatives on a bounded small set.
    All templates use same contrast/advance, convolution spans cell boundaries.
    """
    x=np.stack([c.raster(g) for g in gs]);n=len(x);codes=np.array(list(itertools.product(range(n),repeat=3)))
    a=np.concatenate([x[codes[:,j]] for j in range(3)],axis=2)
    y=gaussian_filter(a,(0,.8*c.scale,.8*c.scale),mode='constant')
    t=y.reshape(len(y),-1);norm=np.sum(t*t,1);r={}
    changes=(codes[:,None]!=codes[None]).sum(2);diag=np.eye(len(codes),dtype=bool)
    for name,q in [('intact',y),('registration',shift(y,(0,0,.65*c.scale),order=1,mode='constant')),('contrast',y*.75)]:
        z=q.reshape(len(q),-1);cost=norm[None]-2*z@t.T;delta=(cost-cost.diagonal()[:,None])/c.scale**2/H**2;delta[diag]=np.inf
        one=np.where(changes==1,delta,np.inf);multi=np.where(changes>=2,delta,np.inf)
        r[name]={'one':float(one.min()),'multi':float(multi.min()),'wrong_rows':int((delta.min(1)<=0).sum()),'contexts':len(codes)}
    return r
