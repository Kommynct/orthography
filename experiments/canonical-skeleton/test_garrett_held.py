"""Held execution checks without any human response interpretation."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from garrett_competition import load_frozen, outcomes
from garrett_evaluate import load_predictions

FIT=Path(__file__).resolve().parent/"results/garrett-calibration/garrett-calibration-20261213-01"
REPORT="30cb5c412a69b8fcde1779d594d56d11822bc4e2"
PRED="a7d1c9f5249db063a3da535712b3b9fc1f1993e0b2b4b3649b797c4330e8bab9"

class Held(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.j,cls.x,cls.a,cls.mapping=load_frozen()

    def test_exact_archived_predictions(self):
        rows,lp=load_predictions(self.a,FIT,REPORT,PRED)
        self.assertEqual(lp.shape,(5,40948,9))
        self.assertEqual([(self.a["split"][rows]==k).sum() for k in (2,3,4)],[15210,10530,15208])
        self.assertTrue(np.isfinite(lp).all())

    def test_corrupt_archive_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            fit=Path(tmp)
            (fit/"source.json").write_bytes((FIT/"source.json").read_bytes())
            (fit/"held_predictions.npz").write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                load_predictions(self.a,fit,REPORT,PRED)

    def test_held_preflight_failure_never_decodes(self):
        report={"human_outcome_values_read":False}
        with (patch("garrett_competition.verify_file",side_effect=ValueError("synthetic")),
              patch("garrett_competition.decode_choices") as decode):
            with self.assertRaises(ValueError):
                outcomes(self.j,self.x,self.a,self.mapping,(2,3,4),report)
        decode.assert_not_called()
        self.assertFalse(report["human_outcome_values_read"])
        self.assertEqual(report["source_files_expected"],35)
        self.assertEqual(report["source_files_verified"],0)
        self.assertEqual(report["attempted_outcome_files"],[])
