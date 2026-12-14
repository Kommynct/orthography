import unittest
import numpy as np

import adaptive_curve_inventory as q
import cohesive_curve_constructor as cc
import constructive_information as c

class Tests(unittest.TestCase):
    def test_joint_field_birth(self):
        b=q.Basis()
        blank=np.zeros((q.N,q.LAYERS,q.D))
        x,s=q.fields(b,blank)
        self.assertEqual(x.shape,(36,3,49))
        self.assertEqual(len(s),16)
        self.assertFalse(np.any(blank))
        self.assertTrue(np.isfinite(x).all())
        self.assertTrue(all(np.linalg.norm(z)>0 for z in x))
        with self.assertRaises(ValueError):q.fields(b,x)
        ch=cc.chart(b,x[0])
        self.assertTrue(ch.paths)

    def test_intrinsic_response(self):
        p=np.array([[7.,11.],[10.,8.],[13.,10.],[16.,13.],[12.,16.]])
        w=np.array([1.,2.,1.,2.,1.])
        idx=np.array([0,0,1,1,1])
        g=np.array([.6,.4])
        f,m=q.descriptors((p,w,idx),g)
        z,n=q.descriptors((p*1.7+[2.,-4.],w*1.7,idx),g)
        np.testing.assert_allclose(f,z,atol=2e-6)
        self.assertGreater(m.min(),.99)
        self.assertGreater(n.min(),.99)

    def test_free_curve_deformation(self):
        p=np.array([[7.,12.],[17.,12.]])
        ch=cc.Chart(p,(cc.path((0,1),[c.line(*p)],"fixture"),))
        z=q.deform(ch,[0.,.2,0.,.4,0.,0.])
        np.testing.assert_allclose(z.nodes[0],z.paths[0].controls[0][0])
        np.testing.assert_allclose(z.nodes[1],z.paths[0].controls[-1][-1])
        self.assertGreater(np.max(abs(z.paths[0].controls[0]-ch.paths[0].controls[0])),1e-4)

    def test_guard_flag_does_not_change_unflagged_threshold(self):
        for flag,expected in [(0,2),(1,0)]:
            m=q.Model()
            x=m.var(integer=True);f=m.var(integer=True)
            m.row([(x,1)],lo=0,hi=0)
            m.row([(f,1)],lo=flag,hi=flag)
            m.guard([(x,1)],f,lo=1)
            y,info=q.incumbent(m,np.zeros(len(m.lo)),5.)
            self.assertEqual(info["status"],expected)

if __name__=="__main__":
    unittest.main()
