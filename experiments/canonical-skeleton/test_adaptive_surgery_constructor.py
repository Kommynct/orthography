import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import adaptive_surgery_constructor as q
import measured_topology_constructor as mt
import joint_axis_restoration as a
import constructive_information as c
import structural_restoration as sr
import affine_region_exchange as affine

def graph(points,edges):
    return a.Graph(np.column_stack((np.asarray(points,float),np.full(len(points),1.1))),
                   tuple(edges),np.zeros((len(edges),2,2)))

class ConstantInformation:
    def score(self,p,w=None):
        return np.ones(len(a.CHANNELS)) if w is not None else np.ones(len(p))

class Tests(unittest.TestCase):
    def test_translation_only_pose_and_actual_mass_parity(self):
        g=graph([[8.,13.5],[18.,13.5]],[(0,1)])
        d=a.describe(g)
        masses=q.distributions(g,d)
        self.assertEqual(len(masses),8)
        expected=[d["quality"]["ink_center"],d["quality"]["generated_axis"]["center"],
                  *d["quality"]["axes"].values()]
        for (p,w,L),z in zip(masses,expected):
            self.assertAlmostEqual(sr.center_rows(p,w,a.ADV)["peripheral_excess"],
                                   z["peripheral_excess"],places=12)
        h,rec=q.placement(g,d)
        self.assertIsNotNone(h)
        self.assertLess(max(rec["predicted"]),max(rec["before"]))
        self.assertEqual(h.edges,g.edges)
        np.testing.assert_array_equal(h.handles,g.handles)
        np.testing.assert_array_equal(h.nodes[:,2],g.nodes[:,2])
        np.testing.assert_allclose(h.nodes[:,:2]-g.nodes[:,:2],
                                   np.tile(rec["delta"],(len(g.nodes),1)))
        self.assertAlmostEqual(a.arc_data(g)[1].sum(),a.arc_data(h)[1].sum(),places=10)
        self.assertLess(affine.distance(affine.transform(a.region(g),np.eye(2),rec["delta"]),
                                        a.region(h)),1e-6)

    def test_new_free_branch_and_exact_split(self):
        g=graph([[7.,12.],[17.,12.]],[(0,1)])
        h,i=q.anchor(g,np.array([12.,12.]))
        self.assertEqual(len(h.edges),2)
        self.assertAlmostEqual(a.arc_data(g)[1].sum(),a.arc_data(h)[1].sum(),places=10)
        z,rec=q.free_curve(h,i,np.array([12.,8.]),ConstantInformation())
        self.assertIsNotNone(z,rec)
        self.assertTrue(a.connected(z))
        self.assertEqual(len(z.nodes),4)
        self.assertEqual(len(z.edges),3)
        self.assertEqual(sum(i in e for e in z.edges),3)
        self.assertGreaterEqual(rec["minimum_margin"],-1e-5)
        self.assertGreaterEqual(len(rec["channel_novelty"]),7)

    def test_coherent_deletion_and_reconnection(self):
        g=graph([[7.,12.],[12.,12.],[17.,12.],[12.,8.]],[(0,1),(1,2),(1,3)])
        self.assertEqual(len(q.coherent_edges(g)),3)
        h=q.remove(g,(2,))
        self.assertIsNotNone(h)
        self.assertTrue(a.connected(h))
        self.assertEqual(len(q.coherent_edges(h)),1)
        z,i=q.anchor(h,np.array([12.,12.]))
        z,rec=q.free_curve(z,i,np.array([12.,8.]),ConstantInformation())
        self.assertIsNotNone(z,rec)
        self.assertTrue(a.connected(z))
        self.assertEqual(len(q.coherent_edges(z)),3)

    def test_bridge_can_close_and_reopen_counter(self):
        g=graph([[8.,8.],[8.,16.],[16.,16.],[16.,8.]],[(0,1),(1,2),(2,3)])
        h=q.append_curve(g,0,3,np.asarray(c.line(g.nodes[0,:2],g.nodes[3,:2])))
        self.assertEqual(len(h.edges)-len(h.nodes)+1,1)
        self.assertEqual(a.v.curves.topology(a.region(h)),(1,1))
        z=q.remove(h,(3,))
        self.assertTrue(a.connected(z))
        self.assertEqual(a.v.curves.topology(a.region(z)),(1,0))

    def test_real_entrypoint_no_incumbent(self):
        with TemporaryDirectory() as root:
            out=Path(root)/"result"
            with patch.object(q.cc,"solve",return_value=(None,{"status":2})) as solve:
                q.main(str(out))
            solve.assert_called_once()
            result=json.loads((out/"summary.json").read_text())
            self.assertEqual(result["status"],"ADAPTIVE_SURGERY_CONTROLS_ONLY")
            self.assertEqual(result["birth"]["empty_identities"],4)
            self.assertFalse(result["alphabet_generated"])
            self.assertIsNone(result["final"])

if __name__=="__main__":
    unittest.main()
