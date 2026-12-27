"""Exercise the full purchase and verification path without a draw or renderer."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from completion_order import purchase
from joint_routing import optimize
from live_purchases import allocate
from stability_evidence import switches
from test_path_allocation import Synthetic,fake
import verify_collective_transaction as audit
from verify_stability import edge_history


class Panel(Synthetic):
    def __init__(self,order,veto):
        super().__init__(order)
        self.veto = veto

    def extend(self,tags,phase,label):
        for k in tags:
            self.items[k]["phases"].append(None)
            self.local(k)["margins"].append(.55)
            self.budget += 1

    def compare(self,p,r):
        t = self.table
        if (p,r) not in t.forward:
            tags = [self.local(k)["key"] for k in (p[0],r[0])]
            value = .94 if self.veto and [0,4] in tags else .61
            t.forward[p,r] = t.forward[r,p] = value
            t.units += 1
            t.records.append(dict(left=p,right=r,maxima=[value,value],transforms=[3,3],
                                  ties=[[1,1],[1,1]]))
        return t.forward[p,r]


def construct(order=(0,1,2,3),veto=True,block=allocate):
    log = Panel(order,veto)
    coeff = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])[list(order)]
    start = log.project(None,"collective")
    with patch("joint_competition.displace",return_value=(None,{})), \
         patch("joint_routing.allocate",side_effect=fake):
        chosen,result = optimize(coeff,start,log,completion=purchase,block=block)
    return log.reply(coeff,chosen,result)


def verify(reply):
    journal = reply["journal"]
    guards = dict(axes=[dict(key=journal["items"][k]["local"]["key"]) for k in reply["result"]["final"]],
                  kept=np.ones((4,1,3,2),bool).tolist())
    with TemporaryDirectory() as tmp,patch.object(audit,"read",return_value=guards):
        proof = audit.inspect_competition(reply,Path(tmp),audit.table(journal),
                               reopen=True,routing=True,economic=True)[0]
    switches(proof,edge_history(journal["table"]["records"],False))
    return proof


class Live(unittest.TestCase):
    def test_two_limits_equal_actual_dense_prefix(self):
        old = construct(block=None)["journal"]["events"][-1]
        fresh = construct()
        event = fresh["journal"]["events"][-1]
        proof = verify(fresh)
        self.assertEqual(event["matched"],old["matched"])
        saved = event["certificate"]["saved"]
        self.assertEqual(saved,6*18)
        self.assertEqual(old["paid"]-event["paid"],saved)
        self.assertEqual(event["allowance"]["selected"],old["selected"])
        self.assertEqual(event["allowance"]["units"]+saved,old["units"])
        self.assertEqual(event["requests"][:event["allowance"]["count"]],old["requests"])
        self.assertEqual(proof["previous"]["stopped"]["stage"],"simultaneous")
        self.assertTrue(proof["purchases"]["extra"]>0)
        self.assertEqual(len(proof["purchases"]["matched_passes"]),8)
        self.assertTrue(all(r["uses"]==25 for r in proof["purchases"]["omissions"]))

    def test_full_demand_preserves_all_sixteen(self):
        fresh = construct(veto=False)
        proof = verify(fresh)
        control = construct(veto=False,block=None)["journal"]["events"][-1]
        event = fresh["journal"]["events"][-1]
        self.assertEqual(proof["purchases"]["extra"],0)
        self.assertEqual(proof["purchases"]["saved"],0)
        self.assertEqual(len(proof["purchases"]["matched_passes"]),16)
        for name in ("matched","paid","selected","requests","known","tested","units"):
            self.assertEqual(event[name],control[name])

    def test_permutation_and_hidden_measurements(self):
        histories = []
        for order in ([0,1,2,3],[2,0,3,1]):
            reply = construct(order)
            def tag(k):
                return order[k%4]+4*(k//4)
            def group(g):
                return tuple(tag(g[order.index(i)]) for i in range(4))
            event = reply["journal"]["events"][-1]
            histories.append(audit.purchase_history(event,tag,group))
            for edge in event["certificate"]["skipped"]:
                rows = [r for r in reply["journal"]["table"]["records"]
                        if [r["left"][0],r["right"][0]]==edge]
                self.assertEqual(len(rows),7)
                self.assertTrue(all(r["left"][2]==r["right"][2]==0 for r in rows))
        self.assertEqual(*histories)

    def test_reject_tampered_demand_and_omission(self):
        reply = construct()
        proof = reply["journal"]["events"][-1]["certificate"]
        proof["steps"][0]["reuse"] += 1
        self.assertRaises(AssertionError,verify,reply)
        proof["steps"][0]["reuse"] -= 1
        proof["skipped"].pop()
        self.assertRaises(AssertionError,verify,reply)

    def test_reject_wrong_allowance_or_receipt_order(self):
        reply = construct()
        journal = reply["journal"]
        base = journal["events"][-1]["allowance"]
        base["limit"] += 1
        self.assertRaises(AssertionError,verify,reply)
        base["limit"] -= 1
        n = journal["events"][-2]["units"]
        rows = journal["table"]["records"]
        rows[n],rows[n+1] = rows[n+1],rows[n]
        self.assertRaises(AssertionError,verify,reply)


if __name__=="__main__":
    unittest.main()
