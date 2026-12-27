import ast
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

import blind_recovery as run
from blind_worker import invoke
from feasibility_observations import a, q, t
from recovery_input import read_start
from recovery_task import ROOT, design
from response_audit import PAIRS, save
import verify_mixed_access as signed


def fixture(latent):
    spec = dict(operations=["open"],revision=3,radius_step=2.**-28)
    return design(spec,bytes(range(40))+bytes([latent])*32+bytes(range(8)))


class IsolationTests(unittest.TestCase):
    def test_file_process_network_and_environment(self):
        source = """def propose(data):
    import os, sys
    assert 'GITHUB_SHA' not in os.environ and 'PYTHONPATH' not in os.environ
    assert not any('canonical-skeleton' in p for p in sys.path)
    assert not any(k.startswith(('recovery_', 'opportunity', 'verify_')) for k in sys.modules)
    assert np.linalg.svd(np.eye(2),compute_uv=False).tolist()==[1.,1.]
    return dict(total=float(nd.gaussian_filter1d(np.asarray(data),1.).sum()))
"""
        result,proof = invoke(source,[1.,2.,3.])
        self.assertAlmostEqual(result["total"],6.)
        self.assertEqual(proof["filter_checks"],["checkout","directory","process","socket"])

    def test_hidden_variation_never_reaches_input(self):
        previous = None
        for h in (0,255):
            plan = fixture(h)
            after = run.p.endpoint(plan)
            before = run.reverse(plan,after)
            signed.prescribed(plan,[dict(s=x) for x in after],7)
            signed.prescribed(plan,[dict(s=x) for x in before],0)
            records = [dict(state=q.serial(z),withheld=h,solution=q.serial(after[0])) for z in before]
            # Corrupt every nonpublic row. Alter both hidden handles and irrelevant fields.
            scores = np.zeros((12,6535),float)
            scores[1::2] = h
            scores[0,1+33+2] = .95
            masks = np.zeros((4,33,2,64,64),bool)
            for i in range(4):
                for phase in range(33):
                    masks[i,phase,:,i,phase:phase+2] = True
            order = [2,1,3,0]
            with TemporaryDirectory() as scratch:
                folder = Path(scratch)
                save(folder/"start.json",records)
                np.savez(folder/"start-audit-pixels.npz",**{
                    "masks_"+str(s):masks for s in (14,18,24)},solution=h)
                np.savez(folder/"full.npz",keys=[[i,k,j,j] for i,k in PAIRS for j in range(2)],values=scores)
                projected = read_start(folder,order)
            self.assertEqual(set(projected),{"members","pairs","maps","peripheral"})
            self.assertEqual(len(projected["maps"]),1200)
            self.assertNotIn("solution",json.dumps(projected))
            self.assertNotIn("withheld",json.dumps(projected))
            hit, = [z for z in projected["pairs"] if z["failures"]]
            self.assertEqual(hit["pair"],[1,3])
            self.assertEqual(hit["witnesses"]["1"][1],[[2,1],[3,1]])
            self.assertEqual(hit["witnesses"]["3"][1],[[1,0],[2,0]])
            opened = t.f.wire(q.serial(after[0]))
            if previous is not None:
                self.assertNotEqual(opened,previous[0])
                self.assertEqual(t.f.wire(projected),previous[1])
            previous = opened,t.f.wire(projected)

    def test_chart_basis_round_trip_and_field_math_only(self):
        source = (ROOT/"recovery_method.py").read_text()
        self.assertFalse(any(isinstance(z,(ast.Import,ast.ImportFrom)) for z in ast.walk(ast.parse(source))))
        # Exercise coordinate conversion with artificial endpoints. No conflict or search.
        stub = """
def numerical(data):
    decode,n,_,_ = chart(np.array([6.,11.,1.]),np.array([18.,11.,1.25]))
    p,nodes,r = decode(np.linspace(-.8,.6,n))
    x,_ = samples(p)
    return dict(geometry=public_state(p,nodes),fields=fields(x,np.array(data)).tolist())
propose = numerical
"""
        maps = [0,51,1163]
        result,_ = invoke(source+stub,a.MATRICES[maps].tolist())
        geometry = result["geometry"]
        # 11 is not an integer multiple of 3 / 2**32. Check the complete
        # cyclic incidence before conversion and reject the former drift.
        for (i,j),curve in zip(geometry["edges"],geometry["controls"],strict=True):
            self.assertEqual(curve[0],geometry["nodes"][i][:2])
            self.assertEqual(curve[-1],geometry["nodes"][j][:2])
        self.assertEqual(geometry["controls"][0][0],[18.,11.])
        broken = json.loads(json.dumps(geometry))
        broken["controls"][0][0][1] = 3*round(11*2**32/3)/2**32
        with self.assertRaisesRegex(ValueError,"changed handles"):
            run.assemble(broken,q.joint_empty()[0])
        trial = run.assemble(geometry,q.joint_empty()[0])
        self.assertEqual(run.obs.facts(trial)["uncertified"],[])
        fields = a.old.point_vectors(a.axis_points(trial.graph),[a.old.FINE[h] for h in maps],dtype=float)
        np.testing.assert_allclose(fields,result["fields"],rtol=0,atol=1e-12)
        with self.assertRaises(ValueError):
            run.assemble(dict(result["geometry"],cut="unverified"),trial)


if __name__=="__main__":
    unittest.main()
