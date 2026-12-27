"""Fixed public controls. No activation or challenge draw."""
import json
from itertools import combinations,product
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from collective_starts import two_lanes,NAMES
from collective_transaction import measure_all
from collective_worker import encoded
import contact_motion as move
from development_journal import Journal
from elastic_edit import bend,open_path,q,spread
from test_shared_wall import stroke
import verify_contact_motion as check


def scores(order):
    # Distinct scores by channel, direction and shift. Include a larger
    # axis observation, which is ineligible for visible contact motion.
    rows = []
    for i,j in combinations(range(4),2):
        for c in range(7):
            for h,b in product(range(2 if c else 1),repeat=2):
                def value(x,y,u,v):
                    return .97 if not c else .6+.01*((c+2*x+y)%7)+.003*u+.002*v+.0001*x
                rows.append(dict(left=[i,c,h],right=[j,c,b],
                    maxima=[value(order[i],order[j],h,b),value(order[j],order[i],b,h)],
                    transforms=[10*c+order[i],10*c+order[j]]))
    return rows


class Contact(TestCase):
    def test_winner_reversal_and_missing_corner(self):
        rows = scores(range(4))
        for i,j in ((0,1),(1,0),(3,2)):
            solution = move.winner(rows,i,j)
            self.assertEqual(solution,check.winner(rows,i,j))
            self.assertEqual(solution[2:4],(1,1))
            self.assertNotEqual(solution[1],0)
        self.assertRaises(AssertionError,move.winner,rows[:-1],2,3)
        self.assertRaises(AssertionError,check.winner,rows[:-1],2,3)

    def test_anisotropic_pull_translation_and_reversal(self):
        g = bend(stroke(),.58).graph
        x = np.array([[1.,3.],[3.,6.],[8.,8.],[11.,7.]])
        y = np.array([[5.,3.],[7.,6.],[8.,8.],[9.,11.]])
        pitch = np.array([.37,.42])
        z = x*pitch+[8.,10.]
        for own in (True,False):
            d,p = move.response(g.nodes,x,(z,1./pitch),y,own,213)
            expected = check.contact(g.nodes,x,y,z,pitch,own,213)
            self.assertGreater(np.linalg.norm(p),1.e-8)
            shifted = move.response(g.nodes+[3.,-2.,0.],x+2.,(z+[3.,-2.],1./pitch),
                                    y-7.,own,213)
            for u,v,w in zip((d,p),expected,shifted,strict=True):
                np.testing.assert_allclose(u,v,rtol=0,atol=1.e-12)
                np.testing.assert_allclose(u,w,rtol=0,atol=1.e-12)
        xy = g.nodes[:,:2]
        null = 2*xy-3*xy[:,::-1]*[1.,-1.]+[9.,-5.]
        np.testing.assert_allclose(move.residual(xy,null),0.,rtol=0,atol=1.e-12)

    def test_pixels_joint_edit_serialization_reconstruction_and_permutation(self):
        # Real public ink. Symbolic eligibility and edge scores deliberately
        # exercise all sites regardless of these fixtures' physical verdicts.
        base = stroke()
        states = [q.center(s) for s in (bend(base,.65),spread(base,.28),
                                        open_path(base,.17,1.),bend(base,-.72))]
        signal = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])
        histories = []
        for order in ([0,1,2,3],[2,0,3,1]):
            log = Journal()
            pivot = log.project([states[i] for i in order],"public controls")
            log.extend(pivot,1,"shift")
            # Journal.local refreshes its score on every access. Freeze this
            # synthetic treatment assignment only inside this public fixture.
            sites = [log.local(k) for k in pivot]
            for site in sites:
                site["score"] = [0,0,0]
            log.local = sites.__getitem__
            log.table.records = scores(order)
            log.table.units = len(log.table.records)
            panel = np.full((6,25),.65)
            load = [dict(pressure=.25,peak=.65) for _ in pivot]
            edits = move.reallocate(log,pivot,panel,signal[order],load)
            self.assertEqual((log.budget,log.table.units),(8,150))
            self.assertTrue(all(v["action"]=="contact motion" for _,v in edits))
            # Embed the four real pixel pairs at the verifier's expected tags.
            journal = log.export()
            journal["items"].extend(dict(phases=0) for _ in range(12))
            journal["items"].extend(dict(phases=0,local=dict(axis=s.graph.serial())) for s,_ in edits)
            journal["events"].append(dict(edits=[v for _,v in edits]))
            journal = json.loads(encoded(journal))
            with TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root/"search").mkdir()
                np.savez_compressed(root/"search/pixels.npz",**log.pixels())
                def verify():
                    return check.verify(root,journal,pivot,signal[order].tolist(),set())
                self.assertEqual(verify(),{16,17,18,19})
                records = journal["events"][0]["edits"]
                histories.append([(records[order.index(i)],
                                   journal["items"][16+order.index(i)]["local"]["axis"])
                                  for i in range(4)])
                first = records[0]
                for row in (first["contacts"][0]["density"],first["contacts"][0]["witness"],
                            first["force"][0],first["shift"][0],
                            journal["items"][16]["local"]["axis"]["nodes"][0]):
                    original = row[0]
                    row[0] += .05
                    self.assertRaises(AssertionError,verify)
                    row[0] = original
        self.assertEqual(*histories)

    def test_complete_ledger_access_and_order(self):
        from joint_routing import optimize
        from test_path_allocation import Synthetic,fake
        from test_development_stability import observations
        import verify_collective_transaction as audit
        import verify_stability as independent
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

        # Use symbolic states and a declared treatment set to isolate the
        # accounting assertions from the real geometry test above.
        log = Trial([0,1,2,3])
        coeff = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])
        start = log.project(None,"collective")
        with patch("joint_competition.displace",return_value=(None,{})), \
             patch("joint_routing.allocate",side_effect=fake):
            chosen,result = optimize(coeff,start,log,completion=move.decide)
        reply = log.reply(coeff,chosen,result)
        journal = reply["journal"]
        guards = dict(axes=[dict(key=log.local(k)["key"]) for k in result["final"]],
                      kept=np.ones((4,1,3,2),bool).tolist())
        views = {i:item["local"]["stability"] for i,item in enumerate(journal["items"])}
        with TemporaryDirectory() as tmp,patch.object(audit,"read",return_value=guards), \
             patch.object(independent,"read_views",return_value=views), \
             patch.object(check,"verify",return_value={16,17}):
            def verify():
                return audit.inspect_competition(reply,Path(tmp),audit.table(journal),
                            reopen=True,routing=True,economic=True)[0]
            proof = verify()
            self.assertEqual(proof["motion"]["without"]["size"],400)
            self.assertEqual(proof["motion"]["withheld"]["size"],4)
            event = journal["events"][-1]
            self.assertEqual(event["selected"],event["tested"][0])
            event["policy"] = "unknown"
            self.assertRaises(AssertionError,verify)

    def test_matched_corner_reversal_and_collateral_damage(self):
        from stability_evidence import switches
        pairs = {}
        pivot = [0,1,2,3]
        for i,j in combinations([0,1,2,3,16],2):
            values = [.6,.6,.6,.6]
            if (i,j)==(0,1):
                values[1] = .79
            if (i,j)==(1,16):
                values[2] = .76  # same displaced slot despite opposite tag order
            pairs[i,j] = dict(axis=.5,channels=[dict(scores=values)]*6,stress=.8)
        def row(tags,peak):
            return dict(complete=True,tags=tags,observation=dict(peak=peak,flags=6,local=[0]))
        trace = dict(pivot=dict(tags=pivot),matched_rows=[row(pivot,.79),row([16,1,2,3],.76),
                     dict(complete=False,blocked=[17],observation=None)])
        result, = switches(trace,pairs)
        self.assertTrue(result["improves"])
        self.assertEqual(result["new"],[])
        pairs[1,16]["channels"][0]["scores"][1:3] = [.76,.6]
        result, = switches(trace,pairs)
        self.assertFalse(result["improves"])
        self.assertEqual(result["new"],[3,7,11,15,19,23])

    def test_restore_selection(self):
        old,new = (0,1,2,3),(4,1,2,3)
        final = dict(tested=[old,new],stability=dict(original=old,passes=[]))
        book = SimpleNamespace(lower=lambda k:([k[0]],0))
        with patch.object(move,"select",return_value=(new,final)):
            chosen,record = move.decide(book,[],1295)
        self.assertEqual(chosen,old)
        self.assertEqual(record["key"],[0])
        self.assertEqual(record["policy"],"contact motion")

    def test_queue_dependency_and_failure(self):
        self.assertEqual(two_lanes(NAMES,lambda k:k+"1",lambda k,v:k+v),
                         [k+k+"1" for k in NAMES])
        visits = []
        def run(folder,module):
            k = folder.name
            visits.append((k,module))
            if k=="A" or (k=="C" and module.startswith("verify")):
                return k
        with patch("collective_transaction.evaluate",side_effect=run):
            self.assertEqual(measure_all(Path(".")),["A","C"])
        for k in NAMES:
            calls = [m for name,m in visits if name==k]
            self.assertEqual(calls,["collective_audit.py"]+
                             ([] if k=="A" else ["verify_collective_audit.py"]))
