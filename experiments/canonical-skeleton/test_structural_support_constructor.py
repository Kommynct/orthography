import unittest
import numpy as np
import structural_support_constructor as s
import joint_axis_restoration as a
import affine_region_exchange as affine

class Tests(unittest.TestCase):
    def test_empty_and_collective_activation(self):
        blank=s.empty()
        self.assertTrue(np.all(blank[:,2*s.K:]==0))
        self.assertTrue(all(not len(s.graph(q).edges) for q in blank))
        x,b=s.activation(blank)
        y,_=s.activation(blank)
        np.testing.assert_array_equal(x,y)
        self.assertEqual(b["empty_identities"],4)
        self.assertEqual(b["joint_birth_transactions"],1)
        self.assertTrue(np.all((x[:,2*s.K:]>=0)&(x[:,2*s.K:]<=1)))
        for q in x:
            _,w,_=s.samples(q)
            self.assertAlmostEqual(w.sum(),18.,places=8)
        self.assertTrue(np.all(blank[:,2*s.K:]==0))
        with self.assertRaises(ValueError):s.activation(x)

    def test_reversible_topology(self):
        q=s.empty()[0].copy()
        def set_edges(edges):
            q[2*s.K:]=0
            for e in edges:
                q[2*s.K+np.flatnonzero(np.all(s.EDGES==e,axis=1))[0]]=1
            return s.graph(q)
        line=set_edges([(0,1),(1,2)])
        cycle=set_edges([(0,1),(1,2),(0,2)])
        fork=set_edges([(0,1),(0,2),(0,3)])
        split=set_edges([(0,1),(2,3)])
        merged=set_edges([(0,1),(1,2),(2,3)])
        self.assertTrue(a.connected(line))
        self.assertTrue(a.connected(cycle))
        self.assertEqual(len(cycle.edges)-len(cycle.nodes)+1,1)
        self.assertEqual(max(sum(i in e for e in fork.edges) for i in range(len(fork.nodes))),3)
        self.assertFalse(a.connected(split))
        self.assertTrue(a.connected(merged))
        self.assertFalse(a.region(split,allow_disconnected=True).is_empty)
        self.assertEqual(s.connectivity(s.unpack(q)[1],s.samples(q)[2]),0.)
        q[2*s.K:]=0
        self.assertFalse(len(s.graph(q).edges))

    def test_free_positions(self):
        q=s.empty()[0].copy()
        q[2*s.K:2*s.K+2]=1
        x=s.graph(q)
        q[0]+=.4
        y=s.graph(q)
        self.assertGreater(affine.distance(a.region(x),a.region(y)),1e-5)

    def test_repaired_chart(self):
        # Reconstruct Phase213 mathematical controls only as a regression.
        # None of this geometry is supplied to the new constructor.
        gs,_=a.birth([None]*a.N)
        lo,hi=a.parameter_bounds(gs)
        p=np.concatenate([g.pack() for g in gs])
        self.assertTrue(np.all((lo<=p)&(p<=hi)))
        g=gs[0]
        h=g.handles.copy();h[0,0,0]=7.1
        z=a.Graph(g.nodes,g.edges,h)
        zz=a.fit_parameter_chart(z)
        a.parameter_bounds([zz])
        self.assertLess(affine.distance(a.region(z),a.region(zz)),.01)

    def test_frozen_primary_parity(self):
        x,_=s.activation(s.empty())
        p,_,w=s.snapshot(x,"distinction")
        q,_,_=s.snapshot(x,"distinction",w)
        np.testing.assert_allclose(p,q,atol=1e-10)
        self.assertEqual(len(p),12)

if __name__=="__main__":
    unittest.main()
