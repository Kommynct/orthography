import unittest
import json
import numpy as np
import representation_complement as r

class ComplementTests(unittest.TestCase):
    def test_choice_normalization_and_nearest(self):
        a=np.array([[0.,1.,2.],[1.,1.+1e-13,3.]])
        for t in r.TEMPS:
            np.testing.assert_allclose(r.choice(a,t).sum(axis=1),1.)
        np.testing.assert_allclose(r.choice(a,0),[[1,0,0],[.5,.5,0]])
    def test_no_query_identity_argument_and_permutation(self):
        a=np.array([.2,1.,.1]);b=np.array([1.,.1,.2]);order=[2,0,1]
        for mode in ("energy","probability"):
            p=r.interpolate(a,b,.16,.25,mode)
            np.testing.assert_allclose(r.interpolate(a[order],b[order],.16,.25,mode),p[order])
    def test_endpoints_and_shared_inputs(self):
        a=np.array([[0.,1.,.2]]);b=np.array([[0.,.1,.2]])
        for t in r.TEMPS:
            for mode in ("energy","probability"):
                np.testing.assert_array_equal(r.interpolate(a,b,t,0,mode),r.choice(a,t))
                np.testing.assert_array_equal(r.interpolate(a,b,t,1,mode),r.choice(b,t))
                np.testing.assert_allclose(r.interpolate(a,a,t,.25,mode),r.choice(a,t))
    def test_disagreement_is_not_double_counted(self):
        a=np.array([[0.,.1,.9]]);b=np.array([[0.,.9,.1]])
        p=r.interpolate(a,b,.16,.5,"energy")
        z=r.interpolate(a,b,.16,.5,"probability")
        self.assertAlmostEqual(p[0,1],p[0,2])
        self.assertAlmostEqual(z[0,1],z[0,2])
        self.assertFalse(np.allclose(p,z))
    def test_fold_exclusion(self):
        reader=np.repeat(np.arange(10),10);target=np.tile(np.arange(10),10)
        for kind in ("crossed","reader"):
            cover=np.zeros(len(reader),dtype=int)
            for te,tr in r.blocks(reader,target,kind):
                cover[te]+=1
                self.assertFalse(set(reader[te])&set(reader[tr]))
                if kind=="crossed":self.assertFalse(set(target[te])&set(target[tr]))
            np.testing.assert_array_equal(cover,1)
    def test_selection_ignores_held_responses(self):
        a=np.array([[0.,.2,.8],[.2,0.,.8],[.8,.2,0.]])
        te=np.array([False,False,True]);tr=~te
        c=np.array([[8,2,0],[0,10,0],[0,0,10]],dtype=float)
        x,f=r.select({"a":a},("a",),c,[(tr,te),(te,tr)])
        c[2]=[10,0,0]
        y,g=r.select({"a":a},("a",),c,[(tr,te),(te,tr)])
        self.assertEqual(f["selected"][1],g["selected"][1])
        np.testing.assert_array_equal(x[2],y[2])
    def test_invalid(self):
        for a,t in (([-1,2],.1),([1,2],-1),([float("nan"),1],.1)):
            with self.assertRaises(ValueError):r.choice(a,t)
        with self.assertRaises(ValueError):r.interpolate([1,2],[1,2],.1,2,"energy")
    def test_grid_cardinality(self):
        a=np.array([[0.,1.,2.]])
        self.assertEqual(len(list(r.bank({"a":a},("a",)))),70)
        self.assertEqual(len(list(r.bank({"a":a,"b":a},("a","b","energy")))),350)

    def test_result_serialization(self):
        result={"checks":{"pass":np.bool_(True),"fail":np.bool_(False)},
                "count":np.int64(65),"risk":np.float64(.25),
                "protected_outcomes_read":False}
        self.assertEqual(json.loads(r.encode_result(result)),
                         {"checks":{"pass":True,"fail":False},"count":65,"risk":.25,
                          "protected_outcomes_read":False})
        for value in (np.float64(float("nan")),np.float64(float("inf")),np.float32(float("inf"))):
            with self.assertRaises(ValueError):r.encode_result({"value":value})
        with self.assertRaises(TypeError):r.encode_result({"unsupported":np.zeros(2)})

if __name__=="__main__":unittest.main()
