"""Crossed preselection and measurement reuse. No challenge draw or solver run."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from feasibility_observations import q, t
from hidden_batch import choose
from placements import Placements
from recovery_task import hidden_batch
from response_audit import PAIRS, read, save
from verify_hidden_batch import selection, variants
from verify_transform_transfer import verify


class HiddenBatchTests(unittest.TestCase):
    def test_crossed_failure_outside_seventeen(self):
        x = np.full((6,6535),.4)
        x[PAIRS.index((0,2)),1+33*25+3] = .75
        x[PAIRS.index((0,3)),0] = .74
        x[PAIRS.index((1,2)),1:] = .80
        x[PAIRS.index((1,3)),1+33*19+20] = .77
        result = choose(x)
        self.assertEqual(result["options"][0]["seventeen"],.4)
        self.assertEqual(result["options"][0]["flags"],1)
        self.assertEqual(selection(x,result),1)
        self.assertEqual(result["selected"],[0,1])
        x[PAIRS.index((0,3)),0] = np.nextafter(.74,1.)
        with self.assertRaises(AssertionError):
            selection(x,result)
        self.assertEqual(choose(x)["options"][1]["flags"],1)
        x.fill(.75)
        self.assertEqual(selection(x,choose(x)),0)
        x[-1,-1] = np.nan
        with self.assertRaises(ValueError):
            choose(x)

    def test_order_and_start_fixed(self):
        spec = dict(revision=3,operations=["open","divide"])
        seed = bytes(range(136))
        batch = hidden_batch(spec,seed)
        with TemporaryDirectory() as temp,patch("verify_hidden_batch.read_block",return_value=spec):
            out = Path(temp)
            (out/"batch").mkdir()
            save(out/"batch/entropy.json",dict(bytes=seed.hex()))
            self.assertEqual(variants(out),list(batch.values()))
        self.assertEqual(len({t.f.wire([s["before"] for s in p["slots"]])
                              for p in batch.values()}),1)
        self.assertEqual(len({t.f.wire([s["after"] for s in p["slots"]])
                              for p in batch.values()}),4)
        with self.assertRaises(ValueError):
            hidden_batch(spec,seed[:-1])

    def test_primary_cache_identity_program_path_grid_and_retirement(self):
        # Exercise actual serialization and path verification on a line, with dummy phases.
        empty = q.joint_empty()[0]
        def line(r):
            return empty.insert(q.c.line([7,12],[17,12]),[r,r])[0]
        def fake(state,i,num,name):
            record = dict(identity=i,operation=name,state=q.serial(state),
                          path=q.v.path(state.region(q.v.FINE_TOL)))
            return dict(s=state,record=record,phases=[None]*5)
        a,b = line(1.),line(1.+2.**-28)
        cache = Placements()
        with patch("placements.j.w.materialize",fake),patch("placements.extend",
                    lambda group:group[0]["phases"].extend([None]*28)):
            self.assertEqual(cache.item(0,a,0,"00")[1],0)
            copy,n = cache.item(0,t.f.restore(q.serial(a)),1,"batch")
            self.assertEqual((n,copy["record"]["identity"],copy["record"]["operation"]),(33,1,"batch"))
            self.assertEqual(cache.item(1,a,1,"00")[1],0)
            self.assertEqual(cache.item(0,b,0,"10")[1],0)
            cache.retain([a])
            self.assertEqual(len(cache.observations),1)
            self.assertEqual(cache.item(0,b,0,"11")[1],0)
            with patch.object(t,"PHASES",t.PHASES[::-1]):
                with self.assertRaisesRegex(ValueError,"observer changed"):
                    cache.item(0,a,0,"00")
            cache.observations[cache.key(0,a)]["record"]["path"] = "stale"
            with self.assertRaisesRegex(ValueError,"stale export"):
                cache.item(0,a,0,"00")

    def test_no_reference_still_measures_transfer_without_credit(self):
        from transform_transfer import grid
        with TemporaryDirectory() as tmp,patch("verify_transform_transfer.independently",
                 return_value=(1,2)) as audit,patch("transform_transfer.transact"),patch(
                 "verify_transform_transfer.decisions",return_value={"coupled":False}):
            root = Path(tmp)
            save(root/"verification.json",dict(verified=True,decision=dict(submitted=False,flat=True)))
            seed = bytes(range(96))
            save(root/"transfer.json",dict(entropy=seed.hex(),matrices=grid(seed)))
            verify(root)
            self.assertEqual(audit.call_count,1)
            result = read(root/"transfer-summary.json")
            self.assertEqual(result["rows"],156840)
            self.assertIsNone(result["trials"])
            self.assertFalse(result["flat_transfer"] or result["transfer"])


if __name__=="__main__":
    unittest.main()
