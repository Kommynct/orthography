"""Invariant and dataset checks for the exposed Collins development benchmark."""
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
import collins_observer as c


class CollinsBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counts, cls.meta = c.load_counts()

    def test_exact_published_counts(self):
        m = self.meta
        self.assertEqual((m["cells"],m["presentations"],m["recorded_responses"],
                          m["correct"],m["wrong_selections"],m["omissions"]),
                         (891,15840,15679,6947,8732,161))
        self.assertEqual(self.counts.shape,(11,9,9))
        aggregate=self.counts.sum(axis=0)
        self.assertEqual(int(aggregate[c.IDS.index("O1S2"),c.IDS.index("O2S2")]),476)
        self.assertEqual(int(aggregate[c.IDS.index("O2S2"),c.IDS.index("O1S2")]),202)
        self.assertTrue(np.all(self.counts.sum(axis=2)<=160))

    def test_duplicate_or_modified_evidence_rejected(self):
        contents=c.DATA.read_text()
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"copy.csv"
            p.write_text(contents+"1,110,O1S1,O1S1,0\n")
            with self.assertRaises(ValueError):
                c.load_counts(p)
            p.write_text(contents.replace("1,110,O1S1,O1S1,45","1,110,O1S1,O1S1,46"))
            with self.assertRaises(ValueError):
                c.load_counts(p)

    def test_all_geometry_identities_distinct_and_same_native_canvas(self):
        images=[c.image_mask(label,side=72) for label in c.IDS]
        self.assertTrue(all(a.shape==(72,72) for a in images))
        self.assertEqual(len({a.tobytes() for a in images}),9)
        self.assertEqual(c.physical_spec("O1S1"),(35.0,2.4))
        self.assertEqual(c.physical_spec("O3S3"),(55.0,3.2))

    def test_lapse_and_choice_probability_normalization(self):
        d=np.ones((9,9))-np.eye(9)
        prior=np.full(9,1/9)
        p=c.probabilities(d,2.4,.1,.5,prior)
        np.testing.assert_allclose(p.sum(axis=1),np.ones(9),rtol=0,atol=1e-12)
        self.assertTrue(np.all(p>0))
        self.assertTrue(np.all(np.diag(p)>p[0,1]))
        np.testing.assert_allclose(c.probabilities(d,0,0,0,prior),np.full((9,9),1/9))

    def test_leave_reader_out_fit_never_uses_own_counts(self):
        d=np.ones((9,9))-np.eye(9)
        a,miss,_=c.reader_predictions(self.counts,d)
        modified=self.counts.copy()
        modified[0,0,:]=0
        b,miss2,_=c.reader_predictions(modified,d)
        np.testing.assert_allclose(a[0],b[0])
        self.assertEqual(miss[0],miss2[0])

    def test_missing_responses_not_imputed(self):
        predictions=np.full((11,9,9),1/9)
        self.assertAlmostEqual(c.conditional_wrong_nll(self.counts,predictions),
                               np.log(8),places=9)
        s=c.scores(self.counts,predictions,np.zeros(11))
        self.assertAlmostEqual(s["actual_wrong_fraction"],8732/15840,places=9)
        self.assertEqual(sum(x["omissions"] for x in s["reader_diagnostics"]),161)

    def test_rank_asymmetry_is_directed(self):
        observed=self.counts.sum(axis=0)
        output=c.rankings(observed,observed.astype(float))
        self.assertEqual(output["top10_directed_recall"],1.0)
        self.assertEqual(output["top10_observed_count_coverage"],1.0)
        asym=output["largest_actual_asymmetry"]
        self.assertGreater(abs(asym["actual_forward"]-asym["actual_reverse"]),0)

    def test_request_inert_by_default(self):
        with tempfile.TemporaryDirectory() as td:
            old=c.REQUEST
            try:
                c.REQUEST=Path(td)/"request.json"
                c.REQUEST.write_text('{"schema":1,"state":"idle"}\n')
                self.assertEqual(c.request_info()["state"],"idle")
                with self.assertRaises(ValueError):
                    c.check_request(c.BRANCH)
            finally:
                c.REQUEST=old

    def test_probability_models_cannot_consume_human_labels_as_geometry(self):
        d=np.ones((9,9))-np.eye(9)
        np.testing.assert_allclose(c.scaled_distances(d),d)
        with self.assertRaises(ValueError):
            c.scaled_distances(np.zeros((9,9)))


if __name__=="__main__":
    unittest.main()
