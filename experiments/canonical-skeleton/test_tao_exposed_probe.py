"""Auckland-source probe integrity and no-human-label tests. No network in unit tests."""
from __future__ import annotations
import hashlib
import json
import unittest
from pathlib import Path

import numpy as np

import tao_exposed_probe as tao


class AucklandExposedProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metadata=json.loads(tao.SOURCE.read_text())
        cls.protocol=json.loads(tao.PROTOCOL.read_text())

    def test_fixed_upstream_and_nonqualifying_provenance(self):
        self.assertEqual(self.metadata["upstream_commit"],
                         "6ac435c63893ddb6706ec08dfdc1a6bf381a8d39")
        self.assertEqual(len(self.metadata["svg_git_blob_sha1"]),10)
        self.assertTrue(self.metadata["status"].startswith("EXPOSED"))
        self.assertTrue(all(len(h)==40 for h in self.metadata["svg_git_blob_sha1"].values()))
        self.assertEqual(self.metadata["fixed_render_sizes_px"],[64,128,256])

    def test_source_blob_hash_is_exactly_github_blob_not_raw_sha(self):
        raw=b'<svg viewBox="0 0 10 10"><path d="M0 0 L10 10" /></svg>'
        expected=hashlib.sha1(f"blob {len(raw)}\x00".encode()+raw).hexdigest()
        self.assertEqual(tao.verified_svg(raw,expected),raw)
        with self.assertRaisesRegex(ValueError,"hash"):
            tao.verified_svg(raw,expected[:-1]+"0" if expected[-1]!="0" else expected[:-1]+"1")

    def test_svg_external_resources_blocked(self):
        raw=b'<svg><path d="M0 0"/><script>evil</script></svg>'
        with self.assertRaisesRegex(ValueError,"external resource"):
            tao.verified_svg(raw,tao.git_blob_sha(raw))
        raw=b'<svg><path d="M0 0"/><image href="https://example.org/x.png"/></svg>'
        with self.assertRaisesRegex(ValueError,"external resource"):
            tao.verified_svg(raw,tao.git_blob_sha(raw))

    def test_fixed_geometry_and_probabilities_are_label_neutral(self):
        labels=sorted(self.metadata["svg_git_blob_sha1"])
        svgs={}
        for i,name in enumerate(labels):
            x=2+(i%5)*6
            y=2+(i//5)*6
            svgs[name]=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 41 41">'
                        f'<path d="M{x} 1 L{x} 40 M1 {y} L40 {y}" '
                        'fill="none" stroke="black" stroke-width="3"/></svg>').encode()
        doc=tao.compute(self.metadata,svgs,self.protocol)
        self.assertEqual(doc["status"],"EXPOSED_GEOMETRY_ONLY_NONQUALIFYING")
        self.assertIsNone(doc["human_data"])
        self.assertEqual(set(doc["geometry_only_by_pixel_size"]),{"64","128","256"})
        for detail in doc["geometry_only_by_pixel_size"].values():
            p=np.array(detail["conditional_probabilities"])
            self.assertEqual(p.shape,(10,10))
            np.testing.assert_allclose(p.sum(axis=1),np.ones(10),atol=1e-7)
            self.assertTrue(np.all(p>=0))
            self.assertEqual(len(detail["predicted_directed_top10"]),10)
            select=detail["wrong_choice_selectivity"]
            self.assertAlmostEqual(select["uniform_wrong_floor_per_choice"],0.04)
            self.assertGreater(select["max_conditional_wrong_share"],0)
            self.assertLessEqual(select["max_conditional_wrong_share"],1)
            self.assertLessEqual(select["min_conditional_wrong_share"],select["max_conditional_wrong_share"])
            lo,hi=select["uniform_lapse_fraction_of_wrong_mass_range"]
            self.assertTrue(0 <= lo <= hi <= 1)
            entropy_lo,entropy_hi=select["normalized_wrong_choice_entropy_range"]
            self.assertTrue(0 <= entropy_lo <= entropy_hi <= 1.00000001)
        self.assertEqual(set(doc["top10_overlap_vs_128px"]),{"64","256"})

    def test_rendering_preserves_pose_and_alpha_only(self):
        raw=b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><path d="M1 20L38 20" fill="none" stroke="black" stroke-width="3" /></svg>'
        a=tao.glyph_alpha(raw,128)
        self.assertEqual(a.shape,(128,128))
        self.assertGreater(float(a.sum()),100)
        self.assertEqual(float(a[0,0]),0)
        self.assertGreater(float(a[64,60]),0)
        with self.assertRaises(ValueError):
            tao.glyph_alpha(raw,8)

    def test_no_source_images_redistributed_in_report(self):
        fake={
            "upstream_commit":self.metadata["upstream_commit"],
            "geometry_only_by_pixel_size":{"128":{"predicted_directed_top10":[], "wrong_choice_selectivity": {"max_conditional_wrong_share":.12,"uniform_lapse_fraction_of_wrong_mass_range":[.9,.95], "normalized_wrong_choice_entropy_range":[.99,1.0]}}},
            "top10_overlap_vs_128px":{"64":0,"256":0}
        }
        m=tao.report(fake)
        self.assertIn("nonqualifying",m.lower())
        self.assertIn("not human",m.lower())
        self.assertNotIn("<svg",m)


if __name__=="__main__":
    unittest.main()
