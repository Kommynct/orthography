"""Incidence and evidence controls. No activation streams or score searches."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from shapely.geometry import box

import active_pair as search
from adaptive_axes import certificate
from elastic_edit import a,open_path,q,spread
from network_growth import grow,project
from test_active_pair import Symbolic
import verify_collective_transaction as check


class Growth(unittest.TestCase):
    def test_free_rooted_closed_and_branched(self):
        line = q.joint_empty()[0]
        for k in range(4):
            line,_ = line.insert(q.c.line([6.+3*k,12.],[9.+3*k,12.]),[1.,1.],
                                 (k if k else None,None))
        for s in (line,open_path(line,.17,.58),open_path(line,.12,1.),spread(line,.2)):
            source = s.surgery(add=box(10.,11.,11.,12.),cut=box(10.2,11.2,10.4,11.4))
            parent = q.serial(source)
            for join in (False,True):
                trial,report = grow(source,join,np.array([.3,-.55,.72]),0.,.3)
                check.growth_proof(parent["graph"],q.serial(trial)["graph"],report,join)
                self.assertEqual(parent,q.serial(source))
                self.assertEqual(source.precision,trial.precision)
                self.assertAlmostEqual(source.cut.area,trial.cut.area)
                self.assertAlmostEqual(source.added.area,trial.added.area)
                self.assertTrue(a.connected(trial.graph))
                self.assertTrue(np.isfinite(trial.graph.pack()).all())
                for (i,j),(p,r) in zip(trial.graph.edges,a.curves(trial.graph),strict=True):
                    self.assertTrue(np.array_equal(p[[0,-1]],trial.graph.nodes[[i,j],:2]))
            if s is line:
                key,issues = certificate(trial.graph)
                self.assertFalse(issues)
                self.assertEqual((key,[]),certificate(trial.graph,True))

    def test_contraction_is_an_axis_operation(self):
        s = q.joint_empty()[0].insert(q.c.line([0.,12.],[24.,12.]),[1.,1.])[0]
        shorter,k = project(s,np.array([1.,0.]),1.)
        self.assertLess(k,1.)
        self.assertGreaterEqual(k,.68)
        self.assertEqual(s.graph.edges,shorter.graph.edges)
        self.assertLess(np.ptp(shorter.graph.nodes[:,0]),24.)
        self.assertAlmostEqual(shorter.graph.nodes[:,0].mean(),12.,places=7)

    def test_matched_crosses(self):
        domains = [[0],[1,16,18,20,22],[2],[3,17,19,21,23]]
        groups = set(product(*domains))
        sets = check.contrast_groups(groups)
        self.assertEqual(sets["reach"]&sets["growth"],{(0,1,2,3)})
        self.assertIn((0,16,2,23),sets["mixed"])
        self.assertEqual(set.union(*sets.values()),groups)
        self.assertRaises(AssertionError,check.contrast_groups,groups-{(0,16,2,23)})


class Record(Symbolic):
    def project(self,states,label,indices=None):
        tags = super().project(states,label,indices)
        edges = [(0,1)]
        if label=="branch":
            edges += [(0,2),(0,3),(1,4),(1,5)]
        if label=="join":
            edges += [(0,2),(2,3),(3,0),(1,4),(4,5),(5,1)]
        for k in tags:
            graph = dict(edges=edges,nodes=list(range(2 if len(edges)==1 else 6)))
            self.items[k]["record"]["state"]["graph"] = graph
            self.local(k)["axis"] = graph
        return tags


class Trace(unittest.TestCase):
    def test_schedule_and_false_claim(self):
        def outlet(s,join,c,loss,pressure):
            return s,dict(pressure=pressure,observed_loss=loss,action="join" if join else "branch",
                          outlets=2,inserted=False,link=[0],contraction=.85)
        def move(s,val,c,loss,pressure):
            return s,dict(step=val,paths=[1],observed_loss=loss,pressure=pressure)
        log = Record([0,1,2,3])
        coeff = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])
        start = log.project(None,"collective")
        with patch("joint_competition.displace",return_value=(None,{})), \
             patch.object(search,"restore",side_effect=move),patch("network_growth.grow",side_effect=outlet):
            outcome,decision = search.optimize(coeff,start,log,compare=True)
        packet = log.reply(coeff,outcome,decision)
        guards = dict(axes=[dict(key=log.local(k)["key"]) for k in decision["final"]],
                      kept=np.ones((4,1,3,2),bool).tolist())
        with TemporaryDirectory() as tmp,patch.object(check,"read",return_value=guards):
            scores = check.table(packet["journal"])
            report,_ = check.inspect_competition(packet,Path(tmp),scores,compare=True)
            self.assertEqual([x["nominal"]["bounds"]["all"]["choices"]
                             for x in report["contrasts"].values()],[9,9,8])
            packet["journal"]["events"][5]["edits"][1]["action"] = "join"
            self.assertRaises(AssertionError,check.inspect_competition,packet,Path(tmp),scores,True)


if __name__=="__main__":
    unittest.main()
