import unittest

import numpy as np

import joint_repair_check as c

r = c.repair
jr = c.j.jr


class JointRepairTests(unittest.TestCase):
    def test_phases_do_not_downcast(self):
        p = np.array([[0.,1.],[1.5,2.2],[3.,2.],[5.,4.]])
        q = p.copy()
        q[1,1] += .29
        opts = [[dict(phases=[dict(points={k:z for k in c.VIEWS})])] for z in (p,q,p,q)]
        _,_,views,keys,_ = c.j.r.phase_tables(opts,((0.,0.),))
        self.assertEqual(views.dtype,np.float64)
        vx,vy = (c.d.fields(z,c.d.IDENTITY)[0] for z in (p,q))
        exact = max((c.d.fields(q,c.d.GRID)@vx).max(),(c.d.fields(p,c.d.GRID)@vy).max())
        np.testing.assert_allclose(views[keys.index((0,1,0,0))],exact,atol=1e-12,rtol=0)

    def test_scope_and_joint_only(self):
        rows = c.logic()
        self.assertFalse(rows["scope"]["clean"]["replace"])
        self.assertTrue(rows["scope"]["clean"]["feasible"])
        for k in ("axis","crossed","fresh"):
            case = rows["scope"][k]
            self.assertTrue(case["replace"])
            self.assertFalse(case["parts"]["original"]["opportunity"])
        self.assertEqual([k for k,v in rows["corners"].items() if v["progress"]],["11"])

    def test_ineligible_ties_and_turnover(self):
        x = np.full(len(c.t.IDS),.5)
        x[0],x[1] = .92,.8
        y = np.full_like(x,.5)
        for valid,retained in (([False,True],True),([True,False],True),([True,True],False)):
            self.assertFalse(c.decide(x,y,x,y,valid,retained)["replace"])
        def trial(y):
            return c.decide(x,y,x,y,[True,True],True)
        y[1] = .77
        self.assertTrue(trial(y)["progress"])
        self.assertFalse(trial(y)["replace"])
        y[1] = .82
        self.assertFalse(trial(y)["progress"])
        y[1],y[-1] = .5,np.nextafter(.74,1.)
        self.assertEqual(trial(y)["new"],[len(y)-1])
        self.assertFalse(trial(y)["progress"])
        y[-1] = .74
        x[0],x[1] = .7400008,.6
        z = x.copy()
        z[0] = .7400012
        self.assertFalse(c.decide(x,y,z,y,[True,True],True)["replace"])

    def test_incomplete_or_disagreeing_blocks(self):
        x = np.full(len(c.t.IDS),.7)
        for bad in (x[:-1],x*np.nan,x+.01):
            with self.assertRaises(ValueError):
                c.decide(x,x,bad,x,[True,True],True)
        for parts in (dict(c.PARTS,duplicate=c.PARTS["axis"]),dict(axis=c.PARTS["axis"])):
            with self.assertRaises(ValueError):
                jr.restoration(x,x,x,x,parts,base_ok=True,trial_ok=True,retained=True)
        with self.assertRaisesRegex(ValueError,"at 1"):
            jr.parity([.5,.74],[.5,.740000001])

    def test_continuation_invariant_to_exact_split_and_translation(self):
        state = c.fixture()[0]
        trial,detail = r.continuation(state)
        self.assertEqual(tuple(c.q.v.curves.topology(state.region())),(1,0))
        self.assertEqual(tuple(c.q.v.curves.topology(trial.region())),(1,1))
        self.assertIsNone(r.continuation(trial))
        p = np.array(detail["controls"])
        np.testing.assert_allclose(c.a.c.bezier(3)[1]@p,[12.,12.2+detail["depth"]],atol=1e-10,rtol=0)
        split,_ = state.split(0,.37)
        for s,offset in ((split,0.),(c.q.translated(state,np.array([.4,-.2])),[.4,-.2])):
            _,other = r.continuation(s)
            np.testing.assert_allclose(other["controls"],p+offset,atol=1e-10,rtol=0)
        np.testing.assert_array_equal(trial.graph.nodes,state.graph.nodes)

    def test_edit_assignment_and_relabeling(self):
        states = c.fixture()
        x = np.full((6,151),.5)
        for row in (1,2,3,4,5):
            self.assertEqual(r.propose(states,x,5)[1]["changed"],[])
            x[row,-1] = .85
            self.assertTrue(set(r.propose(states,x,5)[1]["changed"])<=set(c.PAIRS[row]))
            x[row,-1] = .5
        x[0,1] = .8
        trial,report = r.propose(states,x,5)
        self.assertEqual(report["changed"],[0])
        perm = [3,1,0,2]
        xp = x[[c.PAIRS.index(tuple(sorted((perm[i],perm[k])))) for i,k in c.PAIRS]]
        reordered,record = r.propose([states[i] for i in perm],xp,5)
        self.assertEqual(record["changed"],[2])
        for i,k in enumerate(perm):
            self.assertEqual(c.q.serial(trial[k]),c.q.serial(reordered[i]))
        with self.assertRaises(ValueError):
            r.propose(states,x[:5],5)

    def test_two_unilateral_repairs_can_be_staged_together(self):
        u,v,_,_ = c.fixture()
        x = np.full((6,151),.5)
        x[[0,5],1] = .9
        self.assertEqual(r.propose((u,v,v,u),x,5)[1]["changed"],[0,3])
        self.assertEqual(r.propose((u,u,v,v),x,5)[1]["changed"],[])

    def test_point_trace_across_all_saved_stages(self):
        group = c.archived_group("start",c.D3)
        start = group[0]
        curve = c.a.dense(start["s"].graph)
        point = curve[curve[:,1].argmin()]
        result = c.support(group,0,False)
        self.assertEqual(result["kept"].shape,(4,33,3,2))
        rows = result["traces"][0]
        self.assertEqual(len(rows),99)
        for j,row in enumerate(rows):
            p,h = divmod(j,3)
            desc = start["phases"][p]
            self.assertEqual(len(row["values"]),6)
            frame = c.a.vc.inverse_frame(desc["ink"],row["size"])
            for k,mask in enumerate(desc["stages"][h]):
                xy = frame(np.argwhere(mask))
                delta = xy-(point+c.t.PHASES[p])
                self.assertEqual(row["values"][4+k],bool(np.any((delta**2).sum(axis=1)<=1.)))
        z = dict(phases=start["phases"][:3])
        def trace(feature):
            return [r["values"] for r in c.t.b.trace(z,feature,(2,[]),phases=c.t.PHASES[:3])]
        for kind in (tuple(point),point.tolist(),point):
            self.assertEqual(trace(kind),[r["values"] for r in rows[:9]])
        self.assertTrue(all(len(v)==6 for v in trace("topology")))
        self.assertTrue(all(len(v)==4 for v in trace("area")))
        self.assertFalse(any(any(v) for v in trace(np.array([-20.,-20.]))))
        for bad in (np.ones((2,1)),[np.nan,0.],"unknown"):
            with self.assertRaises(ValueError):
                trace(bad)

    def test_minimum_edits_are_only_a_lower_bound(self):
        x = np.full((6,151),.74)
        self.assertEqual(c.coverage(x,0)["minimum_covers"],[()])
        x[[0,2,4,5],0] = .84
        x[4,1:] = .9
        row = c.coverage(x,0)
        self.assertEqual(row["minimum_covers"],[(0,3),(1,3)])
        self.assertEqual(row["fixed_flags"],152)
        self.assertEqual(row["fixed_peak"],.9)
        x[:,0] = .85
        self.assertEqual(len(c.coverage(x,1)["minimum_covers"]),4)

    def test_recovery_loads_frozen_controls(self):
        groups = {}
        slot,five = c.resume(groups)
        self.assertEqual((slot,tuple(groups)),(0,c.NAMES))
        row = c.coverage(c.t.vector(five,0),slot)
        self.assertEqual(row["flags"].tolist(),[151,0,139,0,151,1])
        for name in c.NAMES[1:]:
            self.assertEqual(c.t.snapshot(groups[name][1:]),c.t.snapshot(groups["start"][1:]))
            self.assertEqual(c.coverage(c.t.vector(five,c.NAMES.index(name)),slot)["fixed_flags"],152)
