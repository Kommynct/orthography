"""Artificial scores and arbitrary open chains. No fresh or historical stimuli."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from shapely.geometry import box

from collective_worker import encoded
from conflict_bending import bend,plan,spread_load
from elastic_edit import a,q
from feasibility_observations import t
from joint_routing import Ledger,links,optimize
from test_path_allocation import Synthetic,fake
from test_shared_wall import stroke
from verify_conflict_bending import check_bend,check_stress
import verify_collective_transaction as audit


class Bending(unittest.TestCase):
    def test_knot_allocation_and_rollback(self):
        signal = np.array([.3,-.51,.9])
        for count in (2,4,6):
            s = q.joint_empty()[0]
            for i in range(count):
                h = 12./count
                path = q.c.line([6.+i*h,12.+.3*(i%2)],[6.+(i+1)*h,12.+.3*((i+1)%2)])
                s,_ = s.insert(path,[1.,1.],(i if i else None,None))
            g = s.graph
            # Reversed cubic storage with unchanged chain direction.
            s = s.replace_graph(a.Graph(g.nodes,tuple((j,i) for i,j in g.edges),g.handles[:,::-1]))
            s = s.surgery(add=box(9.,10.,10.,11.),cut=box(9.2,10.2,9.4,10.4))
            before = q.serial(s)
            for dose in (.07,.48,.98):
                result,info = bend(s,signal,dose)
                self.assertEqual(q.serial(s),before)
                self.assertEqual(result.precision,s.precision)
                self.assertAlmostEqual(result.added.area,s.added.area)
                self.assertAlmostEqual(result.cut.area,s.cut.area)
                self.assertEqual(len(result.graph.edges),count)
                self.assertTrue(a.connected(result.graph))
                written = q.serial(result)
                restored = t.f.restore(written)
                self.assertEqual(written,q.serial(restored))
                self.assertTrue(result.region(q.v.FINE_TOL).equals(restored.region(q.v.FINE_TOL)))
                r = json.loads(encoded(info))
                check_bend(before["graph"],written["graph"],r,signal)
                changed = deepcopy(written["graph"])
                changed["handles"][0][0][1] += .01
                self.assertRaises(AssertionError,check_bend,before["graph"],changed,r,signal)
                r["loads"][0] *= .97
                self.assertRaises(AssertionError,check_bend,before["graph"],written["graph"],r,signal)

    def test_preserve_rival_identity_even_at_equal_totals(self):
        z = np.array([[.4,.7,.3],[.3,-.6,-1.],[-.9,.5,.8],[.8,-.3,-.2]])
        w = .13*(1.-np.eye(4))
        w[0,1] = w[1,0] = w[2,3] = w[3,2] = .62
        order = [2,0,3,1]
        other = w[order][:,order]
        np.testing.assert_allclose(w.sum(1),other.sum(1))
        x = spread_load(z,w)
        self.assertGreater(np.max(abs(x[-1]-spread_load(z,other)[-1])),.001)
        np.testing.assert_array_equal(x[:,order],spread_load(z[order],other))
        self.assertTrue(np.isfinite(spread_load(z,w*0)).all())

    def test_measured_channels_and_tamper(self):
        signal = np.array([[1.,.6,.1],[.4,.7,-1.],[-.8,-1.,.6],[.3,-.2,-.4]])
        groups = [tuple(range(4)),tuple(range(4,8))]
        current = groups[-1]
        edges = set().union(*(links(k) for k in groups))
        log = SimpleNamespace(items=[dict(s=stroke()) for _ in range(4)])
        forward = {((i,c,0),(j,c,0)):.32+.02*i+.03*c for i,j in edges for c in range(7)}
        def rows(x,y):
            return np.array([forward[(x,c,0),(y,c,0)] for c in range(7)])
        log.table = SimpleNamespace(forward=forward,units=len(forward),rows=rows)
        scores = SimpleNamespace(edge=lambda i,j,full:rows(i,j))
        def records():
            return json.loads(encoded([e for s,e in plan(signal,groups[0],current,log)]))
        controls = records()
        check_stress(signal,current,edges,scores,controls)
        forward[(0,1,0),(1,1,0)] = .72
        self.assertRaises(AssertionError,check_stress,signal,current,edges,scores,controls)
        trial = records()
        self.assertNotEqual(trial[0]["amount"],controls[0]["amount"])
        check_stress(signal,current,edges,scores,trial)
        trial[1]["history"][1] += .01
        self.assertRaises(AssertionError,check_stress,signal,current,edges,scores,trial)


class Buying(unittest.TestCase):
    def example(self,finish,defect=False):
        first,second,unknown = (0,1,2,3),(4,1,2,3),(8,1,2,3)
        class Fixture:
            items = [dict(physical=dict(radial=.2)) for _ in range(9)]
            units = 0
            forward = {}
            def local(self,k):
                return dict(score=[int(k==4 and defect),0,0],key=k,margins=[.5])
            def rows(self,i,j,width=1):
                self.units += 18 if {i,j}=={1,4} else 25
                return np.full(25,.71 if {i,j}=={1,4} else .87)
        log = Fixture()
        log.table = log
        book = Ledger(log,[(i,) for i in range(4)])
        book.shifted = set(first)|set(second)|set(unknown)
        book.full = links(first)|(links(second)-{(1,4)})|(links(unknown)-{(1,8)})
        book.known = {p:np.full(25,.81 if p==(0,1) else .52) for p in book.full}
        book.known[1,4] = np.full(7,.71)
        return book.choose([first,second,unknown],25,finish=finish)

    def test_finish_before_an_optimistic_unknown(self):
        winner,event = self.example(True)
        self.assertEqual(winner,(4,1,2,3))
        r, = event["requests"]
        self.assertEqual((r["edge"],r["alternative"],r["finish_cost"]),((1,4),(1,8),18))
        self.assertEqual(self.example(False)[0],(0,1,2,3))
        self.assertEqual(self.example(True,True)[1]["requests"][0]["edge"],(1,8))

    def test_reconstruct_old_spending_and_exclusions(self):
        z = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])
        # Supply real cubic controls at the entrance and exit of the new
        # wave. Keep the table artificial and charge every symbolic call.
        strokes = [stroke() for _ in range(4)]
        class Trial(Synthetic):
            def project(self,states,label,indices=None):
                keys = super().project(states,label,indices)
                if keys[0] in (0,12):
                    for k,state in zip(keys,strokes if keys[0]==0 else states,strict=True):
                        graph = state.graph.serial()
                        self.items[k]["record"]["state"]["graph"] = self.local(k)["axis"] = graph
                return keys
        def proposal(signal,start,current,ledger):
            view = SimpleNamespace(items=[dict(s=s) for s in strokes],table=ledger.table)
            return plan(signal,start,current,view)
        log = Trial([0,1,2,3])
        start = log.project(None,"collective")
        with patch("joint_competition.displace",return_value=(None,{})), \
             patch("joint_routing.allocate",side_effect=fake):
            chosen,result = optimize(z,start,log,planner=proposal)
        reply = log.reply(z,chosen,result)
        guards = dict(axes=[dict(key=log.local(k)["key"]) for k in result["final"]],
                      kept=np.ones((4,1,3,2),bool).tolist())
        with TemporaryDirectory() as tmp,patch.object(audit,"read",return_value=guards):
            def check():
                return audit.inspect_competition(reply,Path(tmp),audit.table(reply["journal"]),
                                                 reopen=True,routing=True,bending=True)[0]
            table = check()
            self.assertLessEqual(table["previous"]["units"],1295)
            self.assertEqual(table["bend"]["earlier"]["size"],81)
            self.assertEqual(table["bend"]["without"]["size"],256)
            moves = reply["journal"]["events"][-1]["requests"]
            self.assertTrue(moves)
            item = reply["journal"]["events"][2]["edits"][1]
            item["samples"][2] += 1
            self.assertRaises(AssertionError,check)
            item["samples"][2] -= 1
            moves[0]["alternative"] = [-1,-1]
            self.assertRaises(AssertionError,check)


if __name__=="__main__":
    unittest.main()
