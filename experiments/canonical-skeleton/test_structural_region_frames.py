import unittest
import numpy as np
from shapely.geometry import Polygon, box

import affine_region_exchange as affine
import structural_region_frames as f

class Tests(unittest.TestCase):
    def test_affine_copy_shared_frame(self):
        a=Polygon([(1,2),(7,2),(8,5),(3,9),(0,6)]).difference(box(3,4,4,5))
        M=np.array([[2.,.7],[-.6,-1.1]]);t=np.array([7.,-3.])
        b=affine.transform(a,M,t);N=np.linalg.inv(M);u=-N@t
        scale=f.global_scale([a,b])
        frames,result=f.shared_frames(a,b,{"matrix":N,"offset":u,"residual":0.},scale)
        self.assertLess(result["common_residual"],1e-8)
        self.assertLess(frames[0].region.symmetric_difference(frames[1].region).area,1e-6)
        self.assertGreater(scale,0.)

    def test_same_frame_segment_and_phase(self):
        mask=np.zeros((8,8),bool);mask[3,1:6]=True
        physical=lambda yx:np.asarray(yx)[:,::-1]+10.
        a=f.embed(mask,physical,(0.,0.),1.)
        b=f.embed(mask,lambda z:physical(z)+[.2,0.],(.2,0.),1.)
        c=f.embed(mask,lambda z:physical(z)+[0.,.2],(0.,0.),1.)
        self.assertLess(f.compare(a,b)[2],1e-9)
        self.assertAlmostEqual(f.compare(a,c)[2],.2)
        self.assertTrue(f.incidence_equivalent(a.incidence,b.incidence))
        B,W,BI,WI=f.matrices([a,b],[b,c])
        row=f.summarize(B,W,BI,WI)
        self.assertEqual(row["between_incidence"]["equal"],4)
        self.assertLess(row["separation_margin"],0.)

    def test_incidence_not_degree_histogram(self):
        def graph(edges,n=6):
            z=np.zeros((n,n),int)
            for i,j in edges:z[i,j]+=1;z[j,i]+=1
            return tuple(tuple(map(int,row)) for row in z)
        a=graph([(i,(i+1)%6) for i in range(6)])
        b=graph([(0,1),(1,2),(2,0),(3,4),(4,5),(5,3)])
        self.assertFalse(f.incidence_equivalent(a,b))
        perm=(2,5,1,0,4,3)
        c=tuple(tuple(a[i][j] for j in perm) for i in perm)
        self.assertTrue(f.incidence_equivalent(a,c))

if __name__=="__main__":unittest.main()
