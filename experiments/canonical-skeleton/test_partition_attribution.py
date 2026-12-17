import unittest

import numpy as np

import partition_attribution as p


class AttributionTests(unittest.TestCase):
    def test_original_edge_spacing(self):
        for hard in (False,True):
            line = p.f.panel(hard)[1]
            child,proof = p.f.replay(line,p.f.recipe(line,hard))
            direct,once,joined,grid = p.clouds(child,proof["segments"])
            self.assertEqual(len(direct)-len(once),2 if hard else 1)
            for points in (joined,grid):
                np.testing.assert_allclose(points,p.a.axis_points(line.graph),atol=1e-10,rtol=0)

    def test_keep_original_incidence(self):
        fork = p.f.panel(False)[2]
        child,proof = p.f.replay(fork,[[0,.5]])
        for cloud in p.clouds(child,proof["segments"]):
            self.assertEqual(np.all(cloud == [12.,12.],axis=1).sum(),3)
        with self.assertRaises(ValueError):
            p.clouds(child,proof["segments"][:-1])
        with self.assertRaises(ValueError):
            p.clouds(child,proof["segments"][:-1]+[(0,.4,1.)])

    def test_sample_children(self):
        for i,parent in enumerate(p.f.panel(True)):
            child,proof = p.f.replay(parent,p.f.recipe(parent,True))
            changed = p.f.perturb(child,i,True)
            source = p.a.axis_points(parent.graph)
            actual = p.clouds(child,proof["segments"])[3]
            altered = p.clouds(changed,proof["segments"])[3]
            np.testing.assert_allclose(source,actual,atol=1e-10,rtol=0)
            self.assertEqual(np.array_equal(actual,altered),i in (1,3))

    def test_resolution_and_export(self):
        self.assertEqual([p.resolution(r) for r in (1.225,1.35)],[9,10])
        arch = p.d.arm(p.d.instruments(),"half")[1]
        cells,parts = p.exports(arch)
        self.assertEqual(set(cells),set(p.CELLS[1:]))
        self.assertTrue(min(parts) > 1)
        self.assertEqual(p.v.path(cells["grouped-local"]),p.v.path(arch.region(.01)))
        with self.assertRaises(ValueError):
            p.exports(p.d.instruments()[1])

    def test_incident_rows_and_boundaries(self):
        table = {(i,k,u,b):np.full(487,10*u+b,dtype=float)
                 for i,k in p.d.PAIRS for u in range(2) for b in range(2)}
        self.assertEqual(p.select(table,0,1,1)[p.d.AXIS].tolist(),[1,0,0,10,10,0])
        x = np.full(2922,.74)
        y = x.copy()
        y[[0,1,488]] = np.nextafter(.74,1.)
        self.assertEqual(p.flips(x,y,p.d.AXIS),[p.d.IDS[0]])
        self.assertEqual(p.flips(y,x,~p.d.AXIS),[p.d.IDS[1],p.d.IDS[488]])
