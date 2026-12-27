"""Public invented paths only. No held outcomes or activation draws."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from collective_worker import encoded
from elastic_edit import a,q
from test_shared_wall import stroke
import turn_distribution as motion
import turn_evidence as evidence
import verify_turn_distribution as reader


BLUR = 24.*.65/14.
XY = np.array([[4.,4.],[4.,10.],[4.,15.],[10.,15.],[16.,14.]])


def state(branch=False):
    xy = XY.copy()
    edges = [(1,0),(1,2),(3,2),(3,4)]
    if branch:
        xy = np.vstack([xy,[19.,10.],[19.,18.]])
        edges += [(4,5),(6,4)]
    g = a.Graph(np.column_stack([xy,np.linspace(.94,1.07,len(xy))]),
                tuple(edges),np.zeros((len(edges),2,2)))
    return q.joint_empty()[0].replace_graph(g)


def mask(points):
    z = np.zeros((8,8),bool)
    for p in points:
        z[p] = True
    return z


class Distribution(TestCase):
    def test_bounds_and_coordinate_changes(self):
        expected,r = motion.distribute(XY,BLUR)
        self.assertEqual(r["reason"],"apply")
        self.assertTrue(np.all(np.diff(expected,axis=0)>0.))
        self.assertTrue(np.all((0.<r["gain"]) & (r["gain"]<1.)))
        reader.derive(XY,BLUR,json.loads(encoded(r)))
        self.assertTrue(np.all(abs(r["gain"]*r["offset"])<=abs(XY[-1]-XY[0])/2.-BLUR+1.e-12))
        for target,source in ((expected[::-1],XY[::-1]),(expected[:,::-1],XY[:,::-1]),
                              (18.-expected,18.-XY),(expected+[1.25,-30.],XY+[1.25,-30.])):
            z,row = motion.distribute(source,BLUR)
            np.testing.assert_allclose(z,target,rtol=0.,atol=1.e-12)
            reader.derive(source,BLUR,row)

    def test_reversed_edges_and_actual_junction(self):
        for branch in (False,True):
            original = state(branch)
            prior = original.graph.serial()
            trial,proof = motion.project(original,BLUR)
            self.assertEqual(prior,original.graph.serial())
            self.assertTrue(proof["applied"])
            self.assertEqual(len(proof["paths"]),1)
            self.assertEqual(proof["paths"][0]["vertices"],[0,1,2,3,4])
            self.assertEqual(original.graph.edges,trial.graph.edges)
            np.testing.assert_array_equal(original.graph.nodes[:,2],trial.graph.nodes[:,2])
            reader.verify(*json.loads(encoded([proof,trial.graph.serial()])),BLUR)
            if branch:
                np.testing.assert_allclose(np.diff(trial.graph.nodes[4:,:2],axis=0),
                                           np.diff(original.graph.nodes[4:,:2],axis=0),atol=1.e-12)

    def test_depth_and_length_fallbacks(self):
        # Zero travel along y would erase the excursion. The short version
        # keeps its depth but cannot retain sixteen physical spans.
        X = np.array([[4.,4.],[10.,11.],[16.,4.]])
        short = np.array([[0.,0.],[0.,3.9],[3.9,3.9]])
        crowded = np.array([[0.,i*1.25] for i in range(9)]+
                           [[i*1.25,10.] for i in range(1,9)])
        for x,blur,why in ((X,BLUR,"depth"),(short,0.,"apply"),
                           (crowded,BLUR,"length")):
            out,r = motion.distribute(x,blur)
            self.assertEqual(r["reason"],why)
            reader.derive(x,blur,r)
        base = stroke()
        same,proof = motion.project(base,BLUR)
        self.assertIs(same,base)
        self.assertFalse(proof["applied"])
        self.assertEqual(proof["paths"][0]["reason"],"shallow")
        reader.verify(*json.loads(encoded([proof,base.graph.serial()])),BLUR)

    def test_reject_corruption_and_missing_paths(self):
        trial,r = motion.project(state(True),BLUR)
        proof,graph = json.loads(encoded([r,trial.graph.serial()]))
        for category in ("applied","gain","omission","length","handles","attachment","radius"):
            p,g = deepcopy(proof),deepcopy(graph)
            if category=="applied":
                p["applied"] = False
            if category=="gain":
                p["paths"][0]["gain"][1] += .02
            if category=="omission":
                p["paths"] = []
            if category=="length":
                p["paths"][0]["shortest"] += .1
            if category=="handles":
                g["handles"][0][1][0] += .1
            if category=="attachment":
                g["nodes"][4][0] += .1
            if category=="radius":
                g["nodes"][0][2] += .1
            self.assertRaises(AssertionError,reader.verify,p,g,BLUR)

    def test_only_contact_and_matching_histories(self):
        rows = [(state(),dict(action="contact motion",blur=BLUR)),
                (stroke(),dict(action="contact motion",blur=BLUR)),
                (state(True),dict(action="terminal reserve")),
                (stroke(),dict(action="open sweep"))]
        histories = []
        for order in ([0,1,2,3],[2,0,3,1]):
            with patch.object(motion,"contact",return_value=[rows[i] for i in order]):
                result = motion.reallocate(None,None,None,None,None)
            history = [(q.serial(result[order.index(i)][0]),result[order.index(i)][1]) for i in range(4)]
            self.assertEqual([e.get("distribution",{}).get("applied") for _,e in history],
                             [True,False,None,None])
            histories.append(encoded(history))
        self.assertEqual(*histories)

    def test_pixel_walk_diagonals_spurs_and_disconnection(self):
        line = mask([(0,0),(1,1),(2,2),(2,3),(3,3),(4,4)])
        reverse = mask([(0,0),(1,1),(2,2),(3,2),(4,1),(5,0)])
        for z,value in ((line,0),(reverse,2)):
            for k in range(4):
                self.assertEqual(evidence.backtrack(np.rot90(z,k)),value)
                self.assertEqual(evidence.backtrack(np.fliplr(np.rot90(z,k))),value)
        cross = [(3,2),(3,3),(3,4),(2,3)]
        square = [(2,2),(2,3),(3,2),(3,3)]
        for extra in (cross,square,[(1,1),(2,2),(7,7)],[(1,2)],[]):
            self.assertIsNone(evidence.backtrack(mask(extra)))

    def test_sealed_layout_tag_mapping_and_unavailable_rivals(self):
        good = mask([(0,1),(1,2),(2,3)])
        bad = mask([(3,2),(3,3),(3,4),(2,3)])
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)/"A"
            (folder/"search").mkdir(parents=True)
            def pixels(path,shape):
                np.savez_compressed(path,**{f"masks_{s}":np.broadcast_to(
                    np.stack([good,bad]),(*shape,2,8,8)) for s in (14,18,24)})
            pixels(folder/"search"/"pixels.npz",(35,))
            pixels(folder/"A-audit-pixels.npz",(4,33))
            tags = [16,17,18,19]
            edits = [dict(distribution=dict(applied=True)),{},{},{}]
            simple = state().graph.serial()
            other = state(True).graph.serial()
            items = [dict(local=dict(axis=simple if i==16 else other,score=[0]*3),
                          phases=1 if 11<=i<16 else 2) for i in range(20)]
            event = dict(start=list(range(4)),selected=tags,edits=edits)
            journal = dict(items=items,events=[event])
            fits = [dict(slot=0,phase=h,size=s,new=True,fallback=None,primitives=[])
                    for h in range(33) for s in (14,18,24)]
            (folder/"turns.json").write_text(json.dumps(dict(rows=fits)))
            trace = dict(distribution=dict(tags=[16]))
            result = evidence.report(folder,journal,trace,{(0,1):dict(nominal=.7,stress=None)})
            self.assertEqual(len(result["audit"]),99)
            self.assertEqual(len(result["views"][16]),6)
            self.assertEqual(result["views"][16][3],dict(size=14,phase=1,raw=0,minimized=None))
            first = result["applied"][0]["rivals"][0]
            self.assertEqual(first["before"],[.7,None])
            self.assertIsNone(first["after"])
            encoded(result)
            trace["distribution"]["tags"] = []
            self.assertRaises(AssertionError,evidence.report,folder,journal,trace,{})
