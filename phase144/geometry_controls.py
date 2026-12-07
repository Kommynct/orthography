"""Use the exact coverage operation of phase132.Canvas, no previous glyph seeds."""
from pathlib import Path
import json
import numpy as np
import shapely as S
from shapely.geometry import Polygon,Point
from observer import extract,distances,set_weights
from boundary import support,boundary_distance,transport
from set_risk import SetRisk,shadow

# Standalone exact equivalent of Phase132 Canvas.raster for reproducible local
# tests; repo bridge accepts Phase132 Canvas unchanged by duck typing.
class Canvas:
    def __init__(self,w,h,scale):
        self.w,self.h,self.scale=w,h,scale;self.shape=(h*scale,w*scale)
        y,x=np.indices(self.shape);self.x=x/scale;self.y=y/scale
        self.cells=S.box(self.x.ravel(),self.y.ravel(),self.x.ravel()+1/scale,self.y.ravel()+1/scale);self.domain=S.box(0,0,w,h)
    def raster(self,g):
        a=np.zeros(self.shape)
        if not g.is_empty:
            l,t,r,b=g.bounds;m=(self.x+1/self.scale>l)&(self.x<r)&(self.y+1/self.scale>t)&(self.y<b)
            a[m]=S.area(S.intersection(self.cells[m.ravel()],g))*self.scale**2
        return np.clip(a,0,1)

def main():
    # Geometry fixtures only: distinct topologies and explicit ambiguous rival.
    a=Point(6,7).buffer(3.4,quad_segs=48);b=Point(9,16).buffer(2.1,quad_segs=48);two=a.union(b);disk=Point(7,12).buffer(5,quad_segs=48);ring=disk.difference(Point(7,12).buffer(2.7,quad_segs=48));cross=S.box(6,3,8,21).union(S.box(2,10,12,14));base=[two,a,ring,disk,cross];obs=[];audit={}
    for s in (2,4):
        c=Canvas(14,24,s);x=c.raster(two);y=c.raster(a);z=c.raster(b);full=extract(x,s);half=extract(.5*x,s);blank=extract(np.zeros(c.shape),s);w=set_weights([full,extract(y,s)])[0]
        edge=support(x,s);edgehalf=support(.5*x,s);assert abs(half.ink-.5*full.ink)<1e-12 and abs(edgehalf[1]-.5*edge[1])<1e-12
        assert np.max(distances(full,full,w))<1e-10 and np.max(boundary_distance(edge,edge))<1e-8
        assert np.max(abs(distances(extract(x*1e-7,s),full,w)-distances(blank,full,w)))<1e-6
        # One weak part's survival vs genuine absence, target and rival both visible.
        v=[]
        for f in (1.,.75,.5,.25,.0):
            q=y+f*z;u=extract(q,s);t=support(q,s);r1=extract(y,s);e1=support(y,s);d=distances(u,r1)-distances(u,full);e=boundary_distance(t,e1)-boundary_distance(t,edge);v.append({'contrast':f,'region_margin':d.tolist(),'boundary_margin':e.tolist()})
        audit[str(s)]={'parts':[len(p.mass) for p in full.levels],'fade':v,'uniform_mass':[full.ink,half.ink],'edge_mass':[edge[1],edgehalf[1]]};obs.append(SetRisk(c))
    # Exact signed edit includes a connected growth (merge), a cut (new hole),
    # and width of a cross branch. Test as whole-state transaction, never admit.
    q=[two.union(S.box(6.5,8,8.3,16)),a,ring,disk.difference(Point(6,11).buffer(1.0,quad_segs=32)),cross.union(S.box(4,7,6.2,9))];assert all(g.is_valid for g in q)
    audit['signed_shadow']=shadow(base,q,obs);audit['topology_before']=[[len(S.get_parts(g)),sum(len(p.interiors) for p in S.get_parts(g))] for g in base];audit['topology_after']=[[len(S.get_parts(g)),sum(len(p.interiors) for p in S.get_parts(g))] for g in q]
    Path(__file__).with_name('controls.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(audit),flush=True)
if __name__=='__main__':main()
