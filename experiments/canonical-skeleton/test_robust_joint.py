import unittest
import numpy as np
import torch
import robust_joint as g

class RobustJoint(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(2)

    def test_blank_and_joint_gradients(self):
        p=g.initial()
        self.assertTrue(bool((g.field(p)<0).all()))
        for condition,model in g.CYCLE:
            loss,_,_=g.objective(p,condition,model,6)
            grad,=torch.autograd.grad(loss,p)
            self.assertTrue(bool(torch.isfinite(grad).all()))
            self.assertGreater(float(grad.abs().sum()),0)

    def test_component_core_split(self):
        a=np.zeros((1,24,24))
        a[0,6:12,5:10]=1;a[0,6:12,14:19]=1;a[0,8,10:14]=1
        m=g.component_masks(a)
        self.assertEqual(sum(k=="component" for _,k,_,_ in m),1)
        self.assertEqual(sum(k=="core" for _,k,_,_ in m),2)

    def test_case_and_style_native(self):
        paths=["M4,5H13V19H4Z"]*36
        a=g.masks(paths,g.LABELS,24)
        b=g.masks(paths,g.CASE,24)
        self.assertEqual(a.shape,(36,24,24))
        self.assertEqual(b.shape,(62,24,24))
        self.assertGreater(b[26].sum(),b[0].sum())
        self.assertGreater(g.masks(paths,g.LABELS,24,"bold")[0].sum(),a[0].sum())
        self.assertFalse(np.array_equal(g.masks(paths,g.LABELS,24,"italic")[0],a[0]))
        self.assertGreater(len(g.duplicates(a)),0)

    def test_vector_export(self):
        p=torch.full((36,1,6,5),-2.)
        p[:,:,2:4,2]=2.
        paths=g.export(p)
        self.assertEqual(len(paths),36)
        self.assertTrue(np.all(g.masks(paths,g.LABELS,12).sum((1,2))>0))

    def test_historical_pins(self):
        self.assertEqual(len(g.pins()),19)
        a=g.negative152();b=g.negative147()
        self.assertEqual(a.shape,b.shape)
        self.assertEqual(a.shape,(36,24,24))

if __name__=="__main__":unittest.main()
