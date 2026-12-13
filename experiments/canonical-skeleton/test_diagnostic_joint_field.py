import tempfile
import unittest
from pathlib import Path
import numpy as np
import torch
from diagnostic_joint_field import initial, field, mask, geometry, native, chart, audit, N,H,W,SEED

class Diagnostic(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(SEED)
        torch.set_num_threads(2)

    def test_blank_joint_start_and_finite_update(self):
        a,b=initial()
        self.assertTrue(bool(torch.all(field(a,b,0)<0)))
        m=mask(a,b,1,6)
        self.assertEqual(tuple(m.shape),(N,1,H,W))
        loss,_=geometry(m)
        loss.backward()
        self.assertTrue(bool(torch.isfinite(a.grad).all() and torch.isfinite(b.grad).all()))
        self.assertGreater(float(a.grad.abs().sum()),0)
        self.assertGreater(float(b.grad.abs().sum()),0)

    def test_exact_native_and_chart(self):
        m=np.zeros((N,H,W),np.float32)
        for i in range(N):
            m[i,10+i:25+i,14:36]=1
        self.assertEqual(native(m,16).shape,(N,16,10))
        self.assertEqual(len(audit(m)["components"]),N)
        with tempfile.TemporaryDirectory() as t:
            out=Path(t);chart(m,out)
            self.assertEqual({p.name for p in out.iterdir()},
                             {"chart.png","specimen-16px.png","specimen-24px.png","specimen-48px.png"})
