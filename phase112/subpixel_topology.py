"""Multi-position exact area constraints and topology edits, geometry diagnostics only."""
import numpy as np
from scipy.ndimage import map_coordinates
import shapely as S
from shapely.geometry import Polygon, MultiPolygon
from signed_region import Native, polygonal, rings_of

TRAIN=tuple((x,y) for y in (0.,-1/3,1/3) for x in (0.,-1/3,1/3))
HOLD=tuple((x,y) for y in (-1/5,1/5) for x in (-1/5,1/5))


class MultiNative(Native):
    def __init__(self,width=15,height=29,shifts=TRAIN):
        super().__init__(width,height)
        self.shifts=np.asarray(shifts,dtype=float)
        self.grid=Native(width+2,height+2)
        self.origins=self.shifts-1.
        y,x=np.indices((self.grid.h,self.grid.w))
        x=x.ravel()[None,:]+self.origins[:,0,None]
        y=y.ravel()[None,:]+self.origins[:,1,None]
        self.x,self.y=x,y
        self.shift_cells=S.box(x,y,x+1,y+1)

    def render(self,g):
        shape=(len(self.shifts),self.grid.h,self.grid.w)
        if g.is_empty:return np.zeros(shape)
        a,b,c,d=g.bounds
        mask=(self.x+1>a)&(self.x<c)&(self.y+1>b)&(self.y<d)
        area=np.zeros(self.x.shape)
        area[mask]=S.area(S.intersection(self.shift_cells[mask],g))
        return area.reshape(shape)

    def loss(self,g,target):
        return float(np.square(self.render(g)-target).sum()/len(self.shifts))

    def gradient(self,ring,weights):
        return sum((self.grid.gradient(ring-o,w) for o,w in zip(self.origins,weights)),np.zeros_like(ring))/len(self.shifts)

    def utility(self,points,residual):
        return np.mean([map_coordinates(r,[points[:,1]-o[1]-.5,points[:,0]-o[0]-.5],order=1,mode='nearest',prefilter=False) for r,o in zip(residual,self.origins)],axis=0)

    def discrete(self,g):
        # Whole component/hole edits are evaluated by the objective, never by size.
        for p in S.get_parts(g):
            if p.is_empty:continue
            yield polygonal(g.difference(p))
            for h in p.interiors:
                yield polygonal(g.union(Polygon(h)))

    def surgery(self,g,residual,target,loss):
        best,best_loss=g,loss
        def consider(q):
            nonlocal best,best_loss
            if q.is_valid:
                value=self.loss(q,target)
                if value<best_loss-1e-12:best,best_loss=q,value
        for q in self.discrete(g):consider(q)
        for points,triangles in self.meshes:
            v=self.utility(points,residual)
            peak=float(np.abs(v).max())
            if peak==0:continue
            for fraction in (.5,.25,.1):
                add=self.region(points,triangles,v,peak*fraction)
                cut=self.region(points,triangles,-v,peak*fraction)
                a=polygonal(g.union(add));c=polygonal(g.difference(cut))
                consider(a);consider(c);consider(polygonal(a.difference(cut)))
        return best,best_loss

    def solve(self,target,state=None,steps=8):
        target=np.asarray(target,dtype=float)
        if target.shape!=(len(self.shifts),self.grid.h,self.grid.w) or not np.isfinite(target).all() or target.min()<0 or target.max()>1+1e-12:raise ValueError('invalid multishift target')
        if state is None:
            g=Polygon();trace=[];terminated=False
        else:
            if not isinstance(state,dict) or set(state)!= {'wkb','trace','iteration','terminated'} or state['iteration']!=len(state['trace']):raise ValueError('invalid state')
            g=S.from_wkb(bytes.fromhex(state['wkb']));trace=[dict(row) for row in state['trace']];terminated=bool(state['terminated'])
        loss=self.loss(g,target)
        if trace and abs(trace[-1]['loss']-loss)>1e-12:raise ValueError('checkpoint target or loss mismatch')
        for _ in range(steps):
            if terminated or loss<=1e-12:
                terminated=True;break
            before=loss
            g,loss=self.surgery(g,target-self.render(g),target,loss)
            surgery=loss<before-1e-12
            n=0
            for _ in range(8):
                q,value=self.boundary_step(g,target,loss)
                if value>=loss-1e-12:break
                g,loss=q,value;n+=1
            if not g.is_valid or loss>before+1e-12:raise ValueError('invalid descent')
            trace.append({'loss':loss,'surgery':surgery,'boundary_steps':n})
            terminated=loss<=1e-12 or (not surgery and n==0)
            if terminated:break
        return g,{'wkb':g.wkb_hex,'trace':trace,'iteration':len(trace),'terminated':terminated}


def initial(g):
    return {'wkb':g.wkb_hex,'trace':[],'iteration':0,'terminated':False}
