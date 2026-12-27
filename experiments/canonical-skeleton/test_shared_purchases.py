"""Generated tables only. Include a pass outside the two-choice block."""
from itertools import combinations,product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from purchase_study import inspect,receipts,score_parts
from shared_purchases import certify,links,useful
from verify_shared_purchases import rankings,validate


class Table:
    def __init__(self,folder):
        pivot = [4,5,6,7]
        trial = [16,17,18,19]
        items = []
        shifted = set(range(4,15))|set(trial)
        for k in range(20):
            n = 1+int(k in shifted)
            items.append(dict(phases=n,export=dict(physical=dict(radial=.25)),
                local=dict(key=[k],score=[int(k>16),0,0],margins=[.5]*n)))
        raw = []
        def batch(a,b):
            for c in range(7):
                for i,j in product(range(2 if c else 1),repeat=2):
                    peak = .8 if {a,b}=={16,5} else .5
                    raw.append(dict(left=[a,c,i],right=[b,c,j],maxima=[peak,.25]))
        for a,b in combinations(pivot,2):
            batch(a,b)
        old = dict(selected=pivot,units=len(raw),known=list(combinations(pivot,2)))
        for b in (5,6,7):
            batch(16,b)
        tail = []
        for b in (16,6,7):
            batch(9,b)
            tail.extend(dict(edge=[9,b],cost=c) for c in (7,18))
        nom,full = receipts(raw)
        last = dict(start=pivot,trial=trial,selected=pivot,matched=pivot,blocked=[17,18,19],
                    units=len(raw),paid=75,known=sorted(full),requests=tail)
        tags = np.array(list(product(*(range(i,20,4) for i in range(4)))))
        numbers = np.full((625,6,25),np.nan)
        local = np.zeros((625,5),dtype=int)
        for i,g in enumerate(tags.tolist()):
            local[i,:4] = [int(k>16) for k in g]
            for j,(a,b) in enumerate(combinations(g,2)):
                if tuple(sorted((a,b))) in full:
                    numbers[i,j,:] = .8 if {a,b}=={5,16} else .5
        # Construct local columns explicitly and expand the constant rows.
        partial = np.zeros((625,10))
        partial[:,0] = local.max(axis=1)
        partial[:,1] = local.sum(axis=1)
        partial[:,7:9] = [-.5,.25]
        coeff = [[float(i)] for i in range(4)]
        ties = [sorted((coeff[i],int(k)//4) for i,k in enumerate(g)) for g in tags]
        ranks,active,done = rankings(numbers,partial,ties)
        partial[:] = [r[0] for r in ranks]
        last["tested"] = [tags[i].tolist() for i in sorted(np.flatnonzero(done),key=ranks.__getitem__)]
        self.path = Path(folder)/"fixture.npz"
        np.savez(self.path,tags=tags,partial_scores=numbers,covered=np.isfinite(numbers),
                 shifted_defects=local,partial=partial,matched=list(product(*zip(pivot,trial))),
                 intact=active&done)
        self.reply = dict(input=dict(order=list(range(4))),activation=dict(coefficients=coeff),
            journal=dict(events=[{},{},{},old,last],items=items,cost=35,
                         table=dict(records=raw,units=len(raw))))
        self.report = dict(work=dict(before=150,matched=75),choice=dict(tags=pivot),
                           matched=dict(complete=dict(supported=1)))

    def read(self,name):
        return json.loads(json.dumps(self.reply))

    def file(self,name):
        return self.path


class Purchases(TestCase):
    def test_shared_edge_saves_an_outside_pass(self):
        with TemporaryDirectory() as folder:
            sample = Table(folder)
            r,_ = inspect(sample,"A",sample.report)
            plans,checks = r["decisions"],r["controls"]
            self.assertEqual(plans["matched"]["saved"],54)
            self.assertEqual(plans["shifted"]["saved"],18)
            self.assertEqual(plans["all"]["skipped"],[(5,16)])
            self.assertEqual(checks["matched"]["tail_lost"],[(16,9,6,7)])
            self.assertGreater(checks["matched"]["outside"],0)
            self.assertFalse(checks["all"]["tail_lost"])
            self.assertEqual(checks["shifted"]["tail_passes"],2)
            self.assertEqual(checks["shifted"]["upper"],18)

    def test_duplicate_missing_or_unstable_evidence(self):
        with TemporaryDirectory() as folder:
            sample = Table(folder)
            data = sample.reply["journal"]["table"]["records"]
            self.assertRaises(AssertionError,receipts,data+[data[0]])
            with self.assertRaises((AssertionError,KeyError)):
                receipts(data[:-1])
            data[0]["maxima"][1] = .71
            self.assertRaises(AssertionError,inspect,sample,"A",sample.report)
            data[0]["maxima"][1] = float("nan")
            self.assertRaises(AssertionError,receipts,data)

    def test_orient_displacements_in_both_directions(self):
        tags = np.asarray(list(product(*(range(i,20,4) for i in range(4)))))
        cube = np.full((625,6,25),np.nan)
        at = np.flatnonzero((tags[:,0]==16)&(tags[:,1]==5))
        rows = np.arange(25,dtype=float)/32.
        cube[at,0,0] = 0.
        cube[at,0,1:] = rows[1:].reshape(6,2,2).swapaxes(1,2).ravel()
        arguments = (tags,{(5,16):rows[[0,1,5,9,13,17,21]]},{(5,16):rows})
        validate(cube,*arguments)
        cube[at[3],0] = rows
        self.assertRaises(AssertionError,validate,cube,*arguments)

    def test_bound_is_exact_at_the_ceiling_and_includes_rank(self):
        f = ((0,0,0),.2,.3,(0,))
        equal = score_parts(f,[.74])
        failed = score_parts(f,[np.nextafter(.74,1.)])
        self.assertTrue(useful(equal,equal))
        self.assertFalse(useful(failed,equal))
        self.assertTrue(useful(failed,score_parts(f,[.79])))
        self.assertFalse(useful(failed,failed))
        self.assertLessEqual(score_parts(f,[.2]),score_parts(f,[.2,.1]))

    def test_ambiguous_priority_incomplete_anchor_and_regression(self):
        base = (0,1,2,3)
        extra = (4,1,2,3)
        group = [base,extra]
        need = links(extra)-links(base)
        def rank(g):
            return ((0,0,0,0,1),g)
        arguments = (group,group,links(base),need,rank,lambda e:.2,lambda e:None)
        self.assertRaises(ValueError,certify,*arguments,[0]*5)
        self.assertRaises(ValueError,certify,group,group,set(),links(base)|links(extra),
                          *arguments[4:],list(range(5)))
        self.assertRaises(ValueError,certify,group,group,links(base),set(),
                          *arguments[4:],list(range(5)))
        states = {k:rank(k) for k in group}
        def pay(e):
            states[extra] = ((0,0,0,0,0),extra)
        self.assertRaises(ValueError,certify,*arguments[:4],states.__getitem__,
                          lambda e:.2,pay,list(range(5)))

    def test_passing_ties_permutation_and_complete_incumbent(self):
        def example(order):
            base = tuple(order)
            other = tuple(k+4 if k==0 else k for k in order)
            kept = [base,other]
            paid = []
            result = certify(kept,kept,links(base),links(other)-links(base),
                lambda g:((0,0,0,0),tuple(sorted(g))),lambda e:.72,
                paid.append,[(i%4,i//4) for i in range(8)])
            self.assertEqual(result["leader"],base)
            self.assertEqual(result["charged"],54)
            self.assertEqual(paid,[(3,4),(2,4),(1,4)])
            self.assertEqual(result["saved"],0)
        example([0,1,2,3])
        example([2,0,3,1])
        best = (0,1,2,3)
        self.assertEqual(certify([best],[best],links(best),set(),lambda g:((0,)*4,g),
            None,None,None)["steps"],[])
