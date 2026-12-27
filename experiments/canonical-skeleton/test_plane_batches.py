"""E17 unbatched float64 controls on fixed synthetic points only."""
import json
from time import perf_counter_ns
from unittest import TestCase

import numpy as np
from scipy import ndimage as ndi
from scipy.ndimage import gaussian_filter1d

import visible_skeleton as primary
from visible_skeleton import engine,S,transform_matrices
from witness_attribution import check,point_fields


def unbatched(points,grid,*,dtype=np.float64):
    # Translation and uniform scale normalized after each transform.
    points=np.asarray(points,dtype=float)
    if len(points)<2:raise engine.InvalidGeometry("degenerate visible skeleton")
    points=points-points.mean(0)
    xy=np.einsum("tij,nj->tni",transform_matrices(grid),points)
    radius=np.linalg.norm(xy,axis=2).max(1)
    if (radius<=1e-8).any():raise engine.InvalidGeometry("zero visible radius")
    xy=xy/radius[:,None,None]*11.75+15.75
    floor=np.floor(xy).astype(np.intp);f=xy-floor
    base=np.zeros((len(grid),S,S),dtype=dtype)
    ids=np.arange(len(grid))[:,None]
    for dx in (0,1):
        for dy in (0,1):
            weight=(f[:,:,0] if dx else 1-f[:,:,0])*(f[:,:,1] if dy else 1-f[:,:,1])
            np.add.at(base,(ids,floor[:,:,1]+dy,floor[:,:,0]+dx),weight)
    base=ndi.gaussian_filter(base,(0,1.15,1.15)).reshape(len(grid),-1)
    base/=np.maximum(np.linalg.norm(base,axis=1,keepdims=True),1e-9)
    return base


def replay(x,y,grid):
    check(len(x)>=2, "degenerate mask")
    sx,sy,mirror,angle = np.asarray(grid,float).T
    angle = np.radians(angle)
    c,s = np.cos(angle)[:,None], np.sin(angle)[:,None]
    u = (x-x.mean())*(sx*(1-2*mirror))[:,None]
    v = (y-y.mean())*sy[:,None]
    scale = 11.75/np.hypot(u,v).max(1)[:,None]
    px,py = 15.75+(u*c-v*s)*scale,15.75+(u*s+v*c)*scale
    ix,iy = px.astype(int),py.astype(int)
    fx,fy = px-ix,py-iy
    flat = 1024*np.arange(len(grid))[:,None]+32*iy+ix
    z = np.zeros(1024*len(grid))
    for offset,weight in ((0,(1-fx)*(1-fy)),(1,fx*(1-fy)),(32,(1-fx)*fy),(33,fx*fy)):
        z += np.bincount((flat+offset).ravel(),weight.ravel(),minlength=len(z))
    z = gaussian_filter1d(z.reshape(-1,32,32),1.15,axis=1)
    z = gaussian_filter1d(z,1.15,axis=2).reshape(-1,1024)
    return z/np.linalg.norm(z,axis=1)[:,None]



def cloud(n):
    t = np.linspace(-1.,1.,n)
    return np.column_stack((5.+8.*t+t*t,3.*t-7.*t**3))


class Batches(TestCase):
    timings = {}

    @classmethod
    def tearDownClass(cls):
        print("plane wall ns "+json.dumps(cls.timings,sort_keys=True),flush=True)

    def compare(self,points,grid,count=1):
        for name,old,new in (
                ("primary",lambda:unbatched(points,grid),
                    lambda:primary.point_vectors(points,grid,dtype=np.float64)),
                ("independent",lambda:replay(*points.T,grid),
                    lambda:point_fields(*points.T,grid))):
            elapsed = [[],[]]
            for step in range(count):
                outputs = [None,None]
                for i in ([1,0] if step%2 else [0,1]):
                    start = perf_counter_ns()
                    outputs[i] = (old,new)[i]()
                    elapsed[i].append(perf_counter_ns()-start)
                for field in outputs:
                    self.assertEqual(field.shape,(len(grid),1024))
                    self.assertEqual(field.dtype,np.float64)
                    self.assertTrue(np.isfinite(field).all())
                self.assertTrue(outputs[0].tobytes()==outputs[1].tobytes())
            if count>1:
                self.timings[name+str(len(points))] = dict(full=elapsed[0],batched=elapsed[1])

    def test_both_directions_and_uneven_boundaries(self):
        grid = np.array(primary.FINE,float)[::-1].copy()
        grid[64,3] += 1.25
        for n in (1,48,49,64,65,192,193):
            self.compare(cloud(33)[::-1],grid[:n])
        a = np.repeat(cloud(9),3,axis=0)
        a[2] += 1.e-10
        self.compare(a,grid[:97])

    def test_complete_ordinary_fields_performance_control(self):
        self.assertEqual(len(primary.FINE),1200)
        for size in (48,113):
            self.compare(cloud(size),primary.FINE,count=4)
