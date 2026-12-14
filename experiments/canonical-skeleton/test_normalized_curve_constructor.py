import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint

import normalized_curve_constructor as q
import cohesive_curve_constructor as cc
import constructive_information as c
import implicit_curve_constructor as ic

class Tests(unittest.TestCase):
    def optimize(self,m):
        return milp(np.zeros(len(m.lo)),integrality=np.asarray(m.integer),
                    bounds=Bounds(m.lo,m.hi),
                    constraints=LinearConstraint(m.matrix(),m.rl,m.ru),
                    options={"time_limit":10.})

    def chart(self):
        xy=np.array([[7.,12.],[17.,12.]])
        p=c.line(*xy)
        return cc.Chart(xy,(cc.path((0,1),[p],"fixture"),))

    def test_exact_frame_transform_invariance(self):
        xy=np.array([[7.,12.],[17.,12.]])
        bez=np.array([[7.,12.],[10.,17.],[14.,9.],[17.,12.]])
        p=cc.path((0,1),[bez],"fixture")
        base=cc.Chart(xy,(p,))
        c0,r0=q.exact_frame(base,[1])
        M=np.array([[0.,-1.],[1.,0.]])
        shapes=[base]
        for scale,offset in ((.7,np.array([3.,-1.])),(1.4,np.array([-2.,2.])),(1.,np.array([4.,-3.]))):
            def trans(z):return scale*(z@M.T)+offset
            path=cc.CurvePath(p.ends,tuple(trans(z) for z in p.controls),
                              trans(p.points),p.arc*scale,p.kind)
            shape=cc.Chart(trans(xy),(path,))
            center,radius=q.exact_frame(shape,[1])
            np.testing.assert_allclose(center,trans(c0),atol=1e-10)
            self.assertAlmostEqual(radius,scale*r0,places=9)
            np.testing.assert_array_equal(q.normalized_cover(base,c0,r0,.22),
                                          q.normalized_cover(shape,center,radius,.22,-math.pi/2))
            shapes.append(shape)
        frames=[q.exact_frame(ch,[1]) for ch in shapes]
        result=q.sampled_mismatch(shapes,[[1]]*4,frames)
        self.assertEqual(result["minimum"],0.)
        self.assertTrue(all(z["minimum"]==0. for z in result["pairs"]))

    def test_frame_is_conditioned_on_active_geometry(self):
        ch=self.chart()
        m=q.Model()
        x=np.array([m.var(integer=True)])
        m.row([(x[0],1)],lo=1.,hi=1.)
        frames=q.frame_block(m,x,ch)
        z=q.masks(m,ch,frames,.22,0.)
        result=self.optimize(m)
        self.assertTrue(result.success)
        active=[(center,radius,w) for center,radius,f,w in frames if result.x[f]>.5]
        self.assertEqual(len(active),1)
        center,radius,w=active[0]
        np.testing.assert_array_equal(center,[12.,12.])
        self.assertEqual(radius,5.25)
        self.assertAlmostEqual(result.x[w[0]],1.)
        raster=np.array([result.x[j]>.5 if j>=0 else False for j in z])
        np.testing.assert_array_equal(raster,q.normalized_cover(ch,center,radius,.22)[:,0])

    def test_conflict_cut_is_pair_conditional(self):
        bits=[[1,0],[0,1],[1,1],[0,0]]
        rows=[{"pair":[0,1],"similarity":.8,"channel":"axis"},
              {"pair":[0,1],"similarity":.9,"channel":"14/minimized"},
              {"pair":[2,3],"similarity":.7,"channel":"axis"}]
        cuts=q.conflict_cuts(bits,{"errors":[],"geometry_failures":[]},rows,{"pairs":[]})
        self.assertEqual(len(cuts),1)
        self.assertEqual(len(cuts[0]["reasons"]),2)
        self.assertEqual(q.merge_cuts(cuts,cuts)[1],0)
        def fixed(pattern):
            m=q.Model();x=[np.array([m.var(integer=True) for _ in z]) for z in pattern]
            q.hamming_cut(m,x,cuts[0]["patterns"])
            for variables,values in zip(x,pattern):
                for v,k in zip(variables,values):m.row([(v,1)],lo=k,hi=k)
            return self.optimize(m)
        self.assertEqual(fixed(bits).status,2)
        self.assertEqual(fixed([bits[0],bits[1],[0,1],bits[3]]).status,2)
        self.assertTrue(fixed([[1,1],bits[1],bits[2],bits[3]]).success)
        self.assertTrue(fixed([bits[0],[1,1],bits[2],bits[3]]).success)

    def test_physical_failure_cut_is_unary(self):
        bits=[[1],[0,1],[1],[1]]
        cuts=q.conflict_cuts(bits,{"errors":[],"geometry_failures":[[1,"radial_center"]]},None,None)
        self.assertEqual(cuts[0]["patterns"],[[1,[0,1]]])
        self.assertEqual(q.merge_cuts([],cuts)[1],1)

    def test_actual_entrypoint_no_incumbent(self):
        with TemporaryDirectory() as root:
            out=Path(root)/"result"
            with patch.object(q,"solve",return_value=(None,{"status":2})) as solve:
                q.main(str(out))
            solve.assert_called_once()
            charts,blank,cuts,budget=solve.call_args.args
            self.assertEqual(len(charts),4)
            self.assertTrue(all(not np.any(x) for x in blank))
            self.assertEqual(cuts,[])
            self.assertEqual(budget,q.BUDGETS[0])
            data=json.loads((out/"summary.json").read_text())
            self.assertEqual(data["status"],"NORMALIZED_CURVE_CONTROLS_ONLY")
            self.assertIsNone(data["final"])
            self.assertFalse(data["alphabet_generated"])
            self.assertEqual(data["exact_cuts"],[])

if __name__=="__main__":
    unittest.main()
