"""Frozen archive anchors, grid coverage, corruption checks and counterexamples for D6."""
import json
import unittest

import numpy as np

import collision_attribution as c
import collision_evidence as e
import verify_collision_attribution as v
from response_audit import read


class AttributionTests(unittest.TestCase):
    def test_original_table_and_extended_domain(self):
        rows,old = c.archive()
        self.assertEqual(len(rows),39210)
        self.assertEqual(int((old>.74).sum()),6460)
        keys = np.asarray(list(c.domain()),dtype=np.int16)
        idx = dict(transforms=c.d.GRID,phases=c.t.PHASES,directions=["right_to_left","left_to_right"],
                   roles=list(c.KINDS),grids=list(c.GRIDS),grid_membership=c.t.c3.grids(c.d.GRID))
        lookup,masks = v.layout(keys,idx)
        self.assertEqual(len(lookup),46533)
        self.assertEqual(masks.sum(1).tolist(),[240,1104,1200])
        self.assertIn((1,2,14,1,1,24,31),lookup)
        self.assertIn((1,2,14,2,1,24,31),lookup)
        self.assertIn((1,2,14,1,3,24,31),lookup)
        with self.assertRaises(AssertionError):
            v.layout(keys[:-1],idx)
        keys[-1] = keys[0]
        with self.assertRaises(AssertionError):
            v.layout(keys,idx)

    def test_real_peak_two_directions_three_grids_and_cache(self):
        points = c.inputs()
        a,b = (1,14,1,24),(2,14,1,31)
        x,y = points[a],points[b]
        duplicate = (1,14,1,0)
        keys = [(1,2,14,1,1,24,31),(1,2,14,1,1,0,31)]
        values,tr,work = c.score(keys,{a:x,b:y,duplicate:x.copy()})
        self.assertEqual(work["directed_evaluations"],2400)
        self.assertEqual(work["directed_reused"],2)
        self.assertTrue(np.array_equal(values[0],values[1]))
        self.assertAlmostEqual(values[0,:,2].max(),.8709127130974708,delta=1e-12)
        for direction,(src,tgt) in enumerate(((y,x),(x,y))):
            z = c.d.fields(src,c.d.GRID)@c.d.fields(tgt,c.d.IDENTITY)[0]
            for h,m in enumerate(c.t.c3.grids(c.d.GRID)):
                selected = tr[0,direction,h]
                self.assertTrue(m[selected])
                self.assertAlmostEqual(z[m].max(),values[0,direction,h],delta=1e-12)
                self.assertAlmostEqual(z[selected],values[0,direction,h],delta=1e-12)

    def test_projection_retains_samples_at_every_offset(self):
        points = c.inputs()
        self.assertEqual(len(points),795)
        for s in c.SIZES:
            for k in (1,2):
                for p in range(33):
                    source,flat = points[2,s,k,p],points[2,s,k+2,p]
                    self.assertTrue(np.array_equal(source[:,0],flat[:,0]))
                    self.assertFalse(flat[:,1].any())
                    self.assertFalse(np.shares_memory(source,flat))

    def test_flag_flip_inside_numeric_tolerance_is_rejected(self):
        value = np.array([.74])
        for other in (np.nextafter(.74,1.),.74-2e-12,np.nan):
            with self.assertRaises(AssertionError):
                v.compare(value,np.array([other]))
        self.assertLess(v.compare(value,value-1e-13),1e-12)

    def test_all_patterns_include_single_sided_and_joint_losses(self):
        bits = np.array([[bool(k&mask) for k in range(16)] for mask in (8,4,2,1)])
        self.assertEqual(e.counts(*bits).tolist(),[1]*16)
        self.assertEqual(np.flatnonzero(e.counts(*bits[:,[5,3,1]])).tolist(),[1,3,5])
        self.assertEqual(e.counts(*bits[:,[5]])[5],1)

    def test_simple_chain_requires_continuity_and_monotonicity(self):
        left = np.array([[1.,0],[0,0],[0,1]])
        right = np.array([[0.,1],[0,2],[1,2]])
        self.assertTrue(e.monotone([left,right]))
        self.assertTrue(e.monotone([right[::-1],left[::-1]]))
        self.assertFalse(e.monotone([left,right+1.]))
        self.assertFalse(e.monotone([left,left[::-1]]))
        self.assertFalse(e.monotone([]))

    def test_actual_minimized_spur_and_fitted_controls(self):
        guard = read(c.PRIOR/"11-guards.json")["traces"][1][63]
        self.assertEqual(guard["first_loss"],["minimized","incidence"])
        with np.load(c.PRIOR/"11-audit-pixels.npz",allow_pickle=False) as data:
            ink = data["ink"][1,21]
            raw,mini = data["masks_14"][1,21]
        record = e.trace(ink,14,raw,mini)
        self.assertEqual(record["raw"],(1,0,0,2,0))
        self.assertEqual(record["minimized"],(1,0,0,3,1))
        self.assertFalse(record["pruning_changed"])
        item = json.loads(json.dumps(record,default=lambda x:x.tolist()))
        v.fitted(ink,14,item)
        item["pieces"][0][0][0] += 1
        with self.assertRaises(AssertionError):
            v.fitted(ink,14,item)
