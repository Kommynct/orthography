"""Synthetic polygons and strokes only. No archived programs or fresh starts."""
from copy import deepcopy
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from shapely import affinity
from shapely.geometry import MultiPolygon,Polygon,box

import filled_area as area
import verify_filled_area as audit
from accessible_branches import extend
from development_journal import Journal
from elastic_edit import q,spread
from test_accessible_branches import packet
from test_shared_wall import stroke
from verify_accessible_branches import check


def segment(width,half=7.):
    path = q.c.line([12.-half,12.],[12.+half,12.])
    state,_ = q.joint_empty()[0].insert(path,[width,width])
    return q.center(state)


def raster(state):
    z = state.region(q.v.FINE_TOL)
    ink = q.v.raster(q.v.path(z),112)
    return q.sr.body_rows(ink,22.)["ink_center"]["peripheral_excess"]


class Area(TestCase):
    def test_signed_region_rotation_of_start_and_winding(self):
        body = box(2.,6.,21.,17.)
        hole = box(6.,7.,15.,11.)
        first = body.difference(hole)
        tail = box(21.5,6.,22.,9.)
        a = MultiPolygon([first,tail])
        coords = list(body.exterior.coords)[:-1]
        loop = list(reversed(coords[1:]+coords[:1]))
        b = MultiPolygon([tail,Polygon(loop,[list(hole.exterior.coords)])])
        target = audit.fan(a)
        self.assertGreater(target,0.)
        for z in (a,b,affinity.translate(b,-2.5,1.25)):
            self.assertAlmostEqual(area.excess(z),target,delta=1.e-12)
        self.assertEqual(area.excess(box(11.,11.,13.,13.)),0.)
        self.assertRaises(ValueError,area.excess,Polygon())

    def test_axis_alone_misses_ink_and_fixed_radii_survive(self):
        narrow = segment(.9)
        wide = segment(1.48)
        result,proof = area.fit(wide)
        row = audit.reconstruct(packet(proof),packet(result.graph.serial()))
        first = proof["trials"][0]
        self.assertLess(first["axis"],q.LIMITS["generated_peripheral"][0])
        self.assertGreater(first["ink"],q.LIMITS["peripheral"])
        self.assertGreater(raster(wide),q.LIMITS["peripheral"])
        self.assertLess(raster(result),q.LIMITS["peripheral"])
        self.assertLess(area.excess(narrow.region()),first["ink"])
        self.assertTrue(row["fits"])
        self.assertLess(row["tick"],256)
        self.assertEqual(len(proof["trials"]),8)
        np.testing.assert_array_equal(wide.graph.nodes[:,2],result.graph.nodes[:,2])

    def test_identity_and_unavailable_stay_exact(self):
        for half,n in ((3.,1),(12.,2)):
            state = segment(1.,half)
            result,proof = area.fit(state)
            self.assertIs(result,state)
            self.assertEqual(len(proof["trials"]),n)
            row = audit.reconstruct(packet(proof),packet(result.graph.serial()))
            self.assertEqual(row["fits"],n==1)

    def test_tamper_and_omission(self):
        state,proof = area.fit(segment(1.48))
        for action in ("radius","handle","shift","ink","tick","missing","extra"):
            g,r = packet(state.graph.serial()),packet(proof)
            if action=="radius":
                g["nodes"][0][2] += .001
            elif action=="handle":
                g["handles"][0][0][0] += .001
            elif action=="shift":
                g["nodes"][0][1] += .001
            elif action=="ink":
                r["trials"][0]["ink"] += 2.e-9
            elif action=="tick":
                r["chosen"] -= 1
            elif action=="missing":
                r["trials"].pop()
            else:
                r["trials"].append(deepcopy(r["trials"][0]))
            self.assertRaises(AssertionError,audit.reconstruct,r,g)

    def test_expansion_export_and_history(self):
        base = spread(stroke(),.28)
        candidate,change = extend(base,.31)
        row = candidate,dict(mode="terminal expansion",change=change)
        plain = base,dict(mode="relaxed arc")
        with patch.object(area,"allocate",return_value=[plain,row,plain,plain]):
            planned = area.plan(None,None,None,None)
        self.assertIs(planned[0],plain)
        result,edit = planned[1]
        proof = packet(edit["area_fit"])
        check(packet(base.graph.serial()),proof["before"],packet(change),.31)
        log = Journal(stability=True)
        k, = log.project([result],"public contraction")
        log.local(k)
        item = log.export()["items"][k]
        # Exercise the same coverage and serialization checks used after a draw.
        reserve = candidate,dict(action="terminal reserve",source=13)
        other = base,dict(action="terminal reserve",source=5)
        previous = [{},{},dict(edits=[r for _,r in planned])]
        with patch.object(area,"redistribute",return_value=[other,reserve,other,other]):
            tail = area.reallocate(SimpleNamespace(trace=previous),None,None,None,None)
        self.assertIs(tail[0],other)
        self.assertEqual(q.serial(tail[1][0]),q.serial(result))
        events = previous+[{},dict(edits=[r for _,r in tail])]
        items = [None]*20
        items[13] = items[17] = item
        journal = packet(dict(events=events,items=items))
        trace = dict(expansion=dict(direct=dict(tags=[13]),family=dict(tags=[13,17])))
        rows = audit.verify(journal,trace)
        self.assertEqual([r["tag"] for r in rows],[13,17])
        del journal["events"][-1]["edits"][1]["area_fit"]
        self.assertRaises(AssertionError,audit.verify,journal,trace)
