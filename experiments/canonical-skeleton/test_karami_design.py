import unittest
import numpy as np
from karami_design import geometry, project, held_groups

class Design(unittest.TestCase):
    def fixture(self):
        coords=geometry(np.arange(1,37).reshape(6,6,order="F"))
        rows=[]
        for r in range(6):
            for phase,day,stim in [(6,1,1),(6,2,36),(5,np.nan,1),(7,np.nan,36),(8,np.nan,7)]:
                rows.append([r,phase,day,stim,*map(int,coords[stim]>=3),np.nan,np.inf,-99])
        return np.asarray(rows),coords

    def test_projection_ignores_response_fields(self):
        x,coords=self.fixture()
        b=np.zeros(len(x))
        d,j=project(1,x,np.array([5]),b,coords)
        self.assertEqual(d.shape,(25,11))
        self.assertEqual(j["held_readers"],1)
        self.assertEqual(j["eligible_readers"],5)
        self.assertTrue(np.all(d[d[:,3]!=6,9]==2))
        x[:,6:]=42
        np.testing.assert_array_equal(project(1,x,np.array([5]),b,coords)[0],d)

    def test_geometry_and_partition(self):
        a=geometry(np.arange(1,37).reshape(6,6,order="F"))
        np.testing.assert_array_equal(a[36],[5,5])
        self.assertEqual(held_groups(1,list(range(9))),held_groups(1,list(reversed(range(9)))))
        self.assertEqual(len(held_groups(1,list(range(9)))),3)
        with self.assertRaises(ValueError):
            geometry(np.ones((6,6)))

    def test_bad_design_fails(self):
        x,coords=self.fixture()
        b=np.zeros(len(x))
        x[0,4]=1
        with self.assertRaises(ValueError):
            project(1,x,np.array([]),b,coords)
        x,coords=self.fixture()
        with self.assertRaises(ValueError):
            project(1,x,np.array([]),b[:-1],coords)
        x[[0,3]]=x[[3,0]]
        with self.assertRaises(ValueError):
            project(1,x,np.array([]),b,coords)
