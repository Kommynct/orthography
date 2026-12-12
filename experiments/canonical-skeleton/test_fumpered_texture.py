import io
import unittest
import numpy as np
from PIL import Image
from fumpered_texture import raster,texture,norm,load_manifest,matrix_hash
class Texture(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(len(load_manifest()),64)
    def test_raster_texture(self):
        a=np.zeros((400,525),np.uint8);a[100:300,200:300]=200
        b=io.BytesIO();Image.fromarray(a).save(b,format="TIFF")
        ink,mask,meta=raster(b.getvalue())
        self.assertEqual(ink.shape,(144,144));self.assertEqual(meta["scaled_size"],[105,80])
        self.assertFalse(meta["edge_contact"])
        for x,y in zip(texture(ink,mask),texture(ink,mask)):
            np.testing.assert_array_equal(x,y);self.assertTrue(np.isfinite(x).all())
    def test_norm(self):
        a=norm(np.ones((56,8)))
        self.assertEqual(matrix_hash(a),matrix_hash(np.ones((56,8))))
        with self.assertRaises(ValueError):norm(np.zeros((56,8)))
