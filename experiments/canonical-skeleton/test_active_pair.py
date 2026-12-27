"""Geometric identities and a symbolic end-to-end budget and decision test."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import active_pair as search
from collective_worker import encoded
from development_journal import Journal
from development_table import Table
from elastic_edit import a,open_path,q,spread
from terminal_reach import aperture,integrate,restore
import verify_collective_transaction as verify


class Reach(unittest.TestCase):
    def test_straight_limit_and_chord(self):
        d = np.array([.6,.8])
        chords,v = integrate(4,d,16.,0.,1.)
        np.testing.assert_allclose(chords,4*np.tile(d,(4,1)),atol=1e-14,rtol=0.)
        np.testing.assert_allclose(v[:-1],chords,atol=1e-14,rtol=0.)
        for ratio,taper in ((.24,.25),(.38,1.),(.61,0.)):
            turn = aperture(4,d,ratio,taper,.04)
            p,_ = integrate(4,d,1.,turn,taper,skew=.04)
            self.assertAlmostEqual(float(p.sum(0)@d),ratio,delta=1e-8)
        self.assertRaises(ValueError,integrate,0,d,1.,3.)
        self.assertRaises(ValueError,aperture,4,d,1.,0.,.03)

    def test_boundaries_and_incidence(self):
        from shapely.geometry import box
        from support_kernel import incidence
        s = q.joint_empty()[0]
        for k in range(4):
            s,_ = s.insert(q.c.line([6.+3*k,12.],[9.+3*k,12.]),[1.,1.],(k if k else None,None))
        phase = np.array([.8,-.6,.2])
        curved,detail = restore(s,0.,phase,1.,.4)
        self.assertEqual(s.graph.edges,curved.graph.edges)
        self.assertTrue(detail["paths"][0]["ratio"]>0)
        segments = list(a.curves(curved.graph))
        for (p,_),(v,_) in zip(segments,segments[1:]):
            np.testing.assert_allclose(p[-1]-p[-2],v[1]-v[0],rtol=0.,atol=1e-12)
        for shape,created in ((spread(s,.2),False),(open_path(s,.1,.65),False),
                              (open_path(s,.1,1.),True)):
            w = shape.surgery(add=box(10.,10.,11.,11.),cut=box(10.1,10.1,10.2,10.2))
            z,d = restore(w,-.5,phase,0.,.1)
            self.assertEqual(d["inserted"],created)
            before,after = map(incidence,(w.graph,z.graph))
            self.assertEqual(before["cycles"],after["cycles"])
            self.assertEqual(before["terminals"]+int(created),after["terminals"])
            self.assertAlmostEqual(w.cut.area,z.cut.area)
            self.assertAlmostEqual(w.added.area,z.added.area)
            self.assertEqual(w.precision,z.precision)

    def test_bisect_conditional_profiles(self):
        profiles = [(20,19),(18,21),(16,17)]
        self.assertEqual(search.refine(profiles,0),.5)
        self.assertEqual(search.refine(profiles[::-1],1),-.5)


class Symbolic(Journal):
    """Only numbered records and synthetic scalar values. No renderer or random draw."""
    def __init__(self,order):
        super().__init__()
        self.order = order
        self.table = Table()
        self.table.compare = self.compare

    def project(self,states,label,indices=None):
        tags = []
        for i in (range(4) if indices is None else indices):
            k = len(self.items)
            abstract = [self.order[i],k//4 if k<16 else k//2-4]
            physical = dict(radial=.1,bad=[],legacy=[])
            r = dict(number=k,identity=i,state=dict(graph=abstract),physical=physical)
            info = dict(key=abstract,axis=abstract,bad=[],unresolved=[],missing=[],losses=[],
                        margins=[.7],score=[0,0,0])
            self.items.append(dict(s=r["state"],record=r,physical=physical,local=info,phases=[None]))
            tags.append(k)
            self.budget += 1
        return tuple(tags)

    def local(self,k):
        return self.items[k]["local"]

    def extend(self,tags,phase,label):
        for k in tags:
            data = self.local(k)
            self.items[k]["phases"].append(None)
            data["margins"].append(.55)
            if data["key"]==[2,0]:
                data["losses"].append([1,0,[["minimized","link0.0"]]])
                data["missing"].append([1,0,1])
                data["score"][2] += 1
            self.budget += 1

    def compare(self,p,r):
        t = self.table
        if (p,r) not in t.forward:
            roles = dict(self.local(k)["key"] for k in (p[0],r[0]))
            value = .6
            if set(roles)=={1,2}:
                value = .66 if min(roles.values())>=4 else .81
                if max(p[2],r[2]) and 4 in roles.values():
                    value = .92
            t.forward[p,r] = t.forward[r,p] = value
            t.units += 1
            t.records.append(dict(left=p,right=r,maxima=[value,value],transforms=[2,2],
                                  ties=[[1,1],[1,1]]))
        return t.forward[p,r]

    def reply(self,coeff,final,result):
        t = self.table
        t.transforms = 1200*len({k for p in t.forward for k in p})
        journal = dict(items=[dict(export=z["record"],local=z["local"],phases=len(z["phases"]))
                              for z in self.items],table=t.serialize(),events=self.trace,cost=self.budget)
        return json.loads(encoded(dict(journal=journal,activation=dict(coefficients=coeff),
                            imports=[],final=final,result=result)))


class Decisions(unittest.TestCase):
    def test_full_schedule_and_independent_reconstruction(self):
        def mock_edit(s,x,c,loss,pressure):
            return s,dict(step=x,paths=[1],observed_loss=loss,pressure=pressure)
        histories = []
        for order in ([0,1,2,3],[2,0,3,1]):
            log = Symbolic(order)
            start = log.project(None,"activation")
            coeff = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])[order]
            with patch("joint_competition.displace",return_value=(None,{})), \
                 patch.object(search,"restore",side_effect=mock_edit):
                outcome,record = search.optimize(coeff,start,log)
            self.assertEqual(log.budget,35)
            self.assertEqual(log.table.units,1294)
            reply = log.reply(coeff,outcome,record)
            guards = dict(axes=[dict(key=z["graph"]) for z in outcome],
                          kept=np.ones((4,1,3,2),bool).tolist())
            with TemporaryDirectory() as tmp,patch.object(verify,"read",return_value=guards):
                proof,_ = verify.inspect_competition(reply,Path(tmp),verify.table(reply["journal"]))
                self.assertEqual(set(order[i] for i in proof["sites"]),{1,2})
                self.assertTrue(proof["block"]["incomplete"])
                self.assertEqual(proof["nominal"][0]["supported"],0)
                self.assertEqual(proof["nominal"][3]["supported"],16)
                early = reply["journal"]["events"][-1]["requests"][0]["target"]
                data = verify.table(reply["journal"])
                self.assertLess(data(early).max(),.74)
                self.assertGreater(data(early,True).max(),.74)
                reply["journal"]["events"][-1]["requests"][0]["lower"][0] += 1
                self.assertRaises(AssertionError,verify.inspect_competition,reply,Path(tmp),
                                  verify.table(reply["journal"]))
            histories.append([sorted(log.local(k)["key"] for k in row["selected"]) for row in log.trace])
        self.assertEqual(*histories)


if __name__=="__main__":
    unittest.main()
