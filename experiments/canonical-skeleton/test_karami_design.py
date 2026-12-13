import unittest
import numpy as np
from karami_design import geometry, project, held_groups, target_mapping, raw_projection, design_metadata

class Design(unittest.TestCase):
    def fixture(self):
        coords=geometry(np.arange(1,37).reshape(6,6))
        rows=[]
        for r in range(6):
            for phase,day,stim in [(6,1,1),(6,2,36),(5,np.nan,4),(7,np.nan,19),(8,np.nan,1)]:
                o,c=map(int,coords[stim]>=3)
                rows.append([r,phase,day,stim,2*o+c,np.nan,np.inf])
        return np.asarray(rows),coords

    def test_projection_ignores_response_fields(self):
        x,coords=self.fixture()
        b=np.zeros(len(x))
        d,j=project(1,x,np.array([5]),b,coords)
        self.assertEqual(d.shape,(25,11))
        self.assertEqual(j["held_readers"],1)
        self.assertEqual(j["eligible_readers"],5)
        self.assertTrue(np.all(d[d[:,3]!=6,9]==2))
        x[:,5:]=42
        np.testing.assert_array_equal(project(1,x,np.array([5]),b,coords)[0],d)

    def test_geometry_and_partition(self):
        a=geometry(np.arange(1,37).reshape(6,6,order="F"))
        np.testing.assert_array_equal(a[36],[5,5])
        self.assertEqual(held_groups(1,list(range(9))),held_groups(1,list(reversed(range(9)))))
        self.assertEqual(len(held_groups(1,list(range(9)))),3)
        with self.assertRaises(ValueError):
            geometry(np.ones((6,6)))

    def test_packed_mapping(self):
        x,coords=self.fixture()
        mapping=target_mapping(x[:,3].astype(int),x[:,4],coords)
        self.assertEqual([m["source_code"] for m in mapping],[0,1,2,3])
        x[0,4]=1
        with self.assertRaises(ValueError):
            target_mapping(x[:,3].astype(int),x[:,4],coords)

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

    def test_phase_diagnostic_and_raw_seal(self):
        x,coords=self.fixture()
        x[2,4]=0  # Near/far/test target mismatch, not a choice.
        d=raw_projection(1,x,np.array([5]),np.zeros(len(x)))
        self.assertEqual(d.shape,(30,9))
        j=design_metadata(d,coords)
        self.assertEqual(sum(v["target_mismatches"] for v in j["phase_target_parity"]),1)
        x[:,5:]=77
        np.testing.assert_array_equal(raw_projection(1,x,np.array([5]),np.zeros(len(x))),d)
