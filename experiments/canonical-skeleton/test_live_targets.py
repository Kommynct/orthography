"""Exercise the entire downstream handoff on synthetic purchases and real files."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from live_targets import Current,digest,report
from response_audit import read,save
from test_audit_guard import guard
from test_live_purchases import construct
import verify_collective_transaction as audit


class Fresh(TestCase):
    def test_only_after_diagnostics_and_sealed_paths(self):
        self.assertEqual(guard.COLLECTIVE[-2:],("stability_evidence","live_targets"))
        self.assertTrue(all("live_targets" not in v for k,v in guard.PLANS.items()
                            if k!="collective-four"))
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root/"A/search/response.json"
            path.parent.mkdir(parents=True)
            save(path,dict(ok=True))
            save(root/"sealed.json",{"A/search/response.json":digest(path)})
            folder = Current(root)
            self.assertEqual(folder.read("A/search/response.json"),dict(ok=True))
            for bad in ("H/search/response.json","A/../sealed.json","A/stability.json"):
                self.assertRaises(AssertionError,folder.file,bad)
            save(path,dict(ok=False))
            self.assertRaises(AssertionError,folder.file,"A/search/response.json")
            save(root/"verification.json",dict(verified=False))
            self.assertRaises(AssertionError,report,root)
            self.assertFalse((root/"targets.json").exists())

    def test_verified_dense_products_and_actual_permutation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            seal,summary = {},{}
            for name in "ABCP":
                order = [2,0,3,1] if name=="P" else [0,1,2,3]
                reply = construct(order)
                reply["input"] = dict(order=order)
                journal = reply["journal"]
                guards = dict(axes=[dict(key=journal["items"][k]["local"]["key"])
                                   for k in reply["result"]["final"]],
                              kept=np.ones((4,1,3,2),bool).tolist())
                folder = root/name
                (folder/"search").mkdir(parents=True)
                with patch.object(audit,"read",return_value=guards):
                    trace = audit.inspect_competition(reply,folder,audit.table(journal),
                        reopen=True,routing=True,economic=True)[0]
                # Geometry and its verifier have their own public pixel case.
                # Mark a single late site here to isolate canonical accounting.
                i = order.index(0)
                journal["events"][-1]["edits"][i]["torque"] = dict(applied=True)
                trace["torque"] = dict(tags=[16+i])
                summary[name] = dict(search=dict(trace=trace))
                path = folder/"search/response.json"
                save(path,reply)
                seal[name+"/search/response.json"] = digest(path)
            save(root/"sealed.json",seal)
            save(root/"summary.json",summary)
            save(root/"verification.json",dict(verified=True,equivariant=True,
                search_parity=dict(steps=True),rows=392100,directional_maxima=784200,
                confirmed_winners=784200))
            report(root)
            receipt = read(root/"targets.json")
            self.assertEqual(receipt["arms"]["A"],receipt["arms"]["P"])
            self.assertEqual([receipt[k] for k in ("groups","subsets")],[3524,112768])
            for arm,row in receipt["arms"].items():
                self.assertEqual(digest(root/arm/"targets.json"),receipt["files"][arm])
                self.assertEqual([c["tag"] for c in row["changes"] if c["torque"]],[16])
                self.assertEqual(len(row["trials"]),16)
                self.assertEqual([len(c["rivals"]) for c in row["changes"]],[15]*4)
                self.assertTrue(any(r["after"][1] is None for c in row["changes"]
                                    for r in c["rivals"]))
