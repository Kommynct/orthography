"""Explicit vector state, signed topological surgery, exact pixel-area boundary derivative."""
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import Delaunay
import shapely as S
from shapely.geometry import Polygon, MultiPolygon


class Native:
    def __init__(self, width=15, height=29):
        self.w, self.h = width, height
        y, x = np.indices((height, width))
        self.cells = S.box(x.ravel(), y.ravel(), x.ravel()+1, y.ravel()+1)
        self.domain = S.box(0, 0, width, height)
        self.meshes = [self.mesh(s) for s in (1., .75, .5)]

    def mesh(self, spacing):
        nx, ny = int(np.ceil(self.w/spacing)), int(np.ceil(self.h/spacing))
        y, x = np.meshgrid(np.linspace(0, self.h, ny+1), np.linspace(0, self.w, nx+1), indexing='ij')
        points = np.column_stack((x.ravel(), y.ravel()))
        interior = (points[:,0]>0)&(points[:,0]<self.w)&(points[:,1]>0)&(points[:,1]<self.h)
        rng = np.random.default_rng(112000+int(spacing*100))
        points[interior] += rng.uniform(-.18,.18,(interior.sum(),2))*spacing
        return points, Delaunay(points).simplices

    def render(self, g):
        if g.is_empty:
            return np.zeros((self.h,self.w))
        return S.area(S.intersection(self.cells, g)).reshape(self.h,self.w)

    def loss(self, g, target):
        return float(np.square(self.render(g)-target).sum())

    def region(self, points, simplices, values, threshold):
        values = values-threshold
        signed = values[simplices] > 0
        full = signed.all(axis=1)
        mixed = signed.any(axis=1)&~full
        polygons = list(S.polygons(points[simplices[full]])) if full.any() else []
        for tri in simplices[mixed]:
            vertices = []
            for a,b in zip(tri,np.roll(tri,-1)):
                if values[a]>0:
                    vertices.append(points[a])
                if (values[a]>0)!=(values[b]>0):
                    lo,hi = sorted((a,b))
                    t = values[lo]/(values[lo]-values[hi])
                    vertices.append(points[lo]+t*(points[hi]-points[lo]))
            if len(vertices)>=3:
                p = Polygon(vertices)
                if p.area>0:
                    polygons.append(p)
        return polygonal(S.union_all(polygons)) if polygons else Polygon()

    def surgery(self, g, residual, target, loss):
        peak = float(np.abs(residual).max())
        best, best_loss = g, loss
        for points, simplices in self.meshes:
            v = map_coordinates(residual, [points[:,1]-.5,points[:,0]-.5], order=1, mode='nearest', prefilter=False)
            for fraction in (.50,.25,.10):
                add = self.region(points,simplices,v,peak*fraction)
                cut = self.region(points,simplices,-v,peak*fraction)
                q = polygonal(g.union(add).difference(cut))
                if q.is_valid:
                    value = self.loss(q,target)
                    if value < best_loss-1e-12:
                        best,best_loss=q,value
        return best,best_loss

    def gradient(self, ring, weight):
        out = np.zeros_like(ring)
        for i,(p,q) in enumerate(zip(ring,np.roll(ring,-1,axis=0))):
            delta = q-p
            ts = [0.,1.]
            for a,d in zip(p,delta):
                if abs(d)>1e-14:
                    lo,hi = sorted((a,a+d))
                    ts.extend((k-a)/d for k in range(int(np.floor(lo))+1,int(np.ceil(hi))) if 0<(k-a)/d<1)
            ts = np.unique(ts)
            t0,t1 = ts[:-1],ts[1:]
            mid = p+((t0+t1)*.5)[:,None]*delta
            ix,iy = np.floor(mid).astype(int).T
            w = np.zeros(len(ix))
            xs = (0,-1) if abs(delta[0])<1e-14 and abs(p[0]-round(p[0]))<1e-14 else (0,)
            ys = (0,-1) if abs(delta[1])<1e-14 and abs(p[1]-round(p[1]))<1e-14 else (0,)
            for dx in xs:
                for dy in ys:
                    x,y=ix+dx,iy+dy
                    valid=(x>=0)&(x<self.w)&(y>=0)&(y<self.h)
                    w[valid]+=weight[y[valid],x[valid]]/(len(xs)*len(ys))
            normal=np.array([delta[1],-delta[0]])
            b=(t1*t1-t0*t0)*.5
            out[i]+=normal*np.dot(w,t1-t0-b)
            out[(i+1)%len(ring)]+=normal*np.dot(w,b)
        return out

    def boundary_step(self, g, target, loss):
        if g.is_empty:
            return g,loss
        rings = rings_of(g)
        weight=2*(self.render(g)-target)
        gradients=[[self.gradient(r,weight) for r in part] for part in rings]
        scale=max(float(np.linalg.norm(v,axis=1).max()) for part in gradients for v in part)
        if scale<1e-14:
            return g,loss
        for j in range(8):
            step=.5/scale/2**j
            parts=[Polygon(p[0]-step*d[0],[r-step*v for r,v in zip(p[1:],d[1:])]) for p,d in zip(rings,gradients)]
            q=MultiPolygon(parts) if len(parts)>1 else parts[0]
            if not q.is_valid or q.is_empty:
                continue
            q=polygonal(q.intersection(self.domain))
            value=self.loss(q,target)
            if value<loss-1e-12:
                return q,value
        return g,loss

    def solve(self,target,state=None,steps=8):
        target=np.asarray(target,dtype=float)
        if target.shape!=(self.h,self.w) or not np.isfinite(target).all() or target.min()<0 or target.max()>1+1e-12:
            raise ValueError('invalid native target')
        g=Polygon() if state is None else S.from_wkb(state)
        loss=self.loss(g,target)
        trace=[]
        for _ in range(steps):
            if loss<=1e-12:
                break
            before=loss
            g,loss=self.surgery(g,target-self.render(g),target,loss)
            surgery=loss<before-1e-12
            n=0
            for _ in range(8):
                q,value=self.boundary_step(g,target,loss)
                if value>=loss-1e-12:
                    break
                g,loss=q,value
                n+=1
            assert g.is_valid and loss<=before+1e-12
            trace.append({'loss':loss,'surgery':surgery,'boundary_steps':n})
            if not surgery and n==0:
                break
        return g,trace


def polygonal(g):
    if g.geom_type not in ('Polygon','MultiPolygon'):
        parts=[p for p in S.get_parts(g) if p.geom_type in ('Polygon','MultiPolygon') and not p.is_empty]
        g=S.union_all(parts) if parts else Polygon()
    return S.orient_polygons(g.simplify(0,preserve_topology=True))


def rings_of(g):
    return [[np.array(p.exterior.coords)[:-1],*(np.array(r.coords)[:-1] for r in p.interiors)] for p in S.get_parts(S.orient_polygons(g)) if not p.is_empty]
