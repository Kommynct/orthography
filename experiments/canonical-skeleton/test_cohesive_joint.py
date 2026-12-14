import tempfile
import unittest
from pathlib import Path
import numpy as np
import torch
from PIL import Image
import cohesive_joint as c
import robust_joint as g

class Cohesion(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(2)

    def test_empty_paired_initialization(self):
        a=c.initial();b=c.initial()
        self.assertTrue(bool((g.field(a)<0).all()))
        torch.testing.assert_close(a,b,rtol=0,atol=0)
        self.assertNotEqual(c.SEED,g.SEED)

    def test_primary_component(self):
        a=np.zeros((1,24,24));a[0,5:12,5:12]=1;a[0,16:19,16:19]=1
        q,present=c.body(torch.from_numpy(a)[:,None])
        self.assertEqual(float(q.sum()),49.)
        self.assertTrue(present[0])

    def test_reconstruction_and_eroded_core(self):
        a=torch.zeros(1,1,24,24)
        a[0,0,5:12,5:12]=1;a[0,0,5:12,15:20]=1
        detached,_,_,_=c.cohesion(a)
        self.assertGreater(float(detached[0]),0.)
        a[0,0,8,12:15]=1
        support,core,_,_=c.cohesion(a)
        self.assertEqual(float(support[0]),0.)
        self.assertGreater(float(core[0]),0.)

    def test_objective_gradients(self):
        p=c.initial()
        for cond,model in (("primary","pixel"),("primary_canonical","optical"),("blur085","optical")):
            loss,_=c.objective(p,cond,model,6,True)
            grad,=torch.autograd.grad(loss,p)
            self.assertTrue(bool(torch.isfinite(grad).all()))
            self.assertGreater(float(grad.abs().sum()),0.)

    def test_exact_native_specimens(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t);c.specimens(["M4,5H13V19H4Z"]*36,out)
            for n in c.d.SIZES:
                with Image.open(out/f"specimen-{n}px.png") as im:
                    self.assertEqual(im.height,4*n)
                    self.assertEqual(im.width%n,0)

    def test_pins(self):
        self.assertEqual(len(c.verify_pins()),23)

if __name__=="__main__":unittest.main()
