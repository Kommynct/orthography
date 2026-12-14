import unittest
import numpy as np
import implicit_curve_constructor as f
import joint_axis_restoration as a
import affine_region_exchange as affine
import vector_topology_constructor as v

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=f.Basis()

    def analytic(self,fn):
        b=self.b
        q=f.empty()[0].copy()
        p=b.xy.reshape(-1,2)
        B=b.B.reshape(-1,f.D)
        q[:f.D]=np.linalg.lstsq(B,fn(p-12.),rcond=None)[0]
        q[f.D:2*f.D]=0.
        q[-3]=np.arctanh((1.10-1.175)/.325)
        return q

    def test_continuous_basis_and_derivative(self):
        p=np.array([[6.7,8.4],[12.1,13.6],[17.4,10.2]])
        B,G=self.b.design(p,True)
        np.testing.assert_allclose(B.sum(1),1.,atol=1e-12)
        np.testing.assert_allclose(G.sum(1),0.,atol=1e-12)
        for k in range(2):
            d=np.zeros(2);d[k]=1e-5
            actual=(self.b.design(p+d)-self.b.design(p-d))/(2e-5)
            np.testing.assert_allclose(actual,G[:,:,k],atol=1e-8)

    def test_empty_and_collective_curve_birth(self):
        blank=f.empty()
        for q in blank:
            g,_,_=f.contour_graph(self.b,q,f.COARSE)
            region,_=f.make_region(self.b,q,g,f.COARSE)
            self.assertFalse(g.edges)
            self.assertTrue(region.is_empty)
        x,birth=f.activate(self.b,blank)
        y,_=f.activate(self.b,blank)
        np.testing.assert_array_equal(x,y)
        self.assertEqual(birth["empty_identities"],4)
        self.assertEqual(birth["joint_birth_transactions"],1)
        graphs=[f.contour_graph(self.b,q,f.COARSE)[0] for q in x]
        self.assertTrue(all(g.edges for g in graphs))
        self.assertTrue(any(f.curvature(g)["maximum_chord_deviation"]>.5 for g in graphs))
        with self.assertRaises(ValueError):f.activate(self.b,x)

    def test_open_curves_and_continuous_radius(self):
        q=self.analytic(lambda p:p[:,1]-.09*p[:,0]**2+1.)
        g,chains,_=f.contour_graph(self.b,q)
        self.assertTrue(g.edges)
        self.assertTrue(any(np.linalg.norm(z[0]-z[-1])>1. for z in chains))
        self.assertGreater(f.curvature(g)["maximum_chord_deviation"],.5)
        q[-2]=.7
        gg,_,_=f.contour_graph(self.b,q)
        self.assertGreater(np.ptp(gg.nodes[:,2]),.05)
        self.assertGreater(affine.distance(a.region(g,allow_disconnected=True),
                                          a.region(gg,allow_disconnected=True)),1e-4)

    def test_closed_axis_and_independent_signed_geometry(self):
        q=self.analytic(lambda p:(p*p).sum(1)-4.8**2)
        g,chains,_=f.contour_graph(self.b,q)
        self.assertTrue(any(np.linalg.norm(z[0]-z[-1])<1e-7 for z in chains))
        ring,meta=f.make_region(self.b,q,g)
        self.assertEqual(v.curves.topology(ring),(1,1))
        self.assertEqual(meta["realized_add_area"],0.)
        filled=q.copy();filled[2*f.D:3*f.D]=2.
        reg,meta=f.make_region(self.b,filled,g)
        self.assertEqual(v.curves.topology(reg),(1,0))
        self.assertGreater(meta["realized_add_area"],0.)
        cut=q.copy();cut[2*f.D:3*f.D]=-2.
        reg,meta=f.make_region(self.b,cut,g)
        self.assertTrue(reg.is_empty)
        self.assertGreater(meta["realized_cut_area"],0.)
        # Gate and signed region are independent continuous fields.
        inactive=q.copy();inactive[f.D:2*f.D]=-20.
        z,_,_=f.contour_graph(self.b,inactive)
        self.assertFalse(z.edges)

    def test_gate_clips_open_and_closed_contours(self):
        q=np.array([[0.,0.],[1.,0.],[2.,0.],[3.,0.]])
        chunks=f.clip_chain(q,np.array([-1.,1.,1.,-1.]))
        self.assertEqual(len(chunks),1)
        np.testing.assert_allclose(chunks[0][[0,-1]],[[.5,0.],[2.5,0.]])
        ring=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.],[0.,0.]])
        chunks=f.clip_chain(ring,np.array([1.,1.,-1.,-1.,1.]))
        self.assertEqual(len(chunks),1)
        self.assertGreater(np.linalg.norm(chunks[0][0]-chunks[0][-1]),.2)

    def test_nonlocal_redundant_paths(self):
        p=np.column_stack((np.linspace(3.,15.,70),np.full(70,10.)))
        q=p+[0.,.5]
        self.assertEqual(f.exposure([p,q]),[0.,0.])
        self.assertEqual(f.exposure([p]),[1.])
        r=p+[0.,5.]
        self.assertEqual(f.exposure([p,r]),[1.,1.])

if __name__=="__main__":
    unittest.main()
