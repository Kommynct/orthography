"""Public physical controls, plus symbolic rankings. No activation or challenge."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from collective_worker import encoded
from development_journal import Journal
from elastic_edit import a,bend,open_path,q,spread
import path_torque as proposal
from test_contact_motion import scores
from test_shared_wall import stroke
from test_turn_distribution import state
import verify_contact_motion as contact
from verify_filled_area import reconstruct
import verify_path_torque as check
from verify_terminal_reserve import partition,verify_change


BLUR = 24.*.65/14.


def packet(row):
    return json.loads(encoded(row))


def example():
    s = state(True)
    g = s.graph
    handles = np.arange(g.handles.size).reshape(g.handles.shape)*.004-.04
    return s.replace_graph(a.Graph(g.nodes,g.edges,handles))


def move(s,force):
    out,proof = proposal.rotate(s,s.graph,force,BLUR)
    edit = packet(dict(torque=proof,force=force,blur=BLUR))
    target = packet(out.graph.serial())
    before = packet(s.graph.serial())
    check.check(before,target,edit)
    return before,target,edit


class Torque(TestCase):
    def test_rigid_cubics_and_reversed_edges(self):
        s = example()
        old = q.serial(s)
        force = np.zeros_like(s.graph.nodes[:,:2])
        force[5] = [1.,.1]
        before,after,edit = move(s,force)
        self.assertEqual(old,q.serial(s))
        self.assertTrue(edit["torque"]["applied"])
        self.assertEqual(len(edit["torque"]["paths"]),3)
        self.assertEqual(sorted(len(p["edges"]) for p in edit["torque"]["paths"]),[1,1,4])
        np.testing.assert_allclose(partition(before)["lengths"],partition(after)["lengths"],
                                   rtol=0,atol=1.e-10)
        g = s.graph
        reversed_graph = a.Graph(g.nodes,tuple((b,a0) for a0,b in g.edges),g.handles[:,::-1])
        _,reverse,_ = move(s.replace_graph(reversed_graph),force)
        for name in ("nodes","handles"):
            y = np.asarray(reverse[name])
            x = np.asarray(after[name])
            if name=="handles":
                y = y[:,::-1]
            else:
                x,y = x-x[0],y-y[0]
            np.testing.assert_allclose(y,x,rtol=0,atol=1.e-10)

    def test_translation_rotation_and_reflection(self):
        s = example()
        g = s.graph
        force = np.arange(len(g.nodes)*2,dtype=float).reshape(-1,2)
        _,after,_ = move(s,force)
        for matrix in (np.eye(2),np.array([[0.,-1.],[1.,0.]]),np.diag([-1.,1.])):
            nodes = g.nodes.copy()
            nodes[:,:2] = nodes[:,:2]@matrix+[9.,-3.]
            rotated = s.replace_graph(a.Graph(nodes,g.edges,g.handles@matrix))
            _,result,_ = move(rotated,force@matrix+[.3,.6])
            def relative(z):
                xy = np.array(z["nodes"])[:,:2]
                return xy-xy[0]
            np.testing.assert_allclose(relative(after)@matrix,relative(result),rtol=0,atol=1.e-10)

    def test_zero_contact_and_no_movable_attachment(self):
        s = example()
        out,row = proposal.rotate(s,s.graph,np.zeros((len(s.graph.nodes),2)),BLUR)
        self.assertIs(out,s)
        self.assertFalse(row["applied"])
        self.assertEqual(check.leaves(packet(stroke().graph.serial())),{})
        ring = open_path(stroke(),.1,1.)
        self.assertEqual(check.leaves(packet(ring.graph.serial())),{})
        directions = {0:np.array([1.,0.]),1:np.array([2.,0.]),2:np.array([0.,1.])}
        self.assertEqual(proposal.sector(directions,0,True),0.)
        directions[1] *= 0.
        self.assertEqual(proposal.sector(directions,0,False),0.)

    def test_reject_altered_paths_pressure_or_graph(self):
        s = example()
        force = np.ones((len(s.graph.nodes),2))
        force[0] *= -1.
        before,after,edit = move(s,force)
        for key in ("angle","gap","guard","reach","drive","budget","root"):
            forged = deepcopy(edit)
            forged["torque"]["paths"][0][key] += 1
            self.assertRaises(AssertionError,check.check,before,after,forged)
        for target in (after["nodes"][0],after["handles"][0][0],edit["torque"]["pressure"][0]):
            saved = target[0]
            target[0] += .01
            self.assertRaises(AssertionError,check.check,before,after,edit)
            target[0] = saved
        edit["torque"]["paths"].pop()
        self.assertRaises(AssertionError,check.check,before,after,edit)

    def test_real_ink_both_routes_and_permutation(self):
        base = stroke()
        states = [q.center(s) for s in (bend(base,.65),spread(base,.28),
                                        open_path(base,.17,.60),open_path(base,.17,1.))]
        signal = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])
        history = []
        for order in ([0,1,2,3],[2,0,3,1]):
            log = Journal()
            pivot = log.project([states[i] for i in order],"controls")
            log.extend(pivot,1,"shift")
            sites = [log.local(k) for k in pivot]
            # Synthetic eligibility, actual masks and inverse frames.
            for site in sites:
                site["score"] = [0,0,0]
            log.local = sites.__getitem__
            log.table.records = scores(order)
            log.table.units = len(log.table.records)
            log.trace.extend([{}, {}, dict(edits=[dict(mode="control") for _ in pivot])])
            load = [dict(pressure=.25,peak=.65) for _ in pivot]
            panel = np.full((6,25),.65)
            edits = proposal.reallocate(log,pivot,panel,signal[order],load)
            self.assertEqual((log.budget,log.table.units),(8,150))
            journal = log.export()
            journal["items"].extend(dict(phases=0) for _ in range(12))
            journal["items"].extend(dict(phases=0,local=dict(axis=s.graph.serial())) for s,_ in edits)
            journal["events"].append(dict(start=pivot,edits=[e for _,e in edits]))
            journal = packet(journal)
            items = journal["items"]
            records = journal["events"][-1]["edits"]
            which = order.index(2)
            self.assertEqual([("torque" in records[order.index(k)]) for k in range(4)],
                             [False,True,True,False])
            turned = [16+i for i,e in enumerate(records) if e.get("torque",{}).get("applied")]
            trace = dict(torque=dict(tags=turned))
            check.verify(journal,trace)
            for i,e in enumerate(records):
                self.assertEqual("area_fit" in e,i+16 in turned)
                if "area_fit" in e:
                    reconstruct(e["area_fit"],items[16+i]["local"]["axis"])
            with TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root/"search").mkdir()
                np.savez_compressed(root/"search/pixels.npz",**log.pixels())
                def verify():
                    return contact.verify(root,journal,pivot,signal[order].tolist(),{16+which})
                self.assertEqual(verify(),set(range(16,20))-{16+which})
                mixed = records[which]
                src = items[which]["local"]
                verify_change(src,dict(axis=mixed["torque"]["input"]),mixed,
                              partition(src["axis"]),mixed["views"],mixed["rivals"],mixed["weights"])
                history.append([(records[order.index(k)]["torque"],
                                 items[16+order.index(k)]["local"]["axis"]) for k in (1,2)])
                mixed["contacts"][0]["away"][0][0] += .01
                self.assertRaises(AssertionError,verify)
                mixed.pop("torque")
                self.assertRaises(AssertionError,check.verify,journal,trace)
        self.assertEqual(*history)
