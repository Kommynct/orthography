"""Spatially supported morphological persistence. Engineering diagnostic only."""
from pathlib import Path
import sys
import numpy as np
import shapely as S
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.signal import resample
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'phase133'))
from events import whiten, moments
from shapely.affinity import affine_transform
from shapely.geometry import Polygon
from invariant import Equivalent

RADII = (.20, .40, .70, 1., 1.35, 1.75, 2.30)


def partition(g, radii=RADII):
    """Allocate each supported location once; snap only overlay precision."""
    step=1e-8
    def polygonal(q):
        if q.geom_type in ('Polygon','MultiPolygon'):return q
        def flatten(p):
            if p.geom_type=='Polygon' and not p.is_empty:yield p
            elif hasattr(p,'geoms'):
                for x in p.geoms:yield from flatten(x)
        a=S.union_all(list(flatten(q)),grid_size=step)
        assert abs(a.area-q.area)<1e-8
        return a if not a.is_empty else Polygon()
    def diff(a,b):return polygonal(S.difference(a,b,grid_size=step))
    def inter(a,b):return polygonal(S.intersection(a,b,grid_size=step))
    def join(a,b):return polygonal(S.union(a,b,grid_size=step))
    g0=g;g=S.set_precision(g,step)
    if abs(g0.area-g.area)>1e-6:raise ValueError('overlay precision changes area')
    h=g.convex_hull;op=cl=g
    ink,gap,corrections=[],[],[]
    for r in radii:
        a=g.buffer(-r,quad_segs=16).buffer(r,quad_segs=16)
        b=inter(g.buffer(r,quad_segs=16).buffer(-r,quad_segs=16),h)
        corrections.append((diff(a,op).area,diff(cl,b).area))
        a=inter(a,op);b=inter(join(b,cl),h)
        ink.append(diff(op,a));gap.append(diff(b,cl));op,cl=a,b
    ink.append(op)
    holes=diff(S.union_all([Polygon(r) for p in S.get_parts(g) for r in p.interiors],grid_size=step),g)
    gap.append(diff(holes,cl));excluded=diff(diff(h,cl),holes).area
    areas=np.array([[p.area for p in ink],[p.area for p in gap]])
    expected=np.array([g.area,h.area-g.area-excluded])
    assert np.allclose(areas.sum(1),expected,rtol=1e-7,atol=1e-7),(areas.sum(1),expected)
    return [ink,gap],areas,np.array(corrections),float(excluded)


