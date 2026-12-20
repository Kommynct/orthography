"""D4 controls for false coupling, missing evidence and exact restart."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from shapely.geometry import Polygon

import joint_feasibility as f
from feasibility_observations import axis_facts, depth, observation, region_invariant
from verify_joint_feasibility import saved, tables


def example(arms,*,supported=True,directions=True):
    x = np.asarray(arms,float)
    assert x.shape==(4,6)
    masks = {i:np.arange(6)%3==i for i in range(3)}
    blocks = {n:dict(valid=True,retained=supported or h!=1,unresolved=[],
                      feasible=bool(x[h].max()<=.74 and (supported or h!=1)))
              for h,n in enumerate(f.NAMES)}
    moves = {}
    for u,v in f.EDGES:
        a,b = x[f.NAMES.index(u)],x[f.NAMES.index(v)]
        moves[u+"-"+v] = f.j.jr.restoration(a,b,a,b,masks,base_ok=True,trial_ok=True,
                                              retained=blocks[v]["retained"])
    cross = f.interaction(x,x,np.arange(6)<2)
    return f.classify(moves,blocks,cross,True,directions),cross


# Rows 0 and 1 involve both edited slots. Rows 2 and 3 have one editable endpoint.
CROSSED = [[.74,.5,.9,.82,.5,.5],[.91,.5,.5,.82,.5,.5],
           [.5,.81,.9,.5,.5,.5],[.5,.5,.5,.5,.5,.5]]
CLEAR = [.5]*6


class FeasibilityTests(unittest.TestCase):
    def test_distinct_crossed_barriers(self):
        result,cross = example(CROSSED)
        self.assertEqual(result["outcome"],"coupled_pass_conflict")
        self.assertEqual([z.tolist() for z in cross["barriers"]],[[0],[1]])
        self.assertFalse(len(cross["common"]))
        self.assertEqual(cross["patterns"][[4,2]].tolist(),[1,1])

    def test_tied_independent_improvements(self):
        rows = [[.5,.5,.9,.9,.5,.5],[.5,.5,.5,.9,.5,.5],
                [.5,.5,.9,.5,.5,.5],CLEAR]
        result,_ = example(rows)
        self.assertTrue(result["joint_only_under_rule"])
        self.assertEqual(result["outcome"],"direct_without_coupling_proof")
        self.assertEqual(result["routes"],{"10":False,"01":False})

    def test_one_order_works_despite_infeasible_middle(self):
        rows = [[.5,.5,.9,.82,.5,.5],[.5,.5,.5,.82,.5,.5],
                [.5,.5,.9,.5,.5,.5],CLEAR]
        result,_ = example(rows)
        self.assertEqual(result["outcome"],"sequential_repair")
        self.assertEqual(result["routes"],{"10":True,"01":False})
        self.assertEqual(result["feasible"],["11"])
        reverse,_ = example([rows[0],rows[2],rows[1],rows[3]])
        self.assertEqual(reverse["routes"],{"10":False,"01":True})

    def test_two_orders_and_single(self):
        result,_ = example([[.92,.5,.5,.5,.5,.5],[.85,.5,.5,.5,.5,.5],
                            [.81,.5,.5,.5,.5,.5],CLEAR])
        self.assertTrue(all(result["routes"].values()))
        result,_ = example([[.86,.5,.5,.5,.5,.5],CLEAR,[.86,.5,.5,.5,.5,.5],CLEAR])
        self.assertEqual(result["outcome"],"single_repair")
        self.assertEqual(result["singles"],["10"])

    def test_global_progress_and_clean_start_are_distinct(self):
        self.assertEqual(example([CLEAR]*4)[0]["outcome"],"feasible_start")
        tiny = [.7400005,.5,.5,.5,.5,.5]
        self.assertEqual(example([tiny,tiny,tiny,CLEAR])[0]["outcome"],"endpoint_without_direct_repair")
        self.assertEqual(example([tiny]*4)[0]["outcome"],"no_feasible_corner")

    def test_lost_support_or_unconfirmed_edit_blocks_coupling(self):
        for kwargs in (dict(supported=False),dict(directions=False)):
            result,_ = example(CROSSED,**kwargs)
            self.assertEqual(result["outcome"],"direct_without_coupling_proof")

    def test_unchanged_edge_and_illegal_interaction(self):
        v = np.zeros((6,3))
        v[5,2] = .81
        self.assertEqual(f.graph(v)["uncovered"],[(2,3)])
        v[5,2],v[0,2] = 0,.81
        self.assertTrue(f.graph(v)["cover"])
        data = np.array(CROSSED)
        data[3,-1] += .001
        with self.assertRaisesRegex(ValueError,"nonincident"):
            f.interaction(data,data,np.arange(6)<2)

    def test_export_and_axes(self):
        states = f.factorial()
        self.assertEqual(tuple(states),f.NAMES)
        for name,group in states.items():
            facts = [axis_facts(s,i) for i,s in enumerate(group)]
            self.assertEqual([z["parallel"] for z in facts[:2]],[name[0]=="1",name[1]=="0"])
            self.assertEqual(len({tuple(z["key"]) for z in facts}),4)
            records = [dict(state=f.q.serial(s),path=f.q.v.path(s.region(f.q.v.FINE_TOL))) for s in group]
            self.assertEqual(saved(records),f.t.wire(records))
            f.t.reload_bytes(saved(records))
        with self.assertRaises(ValueError):
            f.edit(states["00"],2)

    def test_exact_polygon_invariant_survives_reflection_and_split(self):
        a = Polygon([(0,0),(2,0),(2,1),(0,1)])
        b = Polygon([(5,3),(3,3),(1,3),(2,6),(6,6)])
        self.assertEqual(region_invariant(a),region_invariant(b))
        self.assertNotEqual(region_invariant(a),region_invariant(Polygon([(0,0),(2,0),(2,1)])))

    def test_straight_mask_cannot_support_bend(self):
        mask = np.zeros((7,7),bool)
        mask[4,1:6] = True
        self.assertEqual(depth(mask,lambda p:np.asarray(p)[...,::-1],[3,3]),0.)

    def test_one_real_curve_through_full_support_trace(self):
        state = f.fixture()[1]
        z = f.j.w.materialize(state,1,0,"trace")
        f.extend([z])
        rows,keep = observation(z,1)
        self.assertEqual(keep.shape,(33,3,2))
        self.assertEqual(len(rows),99)
        self.assertTrue(all(len(r["apex"])==len(r["values"])==6 for r in rows))
        self.assertTrue(all("depth" in e for r in rows for e in r["extraction"]))

    def test_independent_row_order_and_corrupt_winner(self):
        keys = [(i,k,h,h) for i,k in f.PAIRS for h in range(4)]
        x = np.zeros((24,6535))
        x[7,3] = .82
        with TemporaryDirectory() as root:
            out = Path(root)
            np.savez(out/"full.npz",keys=keys,values=x,reverse=x<0,transform=x.astype(int))
            np.savez(out/"verified.npz",keys=keys,dense=x,winner=x)
            self.assertEqual(tables(out)[0][3,6538],.82)
            np.savez(out/"verified.npz",keys=keys,dense=x,winner=x+1e-10)
            with self.assertRaises(AssertionError):
                tables(out)
