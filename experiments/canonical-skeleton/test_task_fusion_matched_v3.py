"""Synthetic source-only tests; no downloads or human records."""
import io
import unittest
import numpy as np
from PIL import Image
import task_fusion_matched_v3 as f
import task_fusion_v1 as v1
import task_fusion_transfer_v2 as v2

class MatchedTests(unittest.TestCase):
    def test_area_pool_preserves_mass(self):
        a=np.arange(64,dtype=float).reshape(8,8)/63
        b=f.area_pool(a,4)
        self.assertAlmostEqual(float(a.mean()),float(b.mean()))
        np.testing.assert_allclose(f.area_pool(b,2),f.area_pool(a,2))
        with self.assertRaises(ValueError):
            f.area_pool(a,3)

    def test_png_alpha_and_luminance(self):
        a=np.ones((256,256,4),dtype=np.uint8)*255
        a[0,0]=[0,0,0,255]
        a[0,1]=[0,0,0,0]
        a[0,2]=[0,0,0,128]
        b=io.BytesIO()
        Image.fromarray(a).save(b,format="PNG")
        m=f.png_ink(b.getvalue())
        self.assertAlmostEqual(m[0,0],1.)
        self.assertAlmostEqual(m[0,1],0.)
        self.assertAlmostEqual(m[0,2],128/255)
        self.assertAlmostEqual(m[1,0],0.)

    def test_wrong_archive_rejected_without_opening(self):
        with self.assertRaisesRegex(ValueError,"integrity"):
            f.read_source_pngs(b"not a zip",())

    def test_pixel_geometry_is_permutation_equivariant(self):
        a=np.zeros((128,128)); a[:64,:64]=1
        b=np.zeros_like(a); b[64:,:64]=1
        c=np.zeros_like(a); c[:64,32:96]=1
        d={"a":a,"b":b,"c":c}
        m=f.pixel_distances(d,("a","b","c"))
        n=f.pixel_distances(d,("c","b","a"))
        np.testing.assert_allclose(n,m[np.ix_([2,1,0],[2,1,0])])
        self.assertLess(m[0,2],m[0,1])

    def test_fixed_risk_does_not_change_with_feature(self):
        from dataclasses import replace
        d=np.array([[0.,.2,.7],[.2,0.,.9],[.7,.9,0.]])
        e=v1.Evidence("collins","collins_radial_2024","nine_way_identification",
                       ("a","b","c"),d,[],2)
        x=v1.Episode(0,0,(0,1,2),(0,1,0))
        alt=replace(e,distances=d[[0,2,1]][:,[0,2,1]])
        p=f.predict(e,e,x,(.4,1.),2.,1.)
        q=f.predict(e,alt,x,(.4,1.),2.,1.)
        self.assertAlmostEqual(p.sum(),1.)
        self.assertAlmostEqual(p[0],q[0])
        self.assertGreater(p[1],p[2])
        self.assertLess(q[1],q[2])

    def test_actual_design_deficiency_and_hypothetical_bridge(self):
        self.assertEqual(f.design_rank(((0,0),(1,1)))["additive_rank"],2)
        self.assertEqual(f.design_rank(((0,0),(1,1),(0,1)))["additive_rank"],3)
        self.assertEqual(f.design_rank(((0,0),(1,1),(0,1)))["interaction_rank"],3)
        self.assertEqual(f.design_rank(((0,0),(1,1),(0,1),(1,0)))["interaction_rank"],4)

    def test_immutable_source_registry(self):
        self.assertEqual(f.SOURCE_NAMES,("collins","sable"))
        self.assertNotIn("german",v1.FAMILY)
        self.assertEqual(f.PNG_BYTES,210683)

if __name__=="__main__":
    unittest.main()
