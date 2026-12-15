import unittest
import numpy as np
from scipy.spatial import cKDTree

import conflict_path_restoration as x

q=x.q

def state():
    s=q.f.State(precision=q.GRID)
    s,(i,j)=s.insert(np.asarray(q.c.line([6.,12.],[18.,12.])),[1.1,1.1])
    s,k=s.split(0,.5)
    s,_=s.insert(np.asarray(q.c.line([12.,12.],[12.,7.])),[s.graph.nodes[k,2],1.1],(k,None))
    return s

class Tests(unittest.TestCase):
    def test_maximal_incidence_and_rewrite(self):
        s=state();paths,degree=x.paths(s.graph)
        self.assertEqual(len(paths),3)
        self.assertEqual(sorted(e for z in paths for e in z["edges"]),list(range(3)))
        trace=paths[0]
        i,j=trace["ends"]
        p=np.asarray(q.c.line(s.graph.nodes[i,:2],s.graph.nodes[j,:2]))
        p[1:3,1]+=1.
        h=x.replace_path(s,trace,p)
        self.assertEqual(len(h.graph.edges),3)
        self.assertTrue(h.region().is_valid)
        self.assertEqual(q.v.curves.topology(s.region()),q.v.curves.topology(h.region()))

    def test_directed_terminal_changes_actual_geometry(self):
        s=state();d=q.a.describe(s.graph,allow_disconnected=True,region_override=s.region(q.v.FINE_TOL))
        tree=cKDTree(np.stack([np.linspace(6,18,33),np.full(33,12.)],axis=1))
        h,guide=x.route(s,d,226001,[tree],True)
        self.assertIsNotNone(h)
        self.assertIsNotNone(guide["moved_terminal"])
        self.assertTrue(h.region().is_valid)
        self.assertGreater(h.region().symmetric_difference(s.region()).area,.1)

    def test_free_link_preserves_existing_edges(self):
        s=state();d=q.a.describe(s.graph,allow_disconnected=True,region_override=s.region(q.v.FINE_TOL))
        tree=cKDTree(q.a.axis_points(s.graph))
        h,guide=x.link(s,d,226001,[tree])
        self.assertIsNotNone(h)
        self.assertEqual(len(h.graph.edges),len(s.graph.edges)+1)
        self.assertTrue(h.region().is_valid)

    def test_support_signature_distinguishes_pair_not_tiny_score(self):
        p={"physical":(0,0),"topology":(0,0),"phase":(.05,2),"axis":(0,0,0),"legacy":(0,0)}
        one={"pair":[0,1],"channel":"14/raw","flags":2}
        two={"pair":[0,2],"channel":"14/raw","flags":2}
        self.assertNotEqual(x.support_signature([], [one],p),x.support_signature([], [two],p))
        self.assertEqual(x.support_signature([], [one],p),x.support_signature([], [{**one,"flags":3}],p))

if __name__=="__main__":
    unittest.main()
