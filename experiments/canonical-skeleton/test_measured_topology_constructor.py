import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import measured_topology_constructor as q
import cohesive_curve_constructor as cc
import constructive_information as c
import implicit_curve_constructor as ic
import joint_axis_restoration as a

class Tests(unittest.TestCase):
    def test_tied_subspace_orientation_invariance(self):
        z=np.array([[1.,1.],[1.,-1.],[0.,1.],[1.,0.]])
        U=np.linalg.qr(z)[0]
        angle=.71
        R=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
        X=q.canonical_subspace(U);Y=q.canonical_subspace(U@R)
        np.testing.assert_allclose(X,Y,atol=1e-12)
        np.testing.assert_allclose(X.T@X,np.eye(2),atol=1e-12)
        np.testing.assert_allclose(X@X.T,U@U.T,atol=1e-12)

    def test_joint_empty_canonical_fields(self):
        b=ic.Basis()
        blank=np.zeros((q.N,q.LAYERS,q.D))
        f,s=q.potentials(b,blank)
        self.assertEqual(f.shape,(4,3,q.D))
        self.assertFalse(np.any(blank))
        g,_=q.potentials(b,blank)
        np.testing.assert_array_equal(f,g)
        self.assertTrue(all(cc.chart(b,z).paths for z in f))
        with self.assertRaises(ValueError):q.potentials(b,f)

    def test_reversible_connected_topology(self):
        xy=np.array([[8.,8.],[16.,8.],[16.,16.],[8.,16.]])
        ch=cc.Chart(xy,tuple(cc.path((i,j),[c.line(xy[i],xy[j])],"fixture")
                           for i,j in ((0,1),(1,2),(2,3),(0,3))))
        base=np.array([1,1,1,0]);cycle=np.ones(4,int)
        self.assertFalse(q.connected_support(ch,[1,0,1,0]))
        self.assertTrue(q.connected_support(ch,cycle))
        self.assertTrue(any(np.array_equal(bits,cycle) for _,bits in
                            q.edits(ch,base,np.array([.1,.2,.3,.9]),{tuple(base)})))
        self.assertTrue(any(np.array_equal(bits,base) for _,bits in
                            q.edits(ch,cycle,np.array([.9,.8,.7,.1]),{tuple(cycle)})))

    def test_coordinated_measured_pair_exchange(self):
        # Neither unilateral edit is permitted: a previously passing
        # actual channel becomes a violation. The simultaneous edit is.
        pairs=[(i,j) for i in range(4) for j in range(i+1,4)]
        options=[[{"d":{"region":object()},"bad":set()} for _ in range(k)] for k in (2,2,1,1)]
        def rows(i,j,u,v):
            values=[.70]*len(a.CHANNELS)
            if (i,j)==(0,1):
                if u==v==0:values[0]=.91
                elif u!=v:values[0]=.78;values[1]=.80
                else:values[0]=.72
            return [{"channel":name,"pair":[i,j],"similarity":value}
                    for name,value in zip(a.CHANNELS,values)]
        old=[z for i,j in pairs for z in rows(i,j,0,0)]
        table={(i,j,u,v):rows(i,j,u,v) for i,j in pairs
               for u in range(len(options[i])) for v in range(len(options[j]))}
        w={"pairs":[{"pair":[i,j],"residual":.20,"exact_control_tolerance_flag":False}
                    for i,j in pairs]}
        with patch.object(q.affine,"bidirectional",return_value={
            "a_to_b":{"residual":.30},"b_to_a":{"residual":.30}}):
            choice,info,cache=q.select(options,table,old,w,set())
        self.assertEqual(choice,(1,1,0,0))
        self.assertEqual(info["structural_candidates"],1)
        self.assertEqual(info["selected_rank"][0],0.)
        self.assertEqual(info["selected_rank"][1],0)
        self.assertEqual(len(cache),6)

    def test_actual_entrypoint_no_incumbent(self):
        with TemporaryDirectory() as root:
            out=Path(root)/"controls"
            with patch.object(q.cc,"solve",return_value=(None,{"status":2})) as solve:
                q.main(str(out))
            solve.assert_called_once()
            charts,blank=solve.call_args.args
            self.assertEqual(len(charts),4)
            self.assertTrue(all(not np.any(z) for z in blank))
            data=json.loads((out/"summary.json").read_text())
            self.assertEqual(data["status"],"MEASURED_TOPOLOGY_CONTROLS_ONLY")
            self.assertFalse(data["alphabet_generated"])
            self.assertIsNone(data["final"])

if __name__=="__main__":
    unittest.main()
