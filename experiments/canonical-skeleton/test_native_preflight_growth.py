import unittest
import numpy as np

import native_preflight_growth as n
import measured_constructive_growth as g
import phase_performance_deep as d
import scalable_joint_search as scale

class Tests(unittest.TestCase):
    def test_exact_native_subset(self):
        s=g.q.center(g.q.insertion(g.q.joint_empty()[0],226001,"free_path"))
        region=s.region(g.v.FINE_TOL)
        original=g.q.visible_description(region)
        result=n.native_preflight((g.v.path(region),tuple(region.bounds),tuple(g.v.curves.topology(region))))
        self.assertNotIn("error",result)
        for size in n.SIZES:
            np.testing.assert_array_equal(original["points"][f"{size}/minimized"],result["points"][size])
            index=g.q.sr.SIZES.index(size)
            for j,kind in enumerate(("raw","minimized")):
                mask=result["report"]["masks"][f"{size}/{kind}"]
                raw=np.unpackbits(np.frombuffer(bytes.fromhex(mask["bits"]),dtype=np.uint8),
                                  count=int(np.prod(mask["shape"]))).reshape(mask["shape"])
                np.testing.assert_array_equal(raw,original["stages"][index][j])

    def test_exact_swept_overlap(self):
        s=g.q.joint_empty()[0]
        cp=np.asarray(g.q.c.line([7.,12.],[17.,12.]))
        s,_=s.insert(cp,[1.15,1.15])
        s,_=s.insert(cp,[1.15,1.15])
        geo,_=n.geometry_preflight(s)
        self.assertLess(geo["coverage"],.70)
        self.assertIn("redundant_overlap",geo["sweep_flags"])

    def test_both_native_directions(self):
        pts=[np.asarray([[2,2],[3,3],[4,3],[5,4]],float),
             np.asarray([[2,2],[2,3],[3,4],[4,4]],float)]
        response=n.Responses()
        refs=response.refs([("r",{size:pts[1] for size in n.SIZES})])
        rows=response.native({size:pts[0] for size in n.SIZES},refs)
        scores,_,_,_=g.r.directional_scores(pts)
        for row in rows:
            self.assertAlmostEqual(row["similarity"],max(scores[0,1],scores[1,0]),places=6)
            self.assertAlmostEqual(row["forward"],scores[1,0],places=6)
            self.assertAlmostEqual(row["backward"],scores[0,1],places=6)

    def test_native_preflight_budget(self):
        with scale.inventory_size(2),d.VisiblePool(count=2,fast_dp=True) as pool,d.PackedChannels(count=2,budget=256*1024**2) as scorer:
            options,proposals,attempts,trace=n.construct(g.q.joint_empty(),226001,
                scorer.measure,lambda tasks:pool.materialize(tasks,capture_errors=True),pool=pool)
            self.assertEqual(len(proposals)+len(attempts),2*g.q.BIRTH_POLLS)
            self.assertTrue(all(len(block)<=g.q.BIRTH_POLLS for block in options))
            self.assertEqual(sum(row["slots_per_identity"] for row in trace),g.q.BIRTH_POLLS)
            ledgers=[]
            for z in proposals:
                guide=z["record"]["constructive_guide"]
                detail=guide["activation"] if "activation" in guide else guide["transaction"]["proposal"]
                self.assertEqual(len(detail["directions"]),n.DIRECTIONS)
                self.assertLessEqual(sum(row["native_tested"] for row in detail["directions"]),n.NATIVE_FINALISTS)
                self.assertEqual(sum(row.get("chosen",False) for row in detail["directions"]),1)
                ledgers.append(detail)
            self.assertTrue(any(z["native_extracted"]>0 for z in ledgers))
            self.assertTrue(any("domain_support" in z for z in trace))

if __name__=="__main__":
    unittest.main()
