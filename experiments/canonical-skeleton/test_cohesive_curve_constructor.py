import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
import cohesive_curve_constructor as q
import implicit_curve_constructor as ic
import joint_axis_restoration as a
import physical_support_constructor as physical
import affine_region_exchange as affine
import constructive_information as c

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b=ic.Basis()

    def optimize(self,m,objective=None):
        if objective is None:objective=np.zeros(len(m.lo))
        return milp(objective,integrality=np.asarray(m.integer),
                    bounds=Bounds(m.lo,m.hi),
                    constraints=LinearConstraint(m.matrix(),m.rl,m.ru),
                    options={"time_limit":10.})

    def test_empty_and_independent_layers(self):
        blank=q.empty();self.assertFalse(blank.any())
        f,s=q.potentials(self.b,blank)
        self.assertEqual(f.shape,(4,2,ic.D))
        self.assertEqual(len(s),16)
        self.assertFalse(np.allclose(f[:,0],f[:,1]))
        g,_=q.potentials(self.b,blank)
        np.testing.assert_array_equal(f,g)
        with self.assertRaises(ValueError):q.potentials(self.b,f)
        charts=[q.chart(self.b,x) for x in f]
        self.assertTrue(all(ch.paths for ch in charts))
        with self.assertRaises(ValueError):
            q.solve(charts,[np.ones(len(ch.paths)) for ch in charts])

    def test_actual_intersection_and_free_curves(self):
        B=self.b.B.reshape(-1,ic.D)
        xy=self.b.xy.reshape(-1,2)-12.
        f=np.linalg.lstsq(B,xy[:,0],rcond=None)[0]
        g=np.linalg.lstsq(B,xy[:,1]-.10*xy[:,0]**2,rcond=None)[0]
        ch=q.chart(self.b,[f,g])
        gs=q.graph(ch,np.ones(len(ch.paths)))
        self.assertTrue(a.connected(gs))
        degree=[sum(i in e for e in gs.edges) for i in range(len(gs.nodes))]
        self.assertGreaterEqual(max(degree),4)
        self.assertGreater(ic.curvature(gs)["maximum_chord_deviation"],.3)

    def test_subdivision_invariant_path_length(self):
        g=a.Graph(np.array([[8.,12.,1.1],[16.,12.,1.1]]),((0,1),),np.zeros((1,2,2)))
        h,_=a.attach(g,0,.15)
        self.assertLess(a.axis_quality(h)["shortest_edge"],1.5)
        self.assertGreater(a.axis_quality(g)["shortest_edge"],1.5)
        np.testing.assert_allclose(q.branch_lengths(g),q.branch_lengths(h),atol=1e-8)
        self.assertLess(affine.distance(a.region(g),a.region(h)),.005)
        self.assertTrue(all(z["exposed_samples"] for z in q.exposure_rows(h)))

    def test_normalized_mismatch(self):
        m=q.Normalized()
        u=np.array([m.var(integer=True) for _ in range(3)])
        v=np.array([m.var(integer=True) for _ in range(3)])
        for j,x in zip(np.r_[u,v],[1,1,0,1,0,0]):m.row([(j,1)],lo=x,hi=x)
        t=m.var()
        m.mismatch(t,u,v)
        obj=np.zeros(len(m.lo));obj[t]=-1.
        r=self.optimize(m,obj)
        self.assertTrue(r.success)
        self.assertAlmostEqual(r.x[t],1/3,places=7)

    def test_physical_connectivity_and_clearance(self):
        xy=np.array([[7.,12.],[17.,12.],[7.,15.],[17.,15.],[7.,12.5],[17.,12.5]])
        paths=[q.path((i,j),[c.line(xy[i],xy[j])],"fixture")
               for i,j in ((0,1),(2,3),(4,5))]
        ch=q.Chart(xy,tuple(paths))
        self.assertTrue(all(2 in bad for bad in q.witness_conflicts(ch,0)))
        self.assertEqual(len(q.components(len(xy),paths)),3)
        def fixed(bits):
            m=q.Normalized();x=np.array([m.var(integer=True) for _ in paths])
            q.geometry(m,x,ch)
            for j,k in zip(x,bits):m.row([(j,1)],lo=k,hi=k)
            return self.optimize(m)
        self.assertTrue(fixed([1,0,0]).success)
        self.assertEqual(fixed([1,1,0]).status,2)
        self.assertEqual(fixed([1,0,1]).status,2)

    def test_main_entrypoint_and_no_incumbent_archive(self):
        # Exercise actual entrypoint, latent-chart generation and result
        # serialization without spending the frozen experiment's solve budget.
        with TemporaryDirectory() as root:
            out=Path(root)/"nested"/"control"
            with patch.object(q,"solve",return_value=(None,{"status":2,"reason":"analytic smoke"})) as solve:
                q.main(str(out))
            solve.assert_called_once()
            charts,blank=solve.call_args.args
            self.assertEqual(len(charts),4)
            self.assertTrue(all(not np.any(x) for x in blank))
            self.assertEqual(solve.call_args.kwargs["seconds"],120)
            result=json.loads((out/"summary.json").read_text())
            self.assertEqual(result["status"],"COHESIVE_CURVE_CONTROLS_ONLY")
            self.assertEqual(result["birth"]["solver"]["status"],2)
            self.assertIsNone(result["final"])
            self.assertFalse(result["alphabet_generated"])
            self.assertEqual(result["accepted_transactions"],0)
            self.assertFalse((out/"controls.png").exists())

    def test_independent_signed_region_unchanged(self):
        g=a.Graph(np.array([[7.,12.,1.1],[17.,12.,1.1]]),((0,1),),np.zeros((1,2,2)))
        x=ic.empty()[0].copy()
        reg,_=ic.make_region(self.b,x,g)
        self.assertLess(affine.distance(reg,a.region(g)),1e-9)
        x[2*ic.D:3*ic.D]=-2.
        reg,_=ic.make_region(self.b,x,g)
        self.assertTrue(reg.is_empty)

if __name__=="__main__":
    unittest.main()
