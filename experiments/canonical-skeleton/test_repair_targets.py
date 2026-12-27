"""Synthetic boundary and replay controls. Never draw or read a research start."""
from itertools import combinations,product
import json
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from repair_study import arm,canonical,decision,tally,transfer
from repair_targets import describe,minimum
from test_audit_guard import guard
from test_shared_purchases import Table
from verify_repair_targets import exhaustive,inspect


class Targets(TestCase):
    def test_every_unary_and_pair_failure_set_at_four(self):
        g = (3,8,10,13)
        pairs = list(combinations(g,2))
        for flags in product((False,True),repeat=10):
            bad = [k for k,flag in zip(g,flags[:4],strict=True) if flag]
            conflict = [p for p,flag in zip(pairs,flags[4:],strict=True) if flag]
            cuts,n = minimum(bad,conflict)
            self.assertEqual(cuts,exhaustive(g,bad,conflict))
            self.assertLessEqual(n,7)

    def test_unobserved_is_not_clear_or_a_collision(self):
        g = (0,1,2,3)
        nominal = {p:(.74,)*7 for p in combinations(g,2)}
        full = {p:(.74,)*25 for p in combinations(g,2) if 3 not in p}
        del nominal[2,3]
        row = describe(g,set(),g,{0,1,2},nominal,full)
        self.assertEqual(row["optimistic"],[()])
        self.assertEqual(row["certified"],[(3,)])
        self.assertEqual(row["units"],61)
        self.assertEqual(tally({g:row})[0],[0,1,0,0])
        nominal[0,3] = (float(np.nextafter(.74,1.)),)*7
        other = describe(g,set(),g,{0,1,2},nominal,full)
        self.assertEqual(other["optimistic"],[(0,),(3,)])
        self.assertEqual(other["certified"],[(3,)])

    def test_copies_and_invalid_singleton_survive_missing_scores(self):
        g = (1,2,0,3)
        r = describe(g,{3},["a","b","a","c"],set(),{}, {})
        self.assertEqual(r["optimistic"],[(0,3),(2,3)])
        self.assertEqual(r["certified"],[])
        self.assertEqual(r["copies"],[(0,2)])
        items = [dict(local=dict(key=k),phases=1) for k in ("a","b","a","c")]
        cells = np.full((6,25),np.nan)
        inspect(g,cells,[0,0,0,1,1],items,r)
        self.assertRaises(AssertionError,inspect,g,cells,[0,0,0,1,1],items,dict(r,units=149))
        self.assertRaises(AssertionError,inspect,g,cells,[0,0,0,1,0],items,r)

    def test_sparse_bound_larger_domains_and_ties(self):
        edges = [(0,k) for k in range(2,18)]+[(1,k) for k in range(18,36)]
        self.assertEqual(minimum([],edges)[0],[(0,1)])
        self.assertEqual(minimum([],edges,1)[0],[])
        self.assertEqual(minimum([],[(0,1),(2,3)])[0],[(0,2),(0,3),(1,2),(1,3)])
        self.assertEqual(minimum([],[],0),([()],1))
        self.assertRaises(AssertionError,minimum,[],[(0,0)])
        self.assertRaises(AssertionError,minimum,[],[],True)

    def test_exact_source_and_moving_conflict(self):
        g = (4,5,6,7)
        edges = {p:(.6,) for p in combinations([4,5,6,7,16,17],2)}
        keys = tuple(range(20))
        def record(tags,bad):
            values = dict(edges)
            values.update({p:(.75,) for p in bad})
            return describe(tags,set(),keys,set(keys),values,values)
        pivot = record(g,[(4,5)])
        v = record((16,5,6,7),[(5,16),(7,16)])
        r = transfer(pivot,v,g)
        self.assertTrue(r["direct"] and r["minimum"])
        self.assertEqual(r["result"],"both")
        self.assertEqual(transfer(pivot,record((16,5,6,7),[(7,16)]),g)["result"],"moved")
        u = transfer(pivot,record((16,17,6,7),[]),(8,5,6,7))
        self.assertFalse(u["direct"] or u["minimum"])
        self.assertEqual(u["result"],"pass")

    def test_canonical_permutation_on_unpaid_pairs(self):
        order = [2,0,3,1]
        g = (4,9,14,7)
        permuted = (12,5,6,11)
        keys = tuple(range(20))
        a = describe(g,{9},keys,{4,7,9},{(4,14):(.8,)},{})
        p = describe(permuted,{11},keys,{5,6,11},{(5,12):(.8,)},{})
        self.assertEqual(canonical({g:a},list(range(4))),canonical({permuted:p},order))
        self.assertRaises(AssertionError,canonical,{permuted:p},[1,2,2,3])

    def example(self,folder):
        test = Table(folder)
        old,last = test.reply["journal"]["events"][3:]
        old["tested"] = [old["selected"]]
        last["edits"] = [dict(action="contact motion") for _ in range(4)]
        # Pin identities independently of both the summary and the cover search.
        expected = {(4,5,6,7),(16,9,6,7)}
        with np.load(test.path,allow_pickle=False) as data:
            rows = data["tags"][data["intact"]].tolist()
            self.assertEqual(set(map(tuple,rows)),expected)
        test.report["all"] = dict(complete=dict(supported=len(expected)))
        return test,expected

    def test_two_stage_receipts_dense_replay_and_drift(self):
        with TemporaryDirectory() as folder:
            test,expected = self.example(folder)
            record,raw,_ = arm(test,"A",test.report)
            self.assertEqual(record["passes"],1)
            self.assertEqual(record["control"]["intact"],len(expected))
            self.assertEqual(record["control"]["groups"],881)
            self.assertEqual(len(json.loads(json.dumps(raw))["early"]),256)
            passes = {r["tags"] for r in raw["final"] if r["certified"]==[()]}
            self.assertEqual(passes,expected)
            last = test.reply["journal"]["events"][-1]
            last["requests"][-1]["cost"] = 7
            self.assertRaises(AssertionError,arm,test,"A",test.report)

    def test_unpaid_four_nine_and_known_five_sixteen(self):
        with TemporaryDirectory() as folder:
            test,_ = self.example(folder)
            _,raw,_ = arm(test,"A",test.report)
            rows = {r["tags"]:r for r in raw["final"]}
            pending = rows[4,9,6,7]
            self.assertEqual(pending["views"],[])
            self.assertEqual(pending["missing"],[(4,9)])
            self.assertEqual(pending["units"],25)
            self.assertEqual(pending["optimistic"],[()])
            self.assertEqual(pending["certified"],[(4,),(9,)])
            vetoed = rows[16,5,6,7]
            self.assertEqual(vetoed["missing"],[])
            self.assertEqual(vetoed["collisions"],[(5,16)])
            self.assertEqual(vetoed["optimistic"],[(5,),(16,)])

    def test_wrong_total_names_actual_groups(self):
        with TemporaryDirectory() as folder:
            test,expected = self.example(folder)
            test.report["all"]["complete"]["supported"] = 3
            with self.assertRaises(AssertionError) as error:
                arm(test,"A",test.report)
            reason,name,wanted,actual,groups = error.exception.args[0]
            self.assertEqual((reason,name,wanted,actual),("supported groups","A",3,2))
            self.assertEqual(set(groups),expected)

    def test_archive_plan_and_decision_boundaries(self):
        request = dict(id="one",schema=1,mode="repair-targets",protected="never_read",
                       source_commit="3"*40)
        path = guard.BASE/"results/joint-response/one"
        self.assertEqual(guard.schedule(request,path),("repair_study",))
        def route(reached,persistent):
            case = dict(stranded=True,reached=reached,persistent=persistent,
                        clean=True,pivot=dict(collisions=[(4,5)]),lost=[])
            control = dict(case,reached=False,persistent=False)
            return decision({"demo":dict(arms=dict(A=case,P=control))})["route"]
        self.assertEqual(route(True,True),"motion")
        self.assertEqual(route(False,False),"targeting")
        self.assertEqual(route(True,False),"mixed")
