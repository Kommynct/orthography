"""Endpoint and selection regressions for a prospective displaced crossing."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from feasibility_observations import q
from hidden_batch import choose, eligible_sites
from opportunity_program import draw
from physical_cross import PITCH
from recovery_task import hidden_batch, block_plan
from response_audit import PAIRS, save
from verify_hidden_batch import selection, variants
from verify_opportunity import prescribed


class PhysicalCrossTests(unittest.TestCase):
    def test_invariant_source_and_observable_displacement(self):
        spec = dict(revision=3,operations=["open","divide"],experiment="R6")
        for seed in (bytes(range(136)),bytes(136),bytes([255])*136):
            all_plans = hidden_batch(spec,seed)
            with (TemporaryDirectory() as directory,
                  patch("verify_hidden_batch.read_block",return_value=spec),
                  patch("recovery_task.read_block",return_value=spec)):
                out = Path(directory)
                (out/"batch").mkdir()
                save(out/"batch/entropy.json",dict(bytes=seed.hex()))
                self.assertEqual(variants(out),list(all_plans.values()))
                for k,plan in all_plans.items():
                    save(out/"batch/measurement.json",dict(selected=k))
                    save(out/"draw.json",plan)
                    self.assertEqual(block_plan(out),plan)
                save(out/"batch/measurement.json",dict(selected=[0,0]))
                with self.assertRaises(ValueError):
                    block_plan(out)
            for (i,j),plan in all_plans.items():
                for site,slot in enumerate(plan["slots"][:2]):
                    before,after = [draw(q.joint_empty()[0],slot[arm]) for arm in ("before","after")]
                    prescribed(after,slot["after"],True)
                    def anchors(state):
                        g = state.graph.nodes
                        return g[[g[:,0].argmin(),g[:,0].argmax()]]
                    np.testing.assert_array_equal(anchors(before),anchors(after))
                    self.assertEqual(slot["before"],all_plans[0,0]["slots"][site]["before"])
                    if site==0:
                        self.assertEqual(len(slot["after"])==4,bool(i))
                    if site==1 and j:
                        old = all_plans[0,0]["slots"][site]["after"]
                        new = slot["after"]
                        self.assertGreater(new[4]["ends"][0][0]-old[4]["ends"][0][0],PITCH/2)
                        self.assertGreater(old[0]["ends"][1][1]-new[0]["ends"][1][1],PITCH/2)

    def test_support_and_score_are_distinct(self):
        g = dict(axes=[dict(key=[0,1],incidence=dict(cycles=1),uncertified=[]) for i in range(4)],
                 nine=dict(local=[dict(passed=True) for i in range(4)]),
                 export=[dict(fine_topology=[1,1],topology=[1,1]) for i in range(4)],
                 topology=[dict(mismatches=0) for i in range(4)],
                 kept=np.ones((4,33,3,2),bool))
        x = np.full((6,6535),.7)
        x[PAIRS.index((0,2))] = .50
        x[PAIRS.index((1,3))] = .65
        self.assertEqual(choose(x)["selected"],[0,0])
        for k,want in ((2,3),(3,0)):
            g["kept"][k,21,0,0] = False
            g["misses"] = np.argwhere(~g["kept"]).tolist()
            choice = choose(x,eligible_sites(g))
            self.assertEqual(selection(x,choice,g),want)
            choice["eligible_sites"][k] = True
            with self.assertRaises(AssertionError):
                selection(x,choice,g)
        g["axes"][1]["uncertified"].append("unknown")
        self.assertFalse(eligible_sites(g)[1])


if __name__=="__main__":
    unittest.main()
