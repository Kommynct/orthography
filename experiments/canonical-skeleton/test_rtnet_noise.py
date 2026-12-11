import unittest
import numpy as np
from rtnet_noise import pool,background,recover,simulate,shift,unit,exemplar,ridge

class NoiseTests(unittest.TestCase):
    def test_pool(self):
        self.assertEqual(pool(np.ones((2,84,84))).shape,(2,28,28))
    def test_background(self):
        x=np.tile(np.arange(65536,dtype=np.uint16)%200,(2,1)).astype(np.uint8)
        mean,span,diag=background(x)
        self.assertTrue(np.allclose(span,199/255))
        self.assertEqual(diag.shape,(2,6))
    def test_recovery(self):
        x=np.ones((2,28,28),dtype=np.float32)
        self.assertTrue(np.allclose(recover(x*.2+.4,[.4,.4],[.8,.8]),x))
    def test_noise(self):
        x=np.zeros((100,28,28),dtype=np.float32)
        z=simulate(x,.8,np.random.default_rng(7))
        self.assertLess(abs(z.mean()-.4),.002)
        self.assertLess(abs(z.std()-.8/np.sqrt(108)),.002)
    def test_shift(self):
        a=np.zeros((1,28,28)); a[0,3,4]=1
        self.assertEqual(shift(a,1,-1)[0,4,3],1)
        self.assertEqual(shift(a,1,-1).sum(),1)
    def test_class_scores(self):
        a=np.zeros((8,28,28),dtype=np.float32)
        for k in range(8): a[k,3*k:3*k+2,4:18]=1
        train=np.repeat(a,16,axis=0); y=np.repeat(np.arange(8),16)
        for z in (exemplar(train,y,a),exemplar(train,y,a,True),ridge(train,y,a),ridge(train,y,a,True)):
            self.assertEqual(z.shape,(8,8))
            self.assertTrue(np.array_equal(z.argmax(axis=1),np.arange(8)))
