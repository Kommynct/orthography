"""Controls on known curves, synthetic masks and symbolic comparison receipts."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from shapely.geometry import box

from completion_order import purchase
from development_journal import Journal
from elastic_edit import a,open_path,q
from feasibility_observations import t
from joint_routing import optimize
from terminal_reserve import measure,reallocate,resize,split
from test_path_allocation import Synthetic
from test_shared_wall import stroke
import verify_collective_transaction as audit
from verify_terminal_reserve import from_ink,partition,walk
from verify_turn_pixels import capture,congruent


def tee():
    x = np.zeros((64,64),bool)
    x[32,20:45] = True
    x[26:32,32] = True
    return x


class Reserve(unittest.TestCase):
    def test_shortcut_and_threshold(self):
        x = tee()
        for mask in (x,x.T,x[::-1]):
            self.assertEqual(walk(mask),[6.,12.,12.])
            for span,sign in ((55,-1),(56,0),(57,1)):
                r = measure(mask,24,span)
                self.assertEqual(np.sign(r["room"]),sign)
                y = q.sr.sk._prune_subvisual_terminal_branches(mask,r["limit"])
                self.assertEqual(int((mask & ~y).sum()),6 if sign<=0 else 0)
        x[25,31] = True
        self.assertAlmostEqual(walk(x)[0],6.+np.sqrt(2.))
        np.testing.assert_allclose(measure(x,14,62)["lengths"],walk(x))
        self.assertIsNone(measure(np.eye(64,dtype=bool),14,73)["room"])

    def test_projection_and_pruning_preserve_existing_results(self):
        s = open_path(stroke(),.17,.60)
        log = Journal()
        k, = log.project([s],"probe")
        local = log.local(k)
        self.assertEqual(len(local["optical"]),3)
        first = log.items[k]["d"]
        original = q.sr.sk._prune_subvisual_terminal_branches
        with capture() as seen:
            fresh = a.describe(s.graph,region_override=first["region"])
        self.assertIs(q.sr.sk._prune_subvisual_terminal_branches,original)
        for row,pair,raw_old in zip(local["optical"],fresh["stages"],first["stages"],strict=True):
            np.testing.assert_array_equal(pair,raw_old)
            limit,raw,after = seen.pruning[id(pair[0])]
            self.assertTrue(congruent(raw,pair[0]))
            self.assertTrue(np.all(~after | raw))
            independent = from_ink(pair[0],first["ink"],0,row["size"])
            self.assertEqual(independent["span"],row["span"])
            estimate = measure(pair[0],row["size"],row["span"])
            self.assertEqual(limit,estimate["limit"])
            self.assertAlmostEqual(limit,independent["limit"])
            np.testing.assert_allclose(independent["lengths"],estimate["lengths"])

    def junctions(self):
        base,(_,middle) = q.joint_empty()[0].insert(q.c.line([4.,10.],[7.,10.]),[1.,1.])
        def extend(node,end):
            nonlocal base
            line = q.c.line(base.graph.nodes[node,:2],end)
            base,(src,dst) = base.insert(line,[1.,1.],(node,None))
            self.assertEqual(src,node)
            return dst
        left = extend(middle,[10.,10.])
        tip = extend(left,[10.,6.])
        right = extend(left,[14.,10.])
        np.testing.assert_array_equal(base.graph.nodes[[left,tip,right]],
                                      [[10.,10.,1.],[10.,6.,1.],[14.,10.,1.]])
        return base,left,tip,right

    def test_previous_tip_cannot_be_used_for_second_junction(self):
        base,left,tip,right = self.junctions()
        before = q.serial(base)
        self.assertNotEqual(tip,right)
        for end in ([17.,10.],[14.,15.]):
            edge = q.c.line([14.,10.],end)
            with self.assertRaisesRegex(ValueError,"attachment must match position and radius"):
                base.insert(edge,[1.,1.],(tip,None))
            self.assertEqual(q.serial(base),before)

    def test_both_directions_and_signed_multiedge_attachments(self):
        base,left,tip,right = self.junctions()
        for end in ([17.,10.],[14.,15.]):
            base,(node,_) = base.insert(q.c.line([14.,10.],end),[1.,1.],(right,None))
            self.assertEqual(node,right)
        degree = np.bincount(np.ravel(base.graph.edges))
        self.assertEqual(degree[[left,tip,right]].tolist(),[3,1,3])
        self.assertEqual(sorted(degree.tolist()),[1,1,1,1,2,3,3])
        state = base.surgery(add=box(9.,9.,10.,10.),cut=box(9.2,9.2,9.4,9.4))
        before = q.serial(state)
        parts = split(state.graph)
        self.assertEqual(len(parts[0]),4)
        self.assertEqual(partition(before["graph"])["free"],[0,1,2,4,5])
        local = dict(cavities=[],losses=[])
        for room,drive,sign in ((2.,.8,-1),(1.,-.6,1),(-.01,1.,1),(None,1.,1)):
            views = [dict(lengths=[] if room is None else [4.]*4,room=room)]
            trial,r = resize(state,parts,views,local,drive)
            self.assertEqual(np.sign(r["scales"][0]-1.),sign)
            self.assertTrue(a.connected(trial.graph))
            for i,(u,v) in enumerate(state.graph.edges):
                f = r["scales"][int(i==3)]
                delta = lambda g:g.nodes[v,:2]-g.nodes[u,:2]
                np.testing.assert_allclose(delta(trial.graph),delta(state.graph)*f,atol=1.e-10)
            for layer in ("added","cut"):
                self.assertAlmostEqual(getattr(state,layer).area,getattr(trial,layer).area)
            self.assertEqual(state.precision,trial.precision)
            self.assertEqual(before,q.serial(state))
            packet = q.serial(trial)
            self.assertEqual(packet,q.serial(t.f.restore(packet)))
        branch = open_path(stroke(),.1,.55)
        trial,r = resize(branch,split(branch.graph),[dict(lengths=[7.],room=1.)],
                         dict(cavities=[([0.,0.],1.5)],losses=[[0,0,[["filtered","space0"]]]]),.8)
        self.assertGreater(r["trim"],0.)
        self.assertGreater(r["scales"][1],1.)
        self.assertEqual(trial.graph.edges,branch.graph.edges)

    def test_whole_ledger_excluded_donors_permutation_and_tamper(self):
        # Fixed masks on symbolic ledgers. Independent real raster coverage above.
        ink = np.ones((112,112),np.float32)
        raw = tee()
        sample = dict(ink=ink,stages=[(raw,raw)]*3)
        line = stroke()
        states = [open_path(line,.10+.03*i,.55+.02*i) for i in range(4)]
        class Trial(Synthetic):
            sparse = True
            def update(self,k,h):
                item = self.items[k]
                item["phases"][h] = sample
                item["local"]["optical"].extend(dict(phase=h,size=s,span=112) for s in (14,18,24))
            def project(self,proposals,label,indices=None):
                tags = super().project(proposals,label,indices)
                for k in tags:
                    state = states[self.order[k%4]] if 4<=k<8 else proposals[k%4] if k>=16 else line
                    self.items[k]["actual"] = state
                    graph = state.graph.serial()
                    self.items[k]["record"]["state"]["graph"] = graph
                    self.local(k).update(axis=graph,cavities=[],optical=[])
                    self.update(k,0)
                return tags
            def extend(self,tags,phase,label):
                super().extend(tags,phase,label)
                for k in tags:
                    self.update(k,phase)
        def propose(log,pivot,panel,signal,loads):
            self.assertFalse(set(pivot).intersection(range(4,8)))
            view = SimpleNamespace(items=[dict(z,s=z["actual"]) for z in log.items],local=log.local)
            return reallocate(view,pivot,panel,signal,loads)
        histories = []
        for order in ([0,1,2,3],[2,0,3,1]):
            log = Trial(order)
            coeff = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])[order]
            start = log.project(None,"collective")
            with patch("joint_competition.displace",return_value=(None,{})):
                selected,result = optimize(coeff,start,log,reallocate=propose,completion=purchase)
            reply = log.reply(coeff,selected,result)
            journal = reply["journal"]
            guards = dict(axes=[dict(key=log.local(k)["key"]) for k in result["final"]],
                          kept=np.ones((4,1,3,2),bool).tolist())
            with TemporaryDirectory() as tmp,patch.object(audit,"read",return_value=guards):
                path = Path(tmp)
                (path/"search").mkdir()
                np.savez_compressed(path/"search"/"pixels.npz",**log.pixels())
                def verify():
                    return audit.inspect_competition(reply,path,audit.table(journal),
                               reopen=True,routing=True,economic=True,reserve=True)[0]
                proof = verify()
                self.assertLessEqual(proof["work"]["units"],1295)
                self.assertEqual(proof["reserve"]["without"]["size"],256)
                self.assertEqual(proof["reserve"]["withheld"]["size"],1)
                edits = journal["events"][-1]["edits"]
                histories.append([journal["items"][16+order.index(i)]["local"]["axis"] for i in range(4)])
                self.assertEqual([z["source"] for z in edits],[4,5,6,7])
                for target,key in ((edits[1],"drive"),(edits[2]["views"][0],"span"),
                                   (edits[3],"source"),(edits[0]["scales"],0)):
                    value = target[key]
                    target[key] += 1
                    self.assertRaises(AssertionError,verify)
                    target[key] = value
        self.assertEqual(*histories)


if __name__=="__main__":
    unittest.main()
