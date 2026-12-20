import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

import placement_transfer as t


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.x = np.full(39210,.5)
        self.x[1] = .85
        self.y = np.full_like(self.x,.5)
        self.ok = dict(nine=True,full=True)

    def test_offset_partition_including_asymmetric_crosses(self):
        self.assertEqual(t.PHASES[:13],t.terminal.PHASES)
        self.assertEqual(t.PHASES[14],(-.10,.10))
        self.assertEqual(len(set(t.PHASES)),33)
        np.testing.assert_allclose(np.array(t.PHASES[17:])*112/24,
            [(i/8,j/8) for i in (-3,-1,1,3) for j in (-3,-1,1,3)])
        self.assertEqual(len(set(t.MOVES)),16)
        np.testing.assert_array_equal(np.bincount(t.LAYER),[6,900,2016,3168,4320,19584,9216])
        for n,cut in ((9,"nine"),(13,"thirteen"),(17,"seventeen")):
            self.assertEqual([v for i,v in enumerate(t.IDS) if t.CUTS[cut][i]],t.j.index(n))
        for p,q in ((0,32),(32,0),(16,17),(17,16)):
            self.assertEqual(t.layer("14/raw",p,q),5)
        self.assertEqual(t.layer("24/minimized",17,32),6)

    def test_within_matches_cross_product_including_witnesses(self):
        def view(k):
            cloud = np.array([[1.,2.],[3.,2.],[4.,6.+k],[2.,4.]])
            return dict(points={ch:cloud for ch in t.VIEWS})
        groups = [[dict(phases=[view(i+h),view(i+h+1)]) for i in range(4)] for h in (0,1)]
        with TemporaryDirectory() as folder:
            path = Path(folder)
            t.j.measure(groups,t.PHASES[:2],path/"all.npz")
            t.j.measure(groups,t.PHASES[:2],path/"part.npz",within=True)
            with np.load(path/"all.npz") as full, np.load(path/"part.npz") as sub:
                keep = full["keys"][:,2]==full["keys"][:,3]
                self.assertEqual(sub["values"].shape,(12,25))
                for key in ("keys","values","transform","reverse"):
                    np.testing.assert_array_equal(full[key][keep],sub[key])
            with self.assertRaises(ValueError):
                t.j.measure(groups,t.PHASES[:2],path/"bad.npz",within=True,matched=[(0,0,0,1)])

    def test_crossed_only_reversal(self):
        i = t.IDS.index([0,2,"18/raw",3,27])
        self.y[i] = np.nextafter(.74,1.)
        d = t.changes(self.x,self.y,self.x,self.y,self.ok,True)
        self.assertEqual(d["progress"],dict(nine=True,full=False))
        self.assertFalse(d["protected"] or d["replace"])
        self.assertEqual(d["new"],[i])
        self.assertEqual(d["partitions"]["crossed"]["new"],1)
        self.assertEqual(d["partitions"]["fresh"]["new"],0)
        self.y[i] = .74
        self.assertTrue(t.changes(self.x,self.y,self.x,self.y,self.ok,True)["replace"])

    def test_source_guard_support_and_ties(self):
        x,y = self.x,self.y
        self.assertFalse(t.changes(x,y,x,y,dict(nine=False,full=True),True)["protected"])
        result = t.changes(x,y,x,y,self.ok,False)
        self.assertTrue(result["protected"])
        self.assertFalse(result["replace"])
        self.assertFalse(t.changes(x,x,x,x,self.ok,True)["protected"])
        self.assertFalse(t.changes(y,y-.1,y,y-.1,self.ok,True)["protected"])
        x[0] = .91
        y[1] = x[1]
        self.assertFalse(t.changes(x,y,x,y,self.ok,True)["protected"])
        y[1] = .78
        d = t.changes(x,y,x,y,self.ok,True)
        self.assertTrue(d["protected"])
        self.assertFalse(d["replace"])

    def test_missing_nonfinite_flag_and_borderline_gain(self):
        x,y = self.x,self.y
        for bad in (x[:-1],x*np.nan,x+.0001):
            with self.assertRaises(ValueError):
                t.changes(x,y,bad,y,self.ok,True)
        y[1] = .74
        ref = y.copy()
        ref[1] += 1e-9
        with self.assertRaises(ValueError):
            t.changes(x,y,x,ref,self.ok,True)
        y[1],ref[1] = .85-1.2e-6,.85-.8e-6
        d = t.changes(x,y,x,ref,self.ok,True)
        self.assertFalse(d["protected"] or d["partitions"]["full"]["all"]["agrees"])

    def test_atomic_signed_state_replacement_rollback_and_corruption(self):
        def payload(name):
            return t.wire(t.read(t.C3/(name+".json")))
        x,y = payload("line1"),payload("fanTips1")
        self.assertNotEqual(x,y)
        with TemporaryDirectory() as folder:
            for key,ok in (("yes",True),("no",False)):
                path = Path(folder)/(key+".json")
                receipt = t.transaction(path,x,y,ok)
                self.assertEqual(path.read_bytes(),y if ok else x)
                self.assertEqual(receipt["result"],receipt["trial" if ok else "original"])
            row = json.loads(y)
            row[3]["state"]["added"] = ""
            path = Path(folder)/"invalid.json"
            with self.assertRaisesRegex(ValueError,"checkpoint re-export"):
                t.transaction(path,x,t.wire(row),True)
            self.assertEqual(path.read_bytes(),x)
            self.assertFalse(path.with_suffix(".stage").exists())

    def test_alternate_offset_order_and_misplaced_probe(self):
        z = t.j.w.materialize(t.c3.programs()["fanTips1"][1],1,0,"junction")
        hub = z["s"].graph.nodes[1,:2]
        z["phases"].reverse()
        phases = t.PHASES[:5][::-1]
        rows = t.b.trace(z,"area",(3,[hub]),phases=phases)
        self.assertEqual([row["offset"] for row in rows[::3]],list(phases))
        self.assertEqual(len(rows),15)
        self.assertTrue(all(e["incidence"] for row in rows for e in row["extraction"]))
        wrong = t.b.trace(z,"area",(3,[hub+3]),phases=phases)
        self.assertFalse(any(e["incidence"] for row in wrong for e in row["extraction"]))
        with self.assertRaises(ValueError):
            t.b.trace(z,"area",(3,[hub]),phases=t.PHASES[:4])
