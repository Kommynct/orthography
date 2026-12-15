import unittest
import numpy as np
from shapely.geometry import box

import whole_path_restoration as w

q=w.q

def state():
    s=q.f.State(precision=q.GRID)
    return s.insert(np.asarray(q.c.line([6.,12.],[18.,12.])),[1.1,1.1])[0]

class Tests(unittest.TestCase):
    def test_full_path_compaction_repairs_many_short_cubics(self):
        s=state()
        for k in range(5):s,_=s.split(0,.75)
        self.assertLess(q.a.axis_quality(s.graph)["shortest_edge"],1.5)
        z,report=w.regularize(s)
        self.assertEqual(len(z.graph.edges),1)
        self.assertGreaterEqual(q.a.axis_quality(z.graph)["shortest_edge"],1.5)
        self.assertLess(z.region().symmetric_difference(state().region()).area,.05)
        self.assertEqual(report["old_cubics"],6)

    def test_cycle_and_disconnected_incidence_preserved(self):
        s=q.f.State(precision=q.GRID)
        pts=np.array([[8.,8.],[16.,8.],[16.,16.],[8.,16.]])
        ids=[]
        for j in range(4):
            s,(i,k)=s.insert(np.asarray(q.c.line(pts[j],pts[(j+1)%4])),[1.1,1.1],
                             (ids[-1] if ids else None,ids[0] if j==3 else None))
            if not ids:ids.append(i)
            if j!=3:ids.append(k)
        s,_=s.insert(np.asarray(q.c.line([8.,21.],[16.,21.])),[1.,1.])
        for _ in range(3):s,_=s.split(0,.5)
        z,_=w.regularize(s)
        self.assertEqual(q.v.curves.topology(z.region()),q.v.curves.topology(s.region()))
        self.assertEqual(len(w.t.components(z.graph)),2)
        self.assertEqual(sorted(len(x) for x in w.t.components(z.graph))[0],2)

    def test_preserve_signed_regions_except_explicit_sweep_operation(self):
        s=state().surgery(add=box(10.,10.,13.,12.))
        h,_=w.regularize(s)
        z,_=w.regularize(s,True)
        self.assertFalse(h.added.is_empty)
        self.assertTrue(z.added.is_empty)
        self.assertTrue(h.region().is_valid and z.region().is_valid)

    def test_actual_self_persistence_measured(self):
        s=state()
        z=w.r.materialize(s,0,0,"control")
        self.assertIn("phases",z)
        row=w.persistence(z["phases"],w.r.PHASES)
        self.assertEqual(set(row),set(q.VISIBLE))
        self.assertTrue(all(x["phase_pairs"]==10 and x["worst_rms"]>=0 for x in row.values()))

    def test_compound_bend_retains_graph(self):
        s=state();z,guide=w.bend(s,226001,[],1.)
        self.assertEqual(s.graph.edges,z.graph.edges)
        self.assertTrue(z.region().is_valid)
        self.assertGreater(s.region().symmetric_difference(z.region()).area,0.)

if __name__=="__main__":
    unittest.main()
