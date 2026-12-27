"""Pure geometry and artificial ledgers. No search stream, target or held entry."""
from copy import deepcopy
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from shapely.geometry import box

from collective_worker import encoded
from elastic_edit import a,open_path,q
from feasibility_observations import t
from joint_routing import optimize
from open_sweep import redistribute
from shoulder_relaxation import plan,relax
from test_path_allocation import Synthetic,fake
from test_shared_wall import stroke
import verify_collective_transaction as audit
from verify_open_sweep import check_change
from verify_shoulder_relaxation import adjustment,reliance


class Shoulders(unittest.TestCase):
    def test_irregular_spacing_clipping_and_reverse(self):
        x = np.array([[0.,0.],[.03,3.],[.15,7.],[.22,9.],[2.,4.],[11.,0.]])
        for amount in (0.,.33,1.):
            y,r = relax(x,amount)
            np.testing.assert_allclose(y,adjustment(x,r,amount),atol=1.e-10,rtol=0.)
            self.assertTrue((np.diff(y[:,0])>0).all())
            mirrored = x[::-1]*[-1.,1.]
            z,_ = relax(mirrored,amount)
            np.testing.assert_allclose(z,y[::-1]*[-1.,1.],atol=1.e-10,rtol=0.)
            self.assertGreater(r["rate"],0.)
            self.assertLess(r["rate"],1.)
            r["final"]["peak"] += 1.e-5
            self.assertRaises(AssertionError,adjustment,x,r,amount)

    def test_projection_never_replaces_geometry_or_signed_layers(self):
        signal = np.array([.26,-.48,.13])
        load = dict(pressure=.27,peak=.8)
        for size in (1.,.58):
            parent = open_path(stroke(),.19,size)
            s = parent.surgery(add=box(10.,10.,11.,11.),cut=box(10.2,10.2,10.4,10.4))
            original = q.serial(s)
            for level in (.06,.87):
                altered,r = redistribute(s,signal,load,0,adjust=lambda xy:relax(xy,level))
                self.assertEqual(q.serial(s),original)
                self.assertEqual(altered.precision,s.precision)
                self.assertAlmostEqual(altered.added.area,s.added.area)
                self.assertAlmostEqual(altered.cut.area,s.cut.area)
                self.assertTrue(a.connected(altered.graph))
                actual = q.serial(altered)
                restored = t.f.restore(actual)
                self.assertEqual(q.serial(restored),actual)
                self.assertTrue(altered.region(q.v.FINE_TOL).equals(restored.region(q.v.FINE_TOL)))
                saved = json.loads(encoded(r))
                def review(data):
                    check_change(original["graph"],actual["graph"],data,signal,
                                 adjust=lambda points,proof:adjustment(points,proof,level))
                review(saved)
                self.assertRaises(AssertionError,check_change,original["graph"],actual["graph"],saved,signal)
                for field in ("scale","source"):
                    wrong = deepcopy(saved)
                    if field=="scale":
                        wrong["relaxation"][field][0] *= .97
                    else:
                        wrong["relaxation"][field][1][0] += .1
                    self.assertRaises(AssertionError,review,wrong)

    def test_ancestor_preserved_even_if_excluded_and_full_policy_verified(self):
        coeff = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])
        parents = [open_path(stroke(),value,share) for value,share in
                   ((.22,1.),(.11,.59),(-.13,.63),(-.16,1.))]
        class Trial(Synthetic):
            sparse = True
            def project(self,states,label,indices=None):
                tags = super().project(states,label,indices)
                if tags[0] in (4,12):
                    for k,s in zip(tags,parents if tags[0]==4 else states,strict=True):
                        graph = s.graph.serial()
                        self.items[k]["record"]["state"]["graph"] = self.local(k)["axis"] = graph
                return tags
        def proposal(signal,start,current,ledger):
            self.assertFalse(set(current).intersection(range(4,8)))
            view = SimpleNamespace(items=[None]*4+[dict(s=s) for s in parents],
                                   local=ledger.local,table=ledger.table)
            return plan(signal,start,current,view)
        log = Trial([0,1,2,3])
        start = log.project(None,"collective")
        with patch("joint_competition.displace",return_value=(None,{})), \
             patch("joint_routing.allocate",side_effect=fake):
            selected,result = optimize(coeff,start,log,planner=proposal)
        response = log.reply(coeff,selected,result)
        guards = dict(axes=[dict(key=log.local(k)["key"]) for k in result["final"]],
                      kept=np.ones((4,1,3,2),bool).tolist())
        with TemporaryDirectory() as tmp,patch.object(audit,"read",return_value=guards):
            def verify():
                return audit.inspect_competition(response,Path(tmp),audit.table(response["journal"]),
                          reopen=True,routing=True,bending=True,relaxing=True)[0]
            trace = verify()
            self.assertLessEqual(trace["work"]["units"],1295)
            self.assertEqual(trace["bend"]["earlier"]["size"],81)
            self.assertEqual(trace["bend"]["without"]["size"],256)
            edit = response["journal"]["events"][2]["edits"][0]
            edit["change"]["missing"] += 1
            self.assertRaises(AssertionError,verify)
            edit["change"]["missing"] -= 1
            edit["history"][-1] -= .1
            self.assertRaises(AssertionError,verify)

    def test_shared_failure_requires_identical_tag_or_both_ends(self):
        groups = [(0,1,2,3),(4,1,2,3),(4,5,2,3),(4,5,6,3)]
        info = dict(all=dict(complete=dict(supported=4)),choice=dict(tags=groups[0]),
                    survival=[dict(tags=g,status="passed") for g in groups])
        items = [dict(export=dict(state={"test":i}),local=dict(key=i%4)) for i in range(7)]
        def panel(k):
            return dict(pairs=[dict(pair=p,flags=int(j==k)) for j,p in enumerate(combinations(range(4),2))])
        panels = dict(full=panel(3),supplement=panel(-1))
        density = np.full((2,6,2),.74)
        r = reliance(info,items,[[0,0,0,0]],panels,density)
        self.assertEqual(r["unresolved"],2)
        self.assertEqual(r["slots"][0],dict(tags=[0,4],states=2,keys=1))
        density[1,5,0] = .741
        r = reliance(info,items,[[0,0,0,0]],panels,density)
        self.assertEqual(r["unresolved"],1)
        self.assertEqual(r["groups"][2]["collisions"],[dict(pair=(2,3),panels=["axis-1"])])
        self.assertFalse(r["groups"][3]["excluded"])


if __name__=="__main__":
    unittest.main()
