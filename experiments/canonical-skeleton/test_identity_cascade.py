import io
import json
import math
import tarfile
import unittest

import identity_cascade as m


class IdentityCascadeTest(unittest.TestCase):
    def setUp(self):
        self.d=m.normalize([[0,1,2],[1,0,5],[2,5,0]],3)
        self.p={"beta":2.,"lapse":.05,"rho":.75}

    def test_probabilities(self):
        for model in m.MODELS:
            p=self.p if model!="factorized" else {"beta":2,"lapse":.05,"intercept":0,"slope":2}
            out=m.predict(self.d,model,p)
            for row in out:
                self.assertAlmostEqual(sum(row),1.)
                self.assertTrue(all(x>0 for x in row))

    def test_zero_mediation_direct(self):
        direct=m.predict(self.d,"direct",self.p)
        for model in ("forward","reverse","equal_gain","gain_mixture","blind_intermediate"):
            self.assertEqual(m.predict(self.d,model,{**self.p,"rho":0}),direct)

    def test_order_matters_and_permutation(self):
        a=m.predict(self.d,"forward",self.p)
        b=m.predict(self.d,"reverse",self.p)
        self.assertGreater(max(abs(x-y) for u,v in zip(a,b) for x,y in zip(u,v)),1e-4)
        perm=[2,0,1]
        dp=[[self.d[i][j] for j in perm] for i in perm]
        ap=m.predict(dp,"forward",self.p)
        for i,k in enumerate(perm):
            for j,l in enumerate(perm):
                self.assertAlmostEqual(ap[i][j],a[k][l],places=14)

    def test_uniform_geometry_order_control(self):
        d=[[0,1,1],[1,0,1],[1,1,0]]
        a=m.predict(d,"forward",self.p)
        b=m.predict(d,"reverse",self.p)
        for u,v in zip(a,b):
            for x,y in zip(u,v):
                self.assertAlmostEqual(x,y,places=14)

    def test_blind_intermediate_rows_equal(self):
        p=m.predict(self.d,"blind_intermediate",{**self.p,"rho":1})
        for row in p:
            for x,y in zip(row,p[0]):
                self.assertAlmostEqual(x,y,places=14)

    def test_loss_and_ties(self):
        c=[[5,2,1],[1,4,3],[2,1,5]]
        p=[[1/3]*3 for _ in range(3)]
        self.assertAlmostEqual(m.full_loss(c,p),math.log(3))
        self.assertAlmostEqual(m.wrong_loss(c,p),math.log(2))
        self.assertEqual(m.top_weights([3,2,2,1],2),[1,.5,.5,0])
        self.assertEqual(m.top_weights([1,1,1],2),[2/3]*3)
        with self.assertRaises(ValueError):
            m.totals([[1,0,0],[0,1,0],[0,0,1]])

    def test_fit_no_target_input(self):
        train=[{"counts":[[5,2,1],[1,4,3],[2,1,5]],"d":self.d}]
        result=m.fit(train,"direct")
        self.assertEqual(result["rho"],0)
        self.assertEqual(m.fit(train,"direct"),result)
        p=m.predict(self.d,"direct",result)
        self.assertLess(m.full_loss(train[0]["counts"],p),math.log(3))

    def test_archive_allowlist(self):
        def archive(duplicate=False):
            out=io.BytesIO()
            with tarfile.open(fileobj=out,mode="w:xz") as t:
                for name in ["phase156/out/geometry.json","phase156/out/results.json"]+(["other/out/geometry.json"] if duplicate else []):
                    data=b'{}'
                    info=tarfile.TarInfo(name)
                    info.size=len(data)
                    t.addfile(info,io.BytesIO(data))
            return out.getvalue()
        self.assertEqual(set(m.archive_json(archive())),{"geometry.json","results.json"})
        with self.assertRaises(ValueError):
            m.archive_json(archive(True))

    def test_invalid_geometry(self):
        with self.assertRaises(ValueError):
            m.normalize([[0,1,2],[2,0,3],[2,3,0]],3)
        with self.assertRaises(ValueError):
            m.normalize([[0,0,0],[0,0,0],[0,0,0]],3)


if __name__=="__main__":
    unittest.main()
