import unittest
from pathlib import PurePosixPath
import numpy as np
from ambiguity_lineage import pixels, bank_index, membership, metadata_kind

class Lineage(unittest.TestCase):
    def test_exact_native_and_index(self):
        native=np.zeros((2,28,28),dtype=np.uint8)
        native[0,5,5]=127
        native[1,6,6]=255
        index=bank_index(native)
        self.assertEqual(membership(native[0].astype(np.float32)/255,0,index,native),[("unit",0,0)])
        self.assertEqual(membership(native[1],2,index,native),[("byte",1,1)])
        self.assertEqual(membership(native[1],0,index,native),[])
        altered=native[0].copy(); altered[5,5]=126
        self.assertEqual(membership(altered,0,index,native),[])
    def test_nonquantized(self):
        self.assertIsNone(pixels(np.full((28,28),.12345),"unit"))
        self.assertIsNone(pixels(np.full((28,28),256),"byte"))
    def test_metadata_magic(self):
        self.assertEqual(metadata_kind(PurePosixPath("__MACOSX/MNIST/._x.jpg"),b"\x00\x05\x16\x07"),"appledouble")
        self.assertIsNone(metadata_kind(PurePosixPath("MNIST/x.jpg"),b"\x00\x05\x16\x07"))
        self.assertIsNone(metadata_kind(PurePosixPath("__MACOSX/MNIST/._x.jpg"),b"junk"))
