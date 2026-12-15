import unittest
import numpy as np
from shapely.geometry import box
from shapely import affinity

import coherent_free_geometry as m
import autonomous_free_geometry as q

def line_state():
    s=q.f.State(precision=q.GRID)
    return s.insert(np.asarray(q.c.line([6.,12.],[18.,12.])),[1.1,1.1])[0]

class Tests(unittest.TestCase):
    def test_sweep_and_cut_disagreement(self):
        s=line_state()
        d=q.a.describe(s.graph,allow_disconnected=True,region_override=s.region(q.v.FINE_TOL))
        clean=m.coherence(s,d)
        self.assertLess(clean["axis"]["sweep_discrepancy"],1e-7)
        self.assertAlmostEqual(clean["axis"]["unsupported_length_fraction"],0.)
        h=s.surgery(cut=box(11.,9.,13.,15.))
        d=q.a.describe(h.graph,allow_disconnected=True,region_override=h.region(q.v.FINE_TOL))
        changed=m.coherence(h,d)
        self.assertGreater(changed["axis"]["unsupported_length_fraction"],.1)
        self.assertGreater(changed["axis"]["sweep_discrepancy"],0.)
        self.assertEqual(set(changed["axis"]["correspondence"]),set(q.VISIBLE))

    def test_reconciliation_changes_actual_region(self):
        s=q.f.State(precision=q.GRID).surgery(add=box(6.,10.,18.,14.))
        d=q.visible_description(s.region())
        self.assertIsNone(m.coherence(s,d)["axis"])
        h,record=m.reconcile(s,d,"minimized")
        self.assertTrue(h.graph.edges)
        self.assertTrue(h.added.is_empty and h.cut.is_empty)
        self.assertFalse(record["retained_old_signed_patches"])
        self.assertGreater(s.region().symmetric_difference(h.region()).area,.1)

    def test_transport_preserves_translation_and_hole(self):
        from scipy.spatial import cKDTree
        z=box(6.,6.,18.,18.).difference(box(10.,10.,14.,14.))
        p=np.array([[6.,12.],[12.,12.],[18.,12.]])
        delta=np.tile([.3,-.7],(3,1))
        h=m.transport(z,cKDTree(p),delta)
        self.assertEqual(q.v.curves.topology(h),q.v.curves.topology(z))
        self.assertLess(h.symmetric_difference(affinity.translate(z,xoff=.3,yoff=-.7)).area,1e-8)

    def test_missing_axis_not_structural_pass(self):
        def rec(present):
            axis={"unsupported_length_fraction":0.,"sweep_discrepancy":0.,
                  "correspondence":{"14/raw":{"a_to_b":{"rms":0.},"b_to_a":{"rms":0.}}}}
            return {"physical":{"bad":[],"legacy":[] if present else None,
                    "generated_axis_present":present,"cohesion":(1,0.),"radial":.1},
                    "coherence":{"axis":axis if present else None,
                    "raw_minimized":{"14":{"a_to_b":{"rms":0.},"b_to_a":{"rms":0.}}},
                    "morphology":{"opening_loss_fraction":0.,"closing_fill_fraction":0.}}}
        rows=[{"channel":k,"pair":[i,j],"similarity":.6} for i,j in q.PAIRS for k in q.VISIBLE]
        full=m.rank(rows+[{"channel":"axis","similarity":.73}],[rec(True)]*4)
        missing=m.rank(rows,[rec(False)]*4)
        self.assertLess(full,missing)
        self.assertEqual(missing[4],4)

if __name__=="__main__":
    unittest.main()