class Persistence:
    def __init__(self, pixels=72, angles=72, extent=6., sigma=.25, offsets=(0., -.16, .16)):
        self.pixels, self.angles, self.extent = pixels, angles, extent
        self.sigma, self.offsets = sigma, offsets
        step = 2*extent/pixels
        self.step = step
        x = (np.arange(pixels)+.5)*step-extent
        self.X, self.Y = np.meshgrid(x,x)
        nr = pixels//2
        dr = extent/nr
        r = (np.arange(nr)+.5)*dr
        theta = np.arange(angles)*2*np.pi/angles
        xx = r[:,None]*np.cos(theta)
        yy = r[:,None]*np.sin(theta)
        self.coord = np.stack(((yy+extent)/step-.5,(xx+extent)/step-.5))
        self.weight = np.sqrt(r[:,None]*dr*2*np.pi/angles)
        self.cache, self.pairs = {}, {}
        self.template_cache = {}
        self.own_cache = {}
        self.eq = Equivalent()

    def field(self, g, registered=False):
        if g.is_empty:
            z = np.zeros((2,len(RADII)+1,self.pixels//2,self.angles), np.float32)
            return z, {'areas':[[0.]*(len(RADII)+1)]*2, 'mass_error':[0.,0.], 'overflow':0., 'nesting':0., 'excluded_gap':0.}
        z = g if registered else whiten(g)
        bands, areas, corrections, excluded = partition(z)
        # Explicit out-of-domain mass; never silently discard it.
        support = S.union_all([p for band in bands for p in band])
        circle = S.Point(0,0).buffer(self.extent-3*self.sigma, quad_segs=128)
        overflow = support.difference(circle).area
        # Midpoint sampling on a numerical quadrature grid, not a shape restriction.
        v = np.array([[S.contains_xy(p,self.X,self.Y) for p in band] for band in bands],dtype=np.float32)
        assert v.sum((0,1)).max() <= 1
        sample = v.sum((1,2,3))*self.step**2
        mass_error = sample-areas.sum(1)
        v = gaussian_filter(v,(0,0,self.sigma/self.step,self.sigma/self.step), mode='constant')
        v = gaussian_filter1d(v,.8,axis=1,mode='reflect')
        # One common alignment for every ink and gap band; no per-channel unit normalization.
        p = np.stack([map_coordinates(x,self.coord,order=1,mode='constant') for x in v.reshape(-1,*v.shape[-2:])])
        p = (p*self.weight).reshape(2,len(RADII)+1,*self.coord.shape[1:]).astype(np.float32)
        return p, {'areas':areas.tolist(),'mass_error':mass_error.tolist(),'overflow':float(overflow),'nesting':float(corrections.sum()),'excluded_gap':excluded}

    def observations(self,g):
        if g.is_empty:return [g]
        _,mu,cov=moments(g);e,U=np.linalg.eigh(cov);T=(U*(1/np.sqrt(e)))@U.T;t=-T@mu
        transform=[*T.ravel(),*t];z=affine_transform(g,transform);q=[z]
        q.extend(z.buffer(r,quad_segs=16) for r in self.offsets[1:])
        for p in S.get_parts(g):
            if p.buffer(-.4).is_empty and not g.difference(p).is_empty:
                h=g.difference(p)
                q.extend([affine_transform(h,transform),whiten(h)])
        return q

    def descriptor(self,g):
        key=S.to_wkb(g)
        if key not in self.cache:
            fields,stats=zip(*(self.field(q,registered=True) for q in self.observations(g)))
            f=np.stack(fields)
            fft=np.fft.rfft(f,axis=-1)
            energy=np.square(f).sum((2,3,4),dtype=np.float64)
            # Reversal is an exact reflection of angular samples.
            self.cache[key]=(fft,energy,stats)
        return key,self.cache[key]

    def templates(self,g):
        k=S.to_wkb(g)
        if k not in self.template_cache:
            z=whiten(g)
            f=np.stack([self.field(x,registered=True)[0] for x in [z.buffer(-.08,quad_segs=16),z.buffer(.08,quad_segs=16)]])
            _,a=self.descriptor(g)
            self.template_cache[k]=(np.concatenate((a[0][:1],np.fft.rfft(f,axis=-1))),np.concatenate((a[1][:1],np.square(f).sum((2,3,4),dtype=np.float64))),None)
        return self.template_cache[k]

    def distance(self,a,b):
        f,n,_=a;g,m,_=b
        nangle=self.angles
        # One rotation, reflection and thickness for all bands and both signs.
        all_d=[];all_align=[]
        for i,t in enumerate(g):
            corr=[]
            for flip in (False,True):
                v=t.conj() if flip else t
                z=np.sum(f.conj()*v[None],axis=(2,3),dtype=np.complex128)
                c=np.fft.irfft(z,n=nangle,axis=-1)
                c=resample(c,nangle*4,axis=-1)
                corr.append(c)
            corr=np.stack(corr,axis=1)
            total=corr.sum(2)
            idx=np.argmax(total.reshape(len(f),-1),axis=1)
            rows=np.arange(len(f));flip,ang=np.divmod(idx,nangle*4)
            cross=corr[rows,flip,:,ang]
            cross=np.minimum(cross,np.sqrt(n*m[i]))
            all_d.append(np.maximum(n+m[i]-2*cross,0.))
            all_align.append(np.column_stack((np.full(len(f),i),flip,ang)))
        d=np.stack(all_d,axis=1);align=np.stack(all_align,axis=1)
        k=d.sum(-1).argmin(1);r=np.arange(len(f))
        return d[r,k],align[r,k]

    def pair(self,g,h):
        k,a=self.descriptor(g);l,b=self.descriptor(h)
        if (k,l) not in self.pairs:
            d,align=self.distance(a,self.templates(h))
            if k not in self.own_cache:self.own_cache[k]=self.distance(a,self.templates(g))[0]
            selfd=self.own_cache[k]
            margin=d-selfd;v=margin.sum(1);i=int(np.argmin(v))
            self.pairs[k,l]=(float(d[0].sum()),float(v[i]),margin[i].tolist(),i,align[i].tolist())
        return self.pairs[k,l]

    def matrix(self,gs):
        m=np.full((2,len(gs),len(gs)),np.inf)
        for i,g in enumerate(gs):
            for j,h in enumerate(gs):
                if i!=j:m[:,i,j]=self.pair(g,h)[:2]
        return m

    def affine_overlap(self,gs):
        return self.eq.matrix([whiten(g) for g in gs])
