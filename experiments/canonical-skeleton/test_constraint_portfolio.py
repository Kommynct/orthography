import unittest
import numpy as np

import constraint_portfolio as t

q=t.q

def prof(phase,missing,legacy,physical=0):
    return {"physical":(physical,physical),"topology":(0,0),
            "phase":(phase,int(phase>0)),"axis":(missing,0,0),
            "legacy":(missing,legacy),"cohesion":(1,0.),
            "coherence":(0,0,0,0,0,0),"center":(.1,),
            "nominal":(phase,int(phase>0)),"phase_worst":.74+phase,"phase_excess":phase}

class Tests(unittest.TestCase):
    def test_tradeoffs_retain_distinct_constraint_trajectories(self):
        p=prof(.02,1,3);z=prof(.10,0,1);bad=prof(.20,1,4)
        states=[{"id":i,"profile":v,"residual":.3} for i,v in enumerate((p,z,bad))]
        keep,front=t.representatives(states)
        self.assertEqual({x["id"] for x in front},{0,1})
        self.assertEqual({x["id"] for x in keep},{0,1})
        self.assertEqual(t.pick_state(keep,"phase")["id"],0)
        self.assertEqual(t.pick_state(keep,"axis")["id"],1)

    def test_protected_family_cannot_regress(self):
        self.assertFalse(t.protected(prof(0,1,3),prof(.01,0,0)))
        self.assertFalse(t.protected(prof(.1,0,0),prof(.01,1,0)))
        self.assertTrue(t.protected(prof(.1,1,3),prof(.02,1,2)))

    def test_exact_subdivision_can_be_compacted(self):
        s=q.f.State(precision=q.GRID)
        s,_=s.insert(np.asarray(q.c.line([6.,12.],[18.,12.])),[1.1,1.1])
        h,_=s.split(0,.05)
        z,guide=t.compact_path(h)
        self.assertEqual(len(z.graph.edges),1)
        self.assertLess(z.region(q.v.FINE_TOL).symmetric_difference(s.region(q.v.FINE_TOL)).area,.05)
        self.assertLess(guide["shorter_old_cubic_length"],1.5)

    def test_connect_actual_detached_components(self):
        s=q.f.State(precision=q.GRID)
        s,_=s.insert(np.asarray(q.c.line([5.,12.],[9.,12.])),[1.1,1.1])
        s,_=s.insert(np.asarray(q.c.line([15.,12.],[19.,12.])),[1.1,1.1])
        d=q.a.describe(s.graph,allow_disconnected=True,region_override=s.region(q.v.FINE_TOL))
        self.assertEqual(len(t.components(s.graph)),2)
        h,_=t.connect_components(s,d,226001)
        self.assertEqual(len(t.components(h.graph)),1)
        self.assertEqual(q.v.curves.topology(h.region())[0],1)

    def test_free_link_attached_and_measured(self):
        s=q.f.State(precision=q.GRID)
        s,_=s.insert(np.asarray(q.c.line([6.,12.],[18.,12.])),[1.1,1.1])
        d=q.a.describe(s.graph,allow_disconnected=True,region_override=s.region(q.v.FINE_TOL))
        h,_=t.conflict_link(s,d,226001,[])
        self.assertGreater(len(h.graph.edges),len(s.graph.edges))
        self.assertTrue(h.region().is_valid)

if __name__=="__main__":
    unittest.main()
