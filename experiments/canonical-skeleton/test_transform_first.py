import copy
import unittest
import numpy as np
import transform_first as t

def graph():
    return {"nodes":[[5.,6.],[12.,10.],[7.,17.]],"edges":[
        {"a":0,"b":1,"u":[2.,-1.],"v":[-1.,2.]},
        {"a":1,"b":2,"u":[0.,1.],"v":[1.,0.]}]}

def transform(g,M,shift):
    q=copy.deepcopy(g)
    q["nodes"]=[(np.asarray(v)@M+shift).tolist() for v in g["nodes"]]
    for e in q["edges"]:
        for k in ("u","v"):e[k]=(np.asarray(e[k])@M).tolist()
    return q

class TransformFirst(unittest.TestCase):
    def test_exact_transform_collision(self):
        z=graph();grid=t.grid(t.SEARCH_SCALE,45);a=t.descriptor(z,grid)
        for M in (np.eye(2)*1.3,np.diag([-1.,1.]),np.diag([1.,-1.]),
                  np.array([[0,1],[-1,0]]),np.diag([.75,4/3]),np.diag([-.75,4/3])):
            b=t.descriptor(transform(z,M,[8.,10.]),grid)
            self.assertGreater(float((a[0]@b[1].T).max()),.95)
            self.assertGreater(float((b[0]@a[1].T).max()),.95)
        other={"nodes":[[3.,3.],[16.,18.]],"edges":[{"a":0,"b":1,"u":[0.,0.],"v":[0.,0.]}]}
        self.assertLess(float((a[0]@t.descriptor(other,grid)[1].T).max()),.95)

    def test_incremental_matrix(self):
        rng=np.random.default_rng(8)
        z=[(rng.normal(size=8).astype(np.float32),rng.normal(size=(4,8)).astype(np.float32)) for _ in range(6)]
        m=t.matrices(z)
        z[2]=(rng.normal(size=8).astype(np.float32),rng.normal(size=(4,8)).astype(np.float32))
        a,w=t.matrices(z,m,[2]);b,v=t.matrices(z)
        np.testing.assert_allclose(a,b,rtol=0,atol=2e-6)
        np.testing.assert_array_equal(w,v)

    def test_noncompensable_collision(self):
        a=np.eye(36);b=a.copy();a[0,1]=.741;b[0,1]=.739
        self.assertLess(t.rank(b,[(2.,2.,2.)]*36),t.rank(a,[(0.,0.,0.)]*36))

    def test_legacy_translation_column_orientation(self):
        rng=np.random.default_rng(2)
        vals=[(rng.normal(size=(12,9)).astype(np.float32),rng.normal(size=(72,12)).astype(np.float32)) for _ in range(4)]
        actual=t.legacy_matrix(vals)
        for i in range(4):
            for j in range(4):
                expect=max((vals[i][1]@vals[j][0]).max(),(vals[j][1]@vals[i][0]).max())
                self.assertAlmostEqual(float(actual[i,j]),float(expect),places=5)

    def test_pins(self):self.assertEqual(len(t.verify()),35)

if __name__=="__main__":unittest.main()
