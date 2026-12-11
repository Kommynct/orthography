"""Prospective prescore has no human outcomes and cannot admit a new alphabet."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw
import numpy as np

import independent_prescore as p


class IndependentPrescoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.labels=("nova","comet","star")
        entries=[]
        for i,label in enumerate(self.labels):
            im=Image.new("L",(64,64),255)
            draw=ImageDraw.Draw(im)
            if i == 0:
                draw.line((5,12,58,12),fill=0,width=5)
            elif i == 1:
                draw.line((12,5,12,58),fill=0,width=5)
            else:
                draw.ellipse((10,10,52,52),outline=0,width=4)
            filename=f"{label}.png"
            file=self.root/filename
            im.save(file)
            entries.append({"id":label,"file":filename,
                            "sha256":hashlib.sha256(file.read_bytes()).hexdigest()})
        self.source={
            "schema":1,"source_id":"test_synthetic_source","family_id":"test_unseen_shapes",
            "acquisition_url":"https://example.org/artificial-fixture-not-real",
            "license":"synthetic unit-test only","original_pixels_certified":True,
            "source_independence_attested":True,"background":255,
            "viewing_geometry":{"glyph_height_arcmin":30.0,"viewing_distance_cm":100.0},
            "stimuli":entries,
        }
        self.path=self.root/"manifest.json"
        self.write_source()
        self.outcome=self.make_outcomes()

    def write_source(self):
        self.path.write_text(json.dumps(self.source))

    def make_outcomes(self):
        counts={
            "nova":(7,2,0), "comet":(3,6,0),"star":(1,2,6)
        }
        chosen=[]
        offers=[]
        for who in ("reader_a","reader_b"):
            for target in self.labels:
                offers.append({"reader":who,"target":target,"presentations":10})
                chosen.extend({"reader":who,"target":target,"chosen":v,"count":n}
                              for v,n in zip(self.labels,counts[target]))
        return {
            "schema":1,"family_id":self.source["family_id"],
            "source_id":self.source["source_id"],
            "reader_group":"never_used_in_development",
            "opportunities":offers,"choices":chosen,
        }

    def test_frozen_geometry_hash_is_verified(self):
        doc=p.protocol()
        self.assertEqual(doc["source_models"]["sha256"],
                         hashlib.sha256((p.HERE/"geometry_observer.py").read_bytes()).hexdigest())
        self.assertEqual(doc["calibration"]["beta"],9.6)
        self.assertEqual(doc["calibration"]["lapse"],0.4)
        self.assertEqual(doc["calibration"]["bias_weight"],0)

    def test_prescore_uses_only_source_images_and_not_human_answers(self):
        result=p.build_prescore(self.root,self.path)
        self.assertEqual(result["status"],"PRE-SCORE_DIAGNOSTIC_ONLY_NOT_QUALIFIED")
        self.assertEqual(result["offered_ids"],list(self.labels))
        self.assertEqual(result["source_raster_shape"],[64,64])
        p.verify_prescore(result)
        self.assertEqual(len(result["conditional_choice_probs"]),3)
        self.assertTrue(np.allclose(
            np.asarray(result["conditional_choice_probs"]).sum(axis=1),1))
        self.assertEqual(
            result["source_images_sha256"]["star"],
            hashlib.sha256((self.root/"star.png").read_bytes()).hexdigest())

    def test_score_requires_all_actual_choices_and_opportunities(self):
        scored=p.evaluate_prescore(p.build_prescore(self.root,self.path),self.outcome)
        self.assertEqual(scored["status"],"UNQUALIFIED_DIAGNOSTIC_ONLY; no automatic acceptance")
        self.assertEqual((scored["n_readers"],scored["offered_n"]), (2,3))
        self.assertEqual(scored["presentations"],60)
        self.assertEqual(scored["recorded_choices"],54)
        self.assertEqual(scored["inferred_omissions"],6)
        self.assertEqual(scored["wrong_choices"],16)
        self.assertIsNone(scored["directed_top10_recall"])
        self.assertFalse(scored["top10_sufficient_events"])
        self.assertIsNotNone(scored["conditional_wrong_nll"])
        self.assertEqual(scored["reader_wrong_fraction_sd"],0)
        self.assertEqual(scored["reader_wrong_fraction_range"],[8/30,8/30])
        self.assertEqual(len(scored["reader_wrong_fraction_values_unlabeled"]),2)
        self.assertEqual(len(scored["reader_bootstrap_95pct_full_nll"]),2)
        self.assertEqual(len(scored["reader_bootstrap_95pct_absolute_wrong_mae"]),2)

    def test_missing_response_cells_never_auto_filled(self):
        bad=json.loads(json.dumps(self.outcome))
        bad["choices"].pop()
        with self.assertRaisesRegex(ValueError,"explicit cells"):
            p.evaluate_prescore(p.build_prescore(self.root,self.path),bad)

    def test_more_choices_than_presentations_rejected(self):
        bad=json.loads(json.dumps(self.outcome))
        bad["choices"][0]["count"]=12
        with self.assertRaises(ValueError):
            p.evaluate_prescore(p.build_prescore(self.root,self.path),bad)

    def test_source_identity_and_reader_independence_checked(self):
        packet=p.build_prescore(self.root,self.path)
        for field,value in (("source_id","different"),("reader_group","unknown")):
            altered=json.loads(json.dumps(self.outcome))
            altered[field]=value
            with self.assertRaises(ValueError):
                p.evaluate_prescore(packet,altered)

    def test_scoring_requires_earlier_commit_pin(self):
        with self.assertRaisesRegex(ValueError,"prior full commit SHA"):
            p.require_committed_prescore(self.path, "not-a-commit")

    def test_past_exposed_family_cannot_qualify(self):
        self.source["family_id"]="collins_2024_circle_radial"
        self.write_source()
        with self.assertRaisesRegex(ValueError,"exposed"):
            p.build_prescore(self.root,self.path)

    def test_human_counts_cannot_be_smuggled_into_geometry(self):
        self.source["human_choices"]=self.outcome["choices"]
        self.write_source()
        with self.assertRaisesRegex(ValueError,"non-outcome source metadata"):
            p.build_prescore(self.root,self.path)

    def test_input_png_hash_mismatch_causes_abstention(self):
        (self.root/"star.png").write_bytes(b"not a PNG")
        with self.assertRaisesRegex(ValueError,"PNG bytes"):
            p.build_prescore(self.root,self.path)

    def test_source_geometry_cannot_be_guessed(self):
        self.source["viewing_geometry"]["glyph_height_arcmin"]=0
        self.write_source()
        with self.assertRaisesRegex(ValueError,"viewing geometry"):
            p.build_prescore(self.root,self.path)

    def test_prescore_packet_tampering_rejected(self):
        result=p.build_prescore(self.root,self.path)
        result["conditional_choice_probs"][0][0]=0.9
        with self.assertRaisesRegex(ValueError,"changed"):
            p.verify_prescore(result)

    def test_identity_raster_duplicate_rejected(self):
        (self.root/"star.png").write_bytes((self.root/"nova.png").read_bytes())
        self.source["stimuli"][2]["sha256"]=hashlib.sha256(
            (self.root/"star.png").read_bytes()).hexdigest()
        self.write_source()
        with self.assertRaisesRegex(ValueError,"identical"):
            p.build_prescore(self.root,self.path)


if __name__=="__main__":
    unittest.main()
