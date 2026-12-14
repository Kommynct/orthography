import unittest
import numpy as np
import joint_axis_restoration as a
import structural_restoration as sr
import constructive_information as c
import affine_region_exchange as affine
import vector_topology_constructor as v

class Tests(unittest.TestCase):
    def test_joint_birth(self):
        g,b=a.birth([None]*a.N)
        self.assertEqual(b["empty_identities"],a.N)
        self.assertEqual(b["joint_birth_transactions"],1)
        ds=[a.describe(q) for q in g]
        self.assertFalse(a.geometry_failures(ds,a.geometry_limits(ds)))
        self.assertTrue(all(a.connected(q) for q in g))
        self.assertTrue(all(len(d["stages"])==3 for d in ds))
        self.assertTrue(all(d["quality"]["vector_topology"][0]==1 for d in ds))

    def test_split_variable_radius_exact(self):
        gs,_=a.birth([None]*a.N)
        g=gs[0]
        z,k=a.attach(g,0,.37)
        p,r=list(a.curves(g))[0]
        l,lr=list(a.curves(z))[0]
        h,hr=list(a.curves(z))[-1]
        np.testing.assert_allclose(l[-1],h[0],atol=1e-12)
        np.testing.assert_allclose(lr[-1],hr[0],atol=1e-12)
        self.assertTrue(a.connected(z))
        self.assertLess(affine.distance(a.region(g),a.region(z)),.01)

    def test_full_pair_transport_parity(self):
        gs,_=a.birth([None]*a.N)
        ds=[a.describe(g) for g in gs]
        rows=a.compare(ds)
        self.assertEqual(len(rows),7*6)
        np.testing.assert_allclose(a.frozen_transport(gs,ds,rows)(gs),[r["similarity"] for r in rows],atol=3e-6)
        exact=sr.skeleton_audit([d["ink"] for d in ds],a.LABELS,a.ADV)
        for name,z in exact["stages"].items():
            r=[p for p in rows if p["channel"]==name]
            self.assertEqual(z["flags"],sum(p["similarity"]>sr.LIMIT for p in r))
            self.assertAlmostEqual(z["max"],max(p["similarity"] for p in r),places=6)

    def test_joint_topology_proposal(self):
        gs,_=a.birth([None]*a.N)
        ds=[a.describe(g) for g in gs]
        rows=a.compare(ds)
        new,info=a.grow(gs,ds,rows,"extend")
        self.assertEqual(len(info),a.N)
        self.assertTrue(all(a.connected(g) for g in new))
        self.assertTrue(any(len(q.edges)>len(g.edges) for g,q in zip(gs,new)))

if __name__=="__main__":
    unittest.main()
