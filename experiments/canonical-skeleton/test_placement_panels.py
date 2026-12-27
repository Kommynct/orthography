"""Deterministic synthetic controls. No activation, archived vetoes or observer access."""
from copy import deepcopy
from itertools import product
import json
from unittest import TestCase

import numpy as np

from placement_coverage import equal
from placement_panels import EDGES,VIEWS,compatible,detail,measure,totals
from verify_placement_panels import tally,verify


def observed(n,losses=(),flags=(),axes=()):
    missing = np.zeros((4,n,3,2),bool)
    axis = np.zeros(6,bool)
    cube = np.zeros((6,6,n,n),bool)
    failed,rows = [],[]
    for loc in losses:
        missing[loc] = True
    for k,(i,j) in enumerate(EDGES):
        if k in axes:
            axis[k] = True
            failed.append(len(rows))
        rows.append([i,j,"axis",0,0])
        for v,x,y in product(range(6),range(n),range(n)):
            if (k,v,x,y) in flags:
                cube[k,v,x,y] = True
                failed.append(len(rows))
            rows.append([i,j,VIEWS[v],x,y])
    counts,visits = measure(missing,axis,cube)
    summary = totals(counts)
    reference = tally(losses,failed,rows,n)
    verify(counts,summary,reference,n)
    json.dumps([counts,visits,summary],allow_nan=False)
    return counts,summary,detail(missing,axis,cube)


class Panels(TestCase):
    def test_joint_only_and_direction(self):
        # Base {0,1}, extra choices {2,3}. Only 0's 2 against 1's 3 fails.
        table,summary,info = observed(4,flags=[(0,5,2,3)])
        first = table[0]["hits"]
        self.assertEqual([first[k] for k in ("full","small","old","new","shared")],[4,0,0,4,0])
        self.assertEqual(first["edge"],[1,0,0,0,0,0])
        self.assertEqual(table[1]["hits"]["member"],[0,1,0,0])
        self.assertEqual(table[2]["hits"]["member"],[1,0,0,0])
        self.assertEqual(info["corners"],dict(nominal=0,left=0,right=0,both=1))
        self.assertEqual(summary["bases"],3)

    def test_physical_overlap_and_no_double_count(self):
        t,s,_ = observed(4,[(2,3,1,0),(2,3,1,1)],[(3,0,0,3),(3,1,0,3)])
        self.assertEqual(s["bases"],2)
        self.assertTrue(t[2]["local"] and t[2]["visible"])
        for row in t[:2]:
            hits = row["hits"]
            self.assertEqual(hits["full"],8)
            self.assertEqual(hits["physical"],8)
            self.assertEqual(hits["member"],[0,0,1,0])
            self.assertEqual(hits["edge"],[0,2,0,2,0,2])

    def test_no_conditional_claim_and_identical_positions(self):
        for args in [dict(axes=[4]),dict(losses=[(0,0,0,0)]),dict(flags=[(2,0,0,0)])]:
            t,s,_ = observed(3,**args)
            self.assertEqual(s["vetoes_and_denominators"]["full"],[0,0])
            self.assertTrue(all("hits" not in r for r in t))
        rows,summary,_ = observed(3,flags=[(5,1,2,2)])
        self.assertEqual(rows[0]["hits"]["shared"],1)
        self.assertEqual(summary["vetoes_and_denominators"]["full"],[1,1])

    def test_permutation_and_changed_counts(self):
        # Relabel old 0,1,2,3 as 3,2,1,0. Reverse the edge and its corner.
        a,aa,_ = observed(6,[(3,4,2,1)],[(0,2,3,5),(2,1,0,2),(4,4,2,3)])
        b,bb,_ = observed(6,[(0,4,2,1)],[(5,2,5,3),(2,1,2,0),(1,4,3,2)])
        self.assertEqual(aa,bb)
        for u,v in zip(a,b,strict=True):
            if "hits" in u:
                self.assertEqual(u["hits"]["member"],v["hits"]["member"][::-1])
        wrong = deepcopy(aa)
        wrong["vetoes_and_denominators"]["full"][0] += 1
        self.assertRaises(ValueError,verify,a,wrong,a,6)
        self.assertRaises(ValueError,verify,a,aa,[],6)

    def test_missing_and_capped_domains(self):
        mask = np.ones(3,bool)
        sparse = np.array([False,True])
        domains = {"r":mask,"s":sparse}
        link = np.array([[0,1],[1,0],[0,1]],bool)
        self.assertEqual(compatible(domains,{("r","s"):link})[0],2)
        for data in ({},{("s","r"):link.T},{("r","s"):link.T},{("r","s"):link.astype(float)},
                     {("r","s"):np.ma.array(link,mask=True)}):
            self.assertRaises(ValueError,compatible,domains,data)
        self.assertRaises(RuntimeError,compatible,domains,{("r","s"):link},limit=1)

    def test_float_flags_and_order(self):
        v = np.array([.74,.739,.7])
        self.assertEqual(equal(v,v.copy()),0.)
        for other in [v[::-1],v.astype("f"),np.array([.74,.739,np.nan]),v+1.e-15,v-.01]:
            self.assertRaises(ValueError,equal,v,other)
        self.assertLess(equal(v,v-1.e-14),1.e-12)
