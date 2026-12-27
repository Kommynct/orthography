"""Artificial cloud parity on a small panel. No physical designs or selection."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from feasibility_observations import a, d, j
from response_audit import VIEWS
from transform_transfer import grid
from verify_transform_transfer import panel


class TransferTests(unittest.TestCase):
    def test_response_and_inverse_do_not_change_plain_rivals(self):
        # Reuse the existing anonymous physical fixture, without scoring or a new draw.
        from test_blind_recovery import fixture
        from feasibility_observations import t
        import opportunity_program as p
        import signed_block as support
        from mixed_access import clear, radius
        from verify_signed_block import original
        from verify_mixed_access import prescribed
        plan = fixture(0)
        end = p.endpoint(plan)
        source = support.change(plan,end,0,reverse=True)
        def record(state):
            return dict(s=state,d=dict(region=state.region(d.q.v.FINE_TOL)))
        self.assertGreater(min(map(min,original(plan,record(source[0])))),0.)
        one = dict(plan,slots=plan["slots"][:1])
        for k,sign in enumerate((-1,1),1):
            test = radius(source[0],sign*2.**-28)
            prescribed(one,[dict(s=test)],k)
            self.assertTrue(np.array_equal(a.axis_points(source[0].graph),a.axis_points(test.graph)))
        result = support.change(plan,source,0)
        self.assertEqual(t.f.wire([d.q.serial(z) for z in result]),t.f.wire([d.q.serial(z) for z in end]))
        with self.assertRaisesRegex(ValueError,"stale layers"):
            support.change(plan,(clear(source[0]),*source[1:]),0)

    def test_sector_and_ratio_samples(self):
        for seed in [bytes(96),bytes([255])*96,bytes(range(96))]:
            g = [list(row) for row in grid(seed)]
            check = panel(dict(entropy=seed.hex(),matrices=g))
            self.assertEqual(check.shape,(192,4))
            self.assertTrue(((check[:,:2]>=.67)&(check[:,:2]<=1.5)).all())
            self.assertTrue((np.bincount((check[:,3]//15).astype(int))==8).all())
            g[0][3] = 15.
            with self.assertRaises(AssertionError):
                panel(dict(entropy=seed.hex(),matrices=g))

    def test_held_family_cannot_be_hidden_by_larger_gain(self):
        from transform_transfer import combined
        from response_audit import save
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"transfer").mkdir()
            save(root/"index.json",dict(arms=["00","10","01","11"]))
            # Artificial scores. An old failure improves but a held visible
            # failure worsens, without changing either threshold decision.
            a = np.full((24,6535),.6)
            b = a.copy()
            a[0,0],a[3,0] = .92,.77
            b[0,1],b[3,1] = .76,.78
            np.savez(root/"full.npz",values=a)
            np.savez(root/"transfer/supplement.npz",values=b)
            x,parts = combined(root)
            def rule(x):
                return j.jr.restoration(x[0],x[3],x[0],x[3],parts,base_ok=True,
                                       trial_ok=True,retained=True)
            self.assertEqual([int(z.sum()) for z in parts.values()],[6,2916,36288]*2)
            hit = rule(x)
            self.assertFalse(hit["preserved"] or hit["progress"] or hit["new"])
            self.assertLess(hit["parts"]["held_original"]["gain"],0.)
            x[3,39211] = .74
            self.assertTrue(rule(x)["progress"])
            self.assertFalse(rule(x)["replace"])
            x[3,0] = .74
            self.assertTrue(rule(x)["replace"])
            x[3,-1] = np.nextafter(.74,1.)
            self.assertEqual(rule(x)["new"],[78419])
            self.assertFalse(rule(x)["progress"])

    def test_every_column_both_directions_and_selected_index(self):
        extra = grid(bytes(range(96)))[:8]
        group = []
        for k in range(4):
            p = np.array([[1.,3.],[3.,1.],[6.,k+1.]])
            phases = []
            for h in range(2):
                mask = np.zeros((3,2,12,12),bool)
                mask[:,:,1,2] = mask[:,:,4,5] = mask[:,:,k+1,9-h] = True
                points = {name:np.argwhere(mask[c//2,c%2])[:,::-1].astype(float)
                          for c,name in enumerate(VIEWS[1:])}
                phases.append(dict(stages=mask,points=dict(points,axis=p)))
            group.append(dict(s=SimpleNamespace(graph=p),phases=phases))
        with TemporaryDirectory() as tmp,patch.object(a,"axis_points",lambda v:v):
            path = Path(tmp)/"supplement.npz"
            j.measure([group],range(2),path,within=True,directions=True,separate_start=True,extra_grid=extra)
            def run():
                return d.verify([group],Path(tmp),expected_groups=1,phase_count=2,filename=path.name,
                                within=True,extra_grid=extra)
            result = run()
            self.assertLessEqual(result["direction_error"],1e-12)
            self.assertLessEqual(result["selected_error"],1e-12)
            with np.load(path,allow_pickle=False) as f:
                arrays = dict(f)
            self.assertEqual(arrays["directed"].shape,(6,25,2))
            arrays["choices"][0,0,0] = len(extra)
            np.savez(path,**arrays)
            with self.assertRaisesRegex(ValueError,"directional choices"):
                run()


if __name__=="__main__":
    unittest.main()
