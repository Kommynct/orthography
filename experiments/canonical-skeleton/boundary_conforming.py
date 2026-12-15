"""Boundary-conforming signed reconstruction, independent of glyph identity.

A scalar field sampled only at mesh vertices cannot determine every boundary
crossing. Partition explicit contour linework, classify the resulting faces
with a sign oracle, and union positive faces at common numerical precision.
This is boundary-informed construction, not an inverse scalar-field solver.
"""
import numpy as np
import shapely as S
from shapely.geometry import LineString, Polygon

import vector_topology_constructor as v

def reconstruct(lines,positive,*,spacing=2.,precision=1e-9):
    if not np.isfinite(spacing) or spacing<=0 or not np.isfinite(precision) or precision<=0:
        raise ValueError("invalid contour partition parameters")
    lines=list(lines)
    if not lines:return Polygon()
    bounds=np.array([line.bounds for line in lines])
    if not np.isfinite(bounds).all():raise ValueError("invalid contour bounds")
    lo=np.floor(bounds[:,:2].min(0)/spacing)*spacing-spacing
    hi=np.ceil(bounds[:,2:].max(0)/spacing)*spacing+spacing
    # Every closed contour and internal crossing is an arrangement edge,
    # including features entirely between grid vertices. Grid edges only
    # partition faces, not approximate their boundaries.
    x0,y0=lo;x1,y1=hi
    lines.extend(LineString([(x,y0),(x,y1)]) for x in np.arange(x0,x1+spacing*.5,spacing))
    lines.extend(LineString([(x0,y),(x1,y)]) for y in np.arange(y0,y1+spacing*.5,spacing))
    noded=S.union_all(lines,grid_size=precision)
    faces=S.get_parts(S.polygonize(S.get_parts(noded)))
    if not len(faces):raise ValueError("contour arrangement has no faces")
    points=S.get_coordinates(S.point_on_surface(faces))
    signs=np.asarray(positive(points),bool)
    if signs.shape!=(len(faces),):raise ValueError("invalid sign oracle shape")
    return v.polygonal(S.union_all(faces[signs],grid_size=precision)) if signs.any() else Polygon()

def winding_sign(rings,points):
    points=np.asarray(points,float);w=np.zeros(len(points),int)
    x,y=points.T
    for ring in rings:
        for p,q in zip(ring,np.roll(ring,-1,axis=0)):
            cross=(q[0]-p[0])*(y-p[1])-(x-p[0])*(q[1]-p[1])
            w+=((p[1]<=y)&(q[1]>y)&(cross>0)).astype(int)
            w-=((p[1]>y)&(q[1]<=y)&(cross<0)).astype(int)
    return w!=0

def cubic_region(contours,*,tol=.004,spacing=2.,precision=1e-9):
    # Arbitrary number of closed cubic paths with independent orientations.
    # No shape family, fixed vertex count, minimum component area or quota.
    rings=[]
    for contour in contours:
        z=np.asarray(contour,float)
        if z.ndim!=3 or z.shape[1:]!=(4,2) or not len(z) or not np.isfinite(z).all():
            raise ValueError("invalid cubic contour")
        if not np.allclose(z[:,-1],np.roll(z[:,0],-1,axis=0),rtol=0,atol=1e-10):
            raise ValueError("open cubic contour")
        ring=np.concatenate([v.curves.flatten(p,tol)[:-1] for p in z])
        if len(ring)<3:raise ValueError("degenerate cubic contour")
        rings.append(ring)
    lines=[LineString(np.vstack((p,p[0]))) for p in rings]
    return reconstruct(lines,lambda pts:winding_sign(rings,pts),spacing=spacing,precision=precision)
