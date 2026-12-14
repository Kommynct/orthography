import unittest
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
import physical_support_constructor as p
import joint_axis_restoration as a
import affine_region_exchange as affine

class Tests(unittest.TestCase):
    def optimize(self,m,objective=None):
        if objective is None:objective=np.zeros(len(m.lo))
        return milp(objective,integrality=np.asarray(m.integer),
                    bounds=Bounds(m.lo,m.hi),
                    constraints=LinearConstraint(m.matrix(),m.rl,m.ru),
                    options={"time_limit":10.})

    def test_exact_union_and_difference(self):
        m=p.Model()
        x=np.array([m.var(integer=True),m.var(integer=True)])
        y=np.array([m.var(integer=True),m.var(integer=True)])
        for q,bit in zip(np.r_[x,y],[1,1,0,1]):
            m.row([(q,1)],lo=bit,hi=bit)
        cover=np.array([[1,0],[1,1],[0,1],[0,0]],dtype=bool)
        u=m.union(x,cover);v=m.union(y,cover)
        t=m.var(hi=4.)
        m.difference(t,u,v)
        objective=np.zeros(len(m.lo));objective[t]=-1.
        res=self.optimize(m,objective)
        self.assertTrue(res.success)
        self.assertAlmostEqual(res.x[t],1.)
        expected=p.render_bits([1,1],cover)
        np.testing.assert_array_equal(expected,[True,True,True,False])

    def test_empty_state(self):
        blank=np.zeros((p.N,p.E),dtype=int)
        self.assertFalse(blank.any())
        with self.assertRaises(ValueError):
            p.solve(p.sites(),empty=np.ones_like(blank))
        with self.assertRaises(ValueError):
            p.graph(p.sites(),blank[0])

    def test_physical_single_path(self):
        # Analytic fixture, not a birth seed. Full constraints must admit
        # a centered long path and reject redundant coincident paths.
        xy=np.array([[7.,12.],[17.,12.],[16.,12.1],[7.,7.],[17.,7.],[7.,17.],[17.,17.]])
        def fixed(edges):
            m=p.Model();x=np.array([m.var(integer=True) for _ in p.EDGES])
            p.physical_constraints(m,x,xy)
            for q,e in zip(x,p.EDGES):
                bit=int(tuple(e) in edges)
                m.row([(q,1)],lo=bit,hi=bit)
            return self.optimize(m)
        self.assertTrue(fixed({(0,1)}).success)
        self.assertEqual(fixed({(0,1),(0,2)}).status,2)
        self.assertEqual(fixed({(0,1),(3,4)}).status,2)

    def test_union_witness_grid(self):
        xy=p.sites()
        M=np.array([[1.4,.2],[-.1,.8]])
        t=np.array([1.2,-2.])
        P,Q=p.witness_grid(xy,M,t)
        np.testing.assert_allclose(Q@M.T+t,P,atol=1e-12)
        self.assertEqual(len(P),len(Q))
        self.assertLessEqual(len(P),p.MAX_WITNESS_SAMPLES)
        for perm in p.dihedral():
            np.testing.assert_array_equal(np.sort(perm),np.arange(p.SIDE*p.SIDE))

    def test_free_graph_recenter(self):
        xy=p.sites()
        bits=np.zeros(p.E,dtype=int)
        bits[0]=1;bits[1]=1
        g,shift=p.graph(xy,bits)
        self.assertTrue(a.connected(g))
        points,weights=a.arc_data(g)
        np.testing.assert_allclose(np.average(points,axis=0,weights=weights),[12.,12.],atol=1e-12)
        self.assertFalse(a.region(g).is_empty)
        z=xy.copy();z[0,0]+=.25
        q,_=p.graph(z,bits)
        self.assertGreater(affine.distance(a.region(q),a.region(g)),1e-6)

if __name__=="__main__":
    unittest.main()
