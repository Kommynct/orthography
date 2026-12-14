import unittest
import math
from intervention_audit import contrast,summarize,geometry,rate,pair_map,wse,WSE_MODELS


class InterventionTest(unittest.TestCase):
    def test_signed_difference(self):
        a=contrast(.4,.2,.5,.3)
        b=contrast(.2,.4,.3,.5)
        self.assertAlmostEqual(a["observed_delta"],-.2)
        self.assertAlmostEqual(a["predicted_delta"],-.2)
        self.assertTrue(a["direction_agrees"])
        self.assertAlmostEqual(a["observed_delta"],-b["observed_delta"])
        self.assertAlmostEqual(a["absolute_effect_error"],b["absolute_effect_error"])

    def test_direction_ties_and_null(self):
        r=[contrast(.1,.3,.2,.2),contrast(.2,.2,.2,.3)]
        self.assertFalse(r[0]["direction_agrees"])
        self.assertIsNone(r[1]["direction_agrees"])
        s=summarize(r)
        self.assertEqual(s["nonzero_observed"],1)
        self.assertEqual(s["direction_agreement"],0)
        self.assertIsNone(summarize([r[1]])["direction_agreement"])

    def test_missing_predictions(self):
        self.assertNotIn("predicted_delta",contrast(.1,.2))
        with self.assertRaises(ValueError):
            contrast(.1,.2,.1)
        with self.assertRaises(ValueError):
            summarize([contrast(.1,.2)])

    def test_rates(self):
        for x in (-1,1.1,float("nan"),float("inf"),True):
            with self.assertRaises(ValueError):
                rate(x)

    def test_geometry_same_scale(self):
        m=[[[0.]*4 if i==j else [1.]*4 for j in range(26)] for i in range(26)]
        obj={"source_commit":"ec2078a91dd488ce28c90d453c81e631321215f4","feature_names":["a","b","c","d"],"scales":[1]*4,"matrices":{"br":m,"cb":m}}
        self.assertEqual(geometry(obj)["a"]["connected_minus_dotted"],{"min_pair":0.,"median_nearest":0.,"median_pair":0.})
        bad=[[[0.]*4 if i==j else [2.]*4 for j in range(26)] for i in range(26)]
        obj["matrices"]["cb"]=bad
        self.assertEqual(geometry(obj)["b"]["connected_minus_dotted"]["min_pair"],1.)
        bad[0][1][0]=3.
        with self.assertRaises(ValueError):
            geometry(obj)

    def test_wse_condition_metadata(self):
        rows=[]
        for c in ("single","word","nonword"):
            for spacing in ((None,) if c=="single" else (.2,.27,.33,.4)):
                for side in ("left","right"):
                    rows.append({"condition":c,"spacing":spacing,"side":side,"n":293,"wrong_letter":1 if c=="single" else 2,"reject":0})
        rows[-1]["n"]+=4
        model_rows={}
        for c in ("single","word","nonword"):
            subset=[r for r in rows if r["condition"]==c]
            n=sum(r["n"] for r in subset)
            wrong=sum(r["wrong_letter"] for r in subset)
            model_rows[c]={m:{"n":n,"wrong_letter_count":wrong,"observed_wrong_probability":wrong/n,"predicted_wrong_probability":wrong/n} for m in WSE_MODELS}
        out=wse({"status":"WSE_CONTEXTUAL_DEVELOPMENT_EXPOSED","protected_outcomes_read":False,"independent_qualified":False,"empirical":rows,"by_condition":model_rows})
        self.assertEqual(len(out["condition_effects"]),15)
        self.assertEqual(len(out["spacing_empirical_only"]),16)
        self.assertEqual(out["condition_effects"][0]["condition_control"],"nonword")
        self.assertEqual(out["condition_effects"][0]["condition_treatment"],"word")

    def test_pair_coverage(self):
        rows=[{"target":i,"rival":j,"offers":10,"observed_count":1,"expected_count":1.,"observed_risk":.1,"predicted_risk":.1} for i in range(8) for j in range(8) if i!=j]
        condition={"pairs":rows,"n":80,"errors":56,"predicted_error":.7}
        self.assertEqual(len(pair_map(condition)),56)
        with self.assertRaises(ValueError):
            pair_map({**condition,"pairs":rows[:-1]})
        rows[0]["observed_risk"]=.2
        with self.assertRaises(ValueError):
            pair_map(condition)


if __name__=="__main__":
    unittest.main()
