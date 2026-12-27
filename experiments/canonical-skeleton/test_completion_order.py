"""Fixed symbolic ledgers. No constructor draw or audit challenge."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from completion_order import purchase
from joint_routing import Ledger,links,optimize
from test_path_allocation import Synthetic,fake
import verify_collective_transaction as audit


class Completion(unittest.TestCase):
    def example(self,limit,unknown=.63,defect=False):
        incumbent = (0,1,2,3)
        pending = (4,1,2,3)
        missing = (8,1,2,3)
        class Fixture:
            items = [dict(physical=dict(radial=.2)) for _ in range(9)]
            units = 0
            forward = {}
            def local(self,k):
                return dict(score=[int(k==8 and defect),0,0],key=k,margins=[.5])
            def rows(self,i,j,width=1):
                assert (i,j) in ((1,4),(1,8))
                self.units += (7 if width==1 else 18)
                return np.full(7 if width==1 else 25,unknown if j==8 else .73)
        log = Fixture()
        log.table = log
        book = Ledger(log,[(i,) for i in range(4)])
        book.shifted = set(incumbent)|set(pending)|set(missing)
        book.full = links(incumbent)|(links(pending)-{(1,4)})|(links(missing)-{(1,8)})
        book.known = {p:np.full(25,.70 if p==(0,1) else .52) for p in book.full}
        book.known[1,4] = np.full(7,.73)
        return purchase(book,[incumbent,pending,missing],limit)

    def test_better_before_behind_and_exact_bill(self):
        chosen,r = self.example(25)
        self.assertEqual(chosen,(8,1,2,3))
        self.assertEqual([z["edge"] for z in r["requests"]],[(1,8),(1,8)])
        self.assertEqual([z["cost"] for z in r["requests"]],[7,18])
        self.assertEqual([z["bill"] for z in r["requests"]],[25,18])
        self.assertEqual(r["units"],25)
        self.assertTrue(all(z["improve"] and z["affordable"] for z in r["requests"]))

    def test_refuse_optimism_and_do_not_pay_after_veto(self):
        self.assertEqual(self.example(6)[1]["requests"],[])
        choice,r = self.example(7)
        self.assertEqual(choice,(0,1,2,3))
        self.assertEqual(r["units"],7)
        self.assertFalse(r["requests"][0]["affordable"])
        choice,r = self.example(43,unknown=.81)
        self.assertEqual(choice,(0,1,2,3))
        self.assertEqual([z["edge"] for z in r["requests"]],[(1,8),(1,4)])
        self.assertEqual(r["units"],25)
        self.assertNotIn((1,8),r["known"])
        self.assertEqual(self.example(100,defect=True)[1]["units"],18)

    def test_prefer_affordable_pass_to_unfinishable_better_bound(self):
        choice,r = self.example(24)
        self.assertEqual(choice,(0,1,2,3))
        self.assertEqual(r["units"],18)
        step, = r["requests"]
        self.assertFalse(step["improve"])
        self.assertEqual(step["edge"],(1,4))

    def test_reconstruct_from_purchase_order_and_reject_tampering(self):
        histories = []
        for order in ([0,1,2,3],[2,0,3,1]):
            log = Synthetic(order)
            log.sparse = True
            coeff = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])[order]
            start = log.project(None,"collective")
            with patch("joint_competition.displace",return_value=(None,{})), \
                 patch("joint_routing.allocate",side_effect=fake):
                chosen,result = optimize(coeff,start,log,completion=purchase)
            guards = dict(axes=[dict(key=log.local(k)["key"]) for k in result["final"]],
                          kept=np.ones((4,1,3,2),bool).tolist())
            reply = log.reply(coeff,chosen,result)
            journal = reply["journal"]
            with TemporaryDirectory() as tmp,patch.object(audit,"read",return_value=guards):
                def verify():
                    return audit.inspect_competition(reply,Path(tmp),audit.table(journal),
                               reopen=True,routing=True,economic=True)[0]
                proof = verify()
                self.assertLessEqual(proof["earlier_order"]["units"],1295)
                self.assertLessEqual(proof["previous"]["units"],1295)
                moves = journal["events"][-1]["requests"]
                self.assertTrue(moves)
                self.assertEqual(len(moves)+1,len(proof["progress"]))
                self.assertEqual(proof["progress"][-1]["units"],journal["table"]["units"])
                def undo(k):
                    return order[k%4]+4*(k//4)
                histories.append([(sorted(map(undo,e["edge"])),e["cost"],e["bill"],e["reuse"],
                                  sorted(map(undo,e["leader"]))) for e in moves])
                moves[0]["reuse"] += 1
                self.assertRaises(AssertionError,verify)
                moves[0]["reuse"] -= 1
                rows = journal["table"]["records"]
                rows[-2],rows[-1] = rows[-1],rows[-2]
                self.assertRaises(AssertionError,verify)
        self.assertEqual(*histories)

    def test_distinguish_shared_path_from_connector(self):
        from verify_bridges import classify
        def loop(im,left,right):
            im[1:8,left] = im[1:8,right] = True
            im[1,left:right+1] = im[7,left:right+1] = True
        shared = np.zeros((9,14),bool)
        loop(shared,1,12)
        shared[4,1:13] = True
        separate = np.zeros_like(shared)
        loop(separate,1,5)
        loop(separate,8,12)
        separate[4,5:9] = True
        for mask,kind,count in ((shared,"shared",0),(separate,"connector",3)):
            for view in (mask,mask[:,::-1],mask.T):
                record = classify(view)
                self.assertEqual(record["kind"],kind)
                self.assertEqual((len(record["hubs"]),len(record["bridges"])),(2,count))
                self.assertEqual(record["rank"],2)
        separate[4,6] = False
        self.assertEqual(classify(separate)["kind"],"other")
        self.assertEqual(classify(separate)["components"],2)
        block = shared.copy()
        block[3,7] = True
        self.assertEqual(classify(block)["kind"],"other")



if __name__=="__main__":
    unittest.main()
