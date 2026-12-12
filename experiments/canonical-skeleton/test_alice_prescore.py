import unittest
import io
import numpy as np
from PIL import Image
from alice_prescore import raster,design,hash_matrix
class Alice(unittest.TestCase):
    def test_raster(self):
        a=np.zeros((20,20,4),dtype=np.uint8)
        a[5:15,7:13,:]=[100,50,25,255]
        b=io.BytesIO();Image.fromarray(a).save(b,format="PNG")
        fg,l,rgb,m=raster(b.getvalue())
        self.assertEqual(fg.shape,(64,64));self.assertEqual(m["mask_mode"],"alpha")
        self.assertGreater(fg.max(),.5);self.assertFalse(m["edge_foreground"])
    def test_design_does_not_decode_outcomes(self):
        r=design(b"uid,trial_id,object_id,x,y\na,1,1,SECRET,SECRET\na,1,2,SECRET,SECRET\n")
        self.assertEqual(r["pair_opportunities"],1);self.assertEqual(r["readers"],1)
    def test_duplicate(self):
        with self.assertRaises(ValueError):design(b"uid,trial_id,object_id,x,y\na,1,1,0,0\na,1,1,1,1\n")
    def test_hash(self):
        self.assertEqual(hash_matrix(np.ones((3,3))),hash_matrix(np.ones((3,3),dtype=np.float32)))
if __name__=="__main__":unittest.main()
