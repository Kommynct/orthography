"""Pre-draw controls using public fixtures and symbolic ledgers only."""
from copy import deepcopy
from itertools import combinations,product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from collective_worker import encoded
from development_journal import Journal
from development_stability import choose,envelope,select,warnings
from development_table import Table
from elastic_edit import open_path
from joint_routing import optimize
from stability_evidence import propagate,dependence
from test_path_allocation import Synthetic,fake
from test_shared_wall import stroke
import verify_collective_transaction as audit
import verify_stability as check


def observations(level):
    return [dict(phase=h,size=s,slack={"normalized/space0":level if h else .2},
                 fit=[.3,.4],links=[dict(position=.2),dict(position=.25)])
            for h in (0,1) for s in (14,18,24)]


class Stability(unittest.TestCase):
    def test_signed_margins_real_pixels_and_independent_reconstruction(self):
        s = open_path(stroke(),.17,.60)
        logs = []
        for active in (False,True):
            log = Journal(stability=active)
            tag, = log.project([s],"control")
            log.local(tag)
            log.extend([tag],1,"shift")
            log.local(tag)
            logs.append(log)
        before,after = logs
        for k,v in before.pixels().items():
            np.testing.assert_array_equal(v,after.pixels()[k])
        live = json.loads(encoded(after.export()))
        item = live["items"][0]
        self.assertEqual(len(item["local"]["stability"]),6)
        def compare():
            return check.rebuild(item,after.pixels(),0,live["phases"],True)
        rebuilt = compare()
        self.assertEqual(warnings(item["local"]["stability"]),check.changes(rebuilt)["alerts"])
        for j,row in enumerate(rebuilt):
            for n,stage in enumerate(("ink","filtered","normalized")):
                key = stage+"/space0"
                self.assertAlmostEqual(row["slack"][key],.35-row["levels"][key])
                self.assertEqual(row["slack"][key]<0,item["local"]["optical"][j]["spaces"][0][n])
        row = item["local"]["stability"][0]
        row["fit"][1] += .01
        self.assertRaises(AssertionError,compare)
        item["local"].pop("stability")
        self.assertEqual(item,json.loads(encoded(before.export()))["items"][0])

    def test_immutable_nominal_indices_reversal_and_alignment_loss(self):
        table = Table()
        table.track = True
        def field(k):
            tag,c,h = k
            ref = np.array([float(1-h),float(h)])
            vectors = np.full((1200,2),.1)
            vectors[0] = [.69,.71]
            vectors[1,1] = .76 if h and tag==0 and c==3 else .68
            return ref,vectors
        table.field = field
        table.rows(1,0)
        values = table.rows(0,1,2)
        self.assertEqual(table.units,25)
        self.assertAlmostEqual(envelope(values),.83)
        self.assertEqual(table.rows(0,1,2).tolist(),values.tolist())
        self.assertEqual(table.units,25)
        evidence = check.edge_history(table.records,True)[0,1]
        self.assertTrue(evidence["channels"][2]["needs_change"][3])
        self.assertEqual(evidence["channels"][2]["changed"][3],[True,False])
        altered = deepcopy(table.records)
        altered[0]["at_nominal"][1] = .3
        self.assertRaises(AssertionError,check.edge_history,altered,True)

    def test_priority_exact_flags_and_missing_measurements(self):
        choices = [(0,1,2,3),(4,1,2,3),(8,1,2,3)]
        labels = {k:dict(stability=observations(.16)) for k in range(9)}
        labels[0]["stability"] = observations(.1)
        edges = {p:np.full(25,.6) for g in choices for p in combinations(sorted(g),2)}
        edges[1,4][2] = .73
        edges[1,8][0] = .74
        book = SimpleNamespace(log=SimpleNamespace(local=labels.__getitem__),known=edges,
                               full=set(edges),lower=lambda g:([0,0,0,0],0))
        record = dict(tested=choices)
        winner,ranks = choose(book,record)
        self.assertEqual(winner,choices[-1])
        self.assertEqual([v["key"][:2] for v in ranks],[[1,0],[0,1],[0,0]])
        book.full.remove((1,8))
        self.assertRaises(AssertionError,choose,book,record)
        book.lower = lambda g:([0,0,0,float(g[0]==8)],0)
        self.assertEqual(choose(book,record)[0],choices[1])
        book.lower = lambda g:([1,1,0,0],0)
        self.assertEqual(choose(book,record),(choices[0],[]))

    def test_sparse_incompatibility_and_compulsory_members(self):
        domains = [(0,4),(1,5),(2,6),(3,7)]
        # Each individual pair has support. A two-color odd cycle has no joint solution.
        no = {(0,1),(4,5),(1,2),(5,6),(0,2),(4,6)}
        for a,b in combinations(domains,2):
            self.assertTrue(any(tuple(sorted(p)) not in no for p in product(a,b)))
        self.assertFalse(propagate(domains,no)[0])
        no.remove((4,6))
        survivors,visits = propagate(domains,no)
        self.assertEqual(survivors,[(4,1,6,3),(4,1,6,7)])
        self.assertEqual(dependence(survivors)["compulsory"],[1,4,6])
        self.assertLess(visits,16)

    def test_reconstruction_after_purchases_and_permutation(self):
        histories = []
        class Trial(Synthetic):
            sparse = True
            def project(self,states,label,indices=None):
                tags = super().project(states,label,indices)
                for k in tags:
                    self.local(k)["stability"] = observations(.08 if k//4==0 else .17)[:3]
                return tags
            def extend(self,tags,phase,label):
                super().extend(tags,phase,label)
                for k in tags:
                    self.local(k)["stability"] += observations(.08 if k//4==0 else .17)[3:]
            def compare(self,p,r):
                prior = self.table.units
                x = super().compare(p,r)
                if self.table.units>prior:
                    self.table.records[-1]["at_nominal"] = [x,x]
                return x

        for order in ([0,1,2,3],[2,0,3,1]):
            log = Trial(order)
            coeff = np.asarray([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])[order]
            start = log.project(None,"collective")
            with patch("joint_competition.displace",return_value=(None,{})), \
                 patch("joint_routing.allocate",side_effect=fake):
                chosen,result = optimize(coeff,start,log,completion=select)
            reply = log.reply(coeff,chosen,result)
            journal = reply["journal"]
            guards = dict(axes=[dict(key=log.local(k)["key"]) for k in result["final"]],
                          kept=np.ones((4,1,3,2),bool).tolist())
            views = {i:item["local"]["stability"] for i,item in enumerate(journal["items"])}
            with TemporaryDirectory() as tmp,patch.object(audit,"read",return_value=guards), \
                 patch.object(check,"read_views",return_value=views):
                def verify():
                    return audit.inspect_competition(reply,Path(tmp),audit.table(journal),
                               reopen=True,routing=True,economic=True)[0]
                proof = verify()
                self.assertLessEqual(proof["work"]["units"],1295)
                verdict = journal["events"][-1]["stability"]
                self.assertTrue(verdict["passes"])
                def undo(g):
                    return [4*(g[order.index(i)]//4)+i for i in range(4)]
                histories.append((undo(verdict["original"]),undo(result["final"]),
                                  [(undo(r["tags"]),r["key"]) for r in verdict["passes"]]))
                verdict["passes"][0]["key"][0] += 1
                self.assertRaises(AssertionError,verify)
        self.assertEqual(*histories)


if __name__=="__main__":
    unittest.main()
