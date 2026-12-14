import unittest
import numpy as np
import adaptive_reader_diagnostic as x


class Tests(unittest.TestCase):
    def test_collective_36_empty(self):
        b=x.Basis(22,8,24,.3)
        state=b.empty(36)
        self.assertTrue(np.all(state==0))
        a,r=x.birth(b,state)
        self.assertEqual(r["allocated_directions"],35)
        self.assertEqual(r["joint_birth_transactions"],1)
        self.assertEqual(a.shape,(36,b.d))
        self.assertTrue(all(.18<m<.22 for m in r["initial_mass"]))
        self.assertTrue(all(np.any(b.field(q)>0) for q in a))
        other,coeff=b.refine(a,10)
        np.testing.assert_allclose(b.field(a[0]),other.field(coeff[0]),atol=1e-10)

    def test_recognition_and_context_derivatives(self):
        b=x.Basis(22,4,16,.3)
        a,_=x.birth(b,b.empty(4))
        direction=np.sin(np.arange(a.size)+.13).reshape(a.shape)
        direction/=np.linalg.norm(direction)
        for context in (False,True):
            rows,g=x.recognition(b,a,context,True)
            w=x.weights(rows);eligible=np.isfinite(rows)
            def objective(q):
                z,_=x.recognition(b,q,context,False)
                return float(np.sum(w[eligible]*z[eligible]))
            fd=(objective(a+direction*1e-5)-objective(a-direction*1e-5))/2e-5
            self.assertAlmostEqual(fd,float(np.sum(g*direction)),delta=2e-5)
            self.assertTrue(np.all(np.isfinite(g)))

    def test_transform_all_pairs(self):
        b=x.Basis(22,4,16,.3)
        a,_=x.birth(b,b.empty(4))
        z,g,ret=x.Transform(20,12).score(b,a,True)
        self.assertEqual(z.shape,(4,4))
        self.assertTrue(np.all(np.isinf(z.diagonal())))
        self.assertTrue(np.all(np.isfinite(g)))
        self.assertEqual(len(ret),4)
        duplicate=a.copy();duplicate[1]=duplicate[0]
        z,_,_=x.Transform(20,12).score(b,duplicate)
        self.assertLess(abs(z[0,1]),1e-8)

if __name__=="__main__":
    unittest.main()
