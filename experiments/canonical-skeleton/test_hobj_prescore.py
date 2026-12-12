import hashlib
import io
import tarfile
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from hobj_prescore import safe_member,read_archive,optical,visual_features

class Prescore(unittest.TestCase):
    def test_member_safety(self):
        self.assertEqual(safe_member("./images/a.png"),"images/a.png")
        for path in ("../a","/a","images/../../a","a\\b"):
            with self.assertRaises(ValueError):safe_member(path)
    def test_exact_bytes_and_coverage(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"images.tar.gz"
            b=io.BytesIO();Image.new("RGB",(8,8),"white").save(b,format="PNG");raw=b.getvalue()
            with tarfile.open(p,"w:gz") as z:
                m=tarfile.TarInfo("./images/a.png");m.size=len(raw);z.addfile(m,io.BytesIO(raw))
            a=[{"relpath":"images/a.png","sha256":hashlib.sha256(raw).hexdigest()}]
            images,rows,s=read_archive(p,a,np.array([0]))
            self.assertEqual(images.shape,(1,224,224,3))
            self.assertEqual(s["verified_members"],1)
            a[0]["sha256"]="0"*64
            with self.assertRaises(ValueError):read_archive(p,a,np.array([0]))
    def test_optical_zero(self):
        e=optical(np.ones((1,224,224,3),np.uint8)*255)
        self.assertEqual(float(np.linalg.norm(e)),0)
    def test_past_only_margin(self):
        e=np.array([[1,0],[0,1],[.8,.6],[.6,.8]],np.float32)
        pos=np.array([0,1,2,3]*5)
        cat=np.array([0,1,0,1]*5)
        records=np.zeros((20,6),np.int32);records[:,5]=4;records[:2,5]=2
        g={"pair_members":np.array([[0,1,2,3]]),"support_positions":np.array([[0,1]]),
           "trial_position":pos,"trial_category":cat,"trial_pair":np.zeros(20,np.int32),"records":records}
        f=visual_features(e,g)["trial_visual"]
        self.assertEqual(float(f[0,0]),1)
        np.testing.assert_array_equal(f[:2,1:],0)
        self.assertAlmostEqual(float(f[2,1]),.2,places=5)
        self.assertAlmostEqual(float(f[2,2]),.2,places=5)
        self.assertAlmostEqual(float(f[4,1]),1,places=5)
        self.assertLess(float(f[4,2]),1)
        g["trial_position"]=pos.copy();g["trial_position"][-1]=0
        ff=visual_features(e,g)["trial_visual"]
        np.testing.assert_array_equal(f[:-1],ff[:-1])
