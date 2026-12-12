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
        raw="uid,trial_id,object_id,x,y\n"+"".join(f"a,{t},{i},SECRET,SECRET\n" for t in range(1,7) for i in range(1,17))
        r=design(raw.encode())
        self.assertEqual(r["pair_opportunities"],720);self.assertEqual(r["eligible_readers"],1)
    def test_duplicate(self):
        raw="uid,trial_id,object_id,x,y\n"+"".join(f"{u},{t},{i},SECRET,SECRET\n" for u in ("a","b") for t in range(1,7) for i in range(1,17))+"a,1,1,SECRET,SECRET\n"
        r=design(raw.encode())
        self.assertEqual(r["eligible_readers"],1);self.assertEqual(r["duplicate_reader_count"],1)
        self.assertEqual(r["pair_opportunities"],720)
    def test_hash(self):
        self.assertEqual(hash_matrix(np.ones((3,3))),hash_matrix(np.ones((3,3),dtype=np.float32)))
if __name__=="__main__":unittest.main()
