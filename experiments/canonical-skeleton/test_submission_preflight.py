"""Use fabricated records to check the boundary before independent evaluation."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np

import collective_transaction as transaction
import verify_collective_transaction as verify


def reply():
    selected = list(range(16,20))
    items = [dict(phases=1 if 11<=k<16 else 2,export=dict(state=[k])) for k in range(20)]
    log = dict(cost=35,items=items,table=dict(units=1295),events=[dict(selected=selected.copy())])
    return dict(journal=log,result=dict(final=selected,measured=[.99]*150),final=[[i] for i in selected])


def scores(tags,full):
    assert tags==list(range(16,20)) and full
    return np.full(150,.99)


class Preflight(TestCase):
    def test_high_scores_continue_but_incomplete_selection_fails(self):
        data = reply()
        self.assertEqual(verify.check_submission("B",data,scores),[16,17,18,19])
        for k in range(5):
            changed = deepcopy(data)
            if k==0:
                changed["journal"]["items"][17]["phases"] = 1
            if k==1:
                changed["result"]["measured"].pop()
            if k==2:
                changed["final"][1][0] = 7
            if k==3:
                changed["result"]["final"].reverse()
            if k==4:
                changed["journal"]["cost"] = 36
            self.assertRaises(AssertionError,verify.check_submission,"C",changed,scores)
        self.assertRaises(AssertionError,verify.check_submission,"H",data,scores)

    def test_wire_array_and_reconstructed_product_tuple(self):
        from itertools import product
        import json
        choices = [range(i,20,4) for i in range(4)]
        for tags in product(*choices):
            stored = json.loads(verify.encode(tags))
            self.assertNotEqual(stored,tags)  # Reproduce the old defect.
            verify.check_tags("A",stored,tags)
            verify.check_tags("P",stored,stored)
            other = ((tags[0]+4)%20,*tags[1:])
            self.assertRaises(AssertionError,verify.check_tags,"C",stored,other)
        verify.check_tags("H",None,None)

    def test_tag_comparison_rejects_type_confusion_and_permutations(self):
        tags = [0,1,2,3]
        for bad in ([1,0,2,3],[0,True,2,3],[0.,1,2,3],[0,1,2,3,4],[0,1,2],
                    [0,1,-2,3],[20,1,2,3],"0123",None):
            self.assertRaises(AssertionError,verify.check_tags,"B",tags,bad)
            self.assertRaises(AssertionError,verify.check_tags,"A",bad,bad)
        self.assertRaises(AssertionError,verify.check_tags,"H",tags,tags)
        self.assertRaises(AssertionError,verify.check_tags,"B",tuple(tags),tags)

    def test_drift_stops_before_transfer(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            request = dict(mode="collective-four",protected="never_read",id=root.name)
            with patch.object(transaction,"seal"),patch.object(transaction,"read",return_value=request), \
                 patch.dict(transaction.os.environ,GITHUB_RUN_ATTEMPT="1"), \
                 patch.object(verify,"preflight",side_effect=AssertionError("drift")) as stop, \
                 patch.object(transaction.os,"urandom") as draw,patch.object(transaction,"measure_all") as audit:
                self.assertRaises(AssertionError,transaction.audit,root)
                stop.assert_called_once_with(root)
                draw.assert_not_called()
                audit.assert_not_called()

    def test_commitments_and_permutation_proof(self):
        def sealed(folder,request):
            data = reply()
            if folder.name=="H":
                data["journal"].update(events=[],cost=36,table=dict(units=1050))
            return data,dict(first=dict(response_sha256="b"*64)),{},scores
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"starts.json").write_bytes(b"plan")
            (root/"sealed.json").write_bytes(b"seal")
            plan = dict.fromkeys(verify.ARMS)
            checks = dict(steps=True,pixels=True,programs=True,directions=True)
            with patch.object(verify,"sealed_requests",return_value=plan), \
                 patch.object(verify,"sealed_reply",side_effect=sealed), \
                 patch.object(verify,"search_parity",return_value=checks),patch("builtins.print"):
                verify.preflight(root)
                record = verify.read(root/"preflight.json")
                self.assertEqual(record["parity"],checks)
                self.assertEqual(record["arms"]["P"]["units"],1295)
                self.assertIsNone(record["arms"]["H"]["tags"])
                self.assertEqual(record["starts"],verify.sha256(b"plan").hexdigest())
                checks["directions"] = False
                self.assertRaises(AssertionError,verify.preflight,root)
