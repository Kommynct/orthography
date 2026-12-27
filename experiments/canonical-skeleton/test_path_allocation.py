"""Geometry, budget, displacement, decision and counterfactual controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from shapely.geometry import box

from adaptive_axes import certificate
from elastic_edit import a,open_path,q,spread
from joint_routing import demands,domain,links,optimize
from path_allocation import allocate,reroute
from test_active_pair import Symbolic
from verify_routing import intervention
import verify_collective_transaction as verify


class Geometry(unittest.TestCase):
    def test_transfer_and_reload(self):
        from feasibility_observations import t
        line = q.joint_empty()[0]
        for k in range(4):
            line,_ = line.insert(q.c.line([6.+3*k,12.],[9.+3*k,12.]),[1.,1.],(k if k else None,None))
        signal = np.array([.71,-.66,.24])
        for s in (line,spread(line,.23),open_path(line,-.2,.58),open_path(line,.25,1.)):
            state = s.surgery(add=box(10.,10.,11.,11.),cut=box(10.2,10.2,10.4,10.4))
            original = q.serial(state)
            z,r = allocate(state,signal,dict(pressure=.3,peak=.8),1)
            self.assertEqual(q.serial(state),original)
            self.assertEqual(z.precision,state.precision)
            self.assertAlmostEqual(z.cut.area,state.cut.area)
            self.assertAlmostEqual(z.added.area,state.added.area)
            self.assertTrue(a.connected(z.graph) and np.isfinite(z.graph.pack()).all())
            intervention(original["graph"],q.serial(z)["graph"],r)
            back = t.f.restore(q.serial(z))
            self.assertEqual(q.serial(z),q.serial(back))
            self.assertTrue(z.region(q.v.FINE_TOL).equals(back.region(q.v.FINE_TOL)))
            for (i,j),(p,radii) in zip(z.graph.edges,a.curves(z.graph),strict=True):
                self.assertTrue(np.array_equal(p[[0,-1]],z.graph.nodes[[i,j],:2]))
                self.assertTrue(np.array_equal(radii[[0,-1]],z.graph.nodes[[i,j],2]))
        for h in (0,1):
            z,r = allocate(line,signal,dict(pressure=.13+.32*h,peak=.68+.17*h),h)
            key,issues = certificate(z.graph)
            self.assertFalse(issues)
            self.assertEqual((key,[]),certificate(z.graph,True))
            if not h:
                previous = r
        self.assertNotEqual(r["width"],previous["width"])
        self.assertNotEqual(r["gap"],previous["gap"])

    def test_variable_resolution_and_seam(self):
        counts = []
        for span in ((2.4,2.9),(3.7,4.1)):
            u = q.joint_empty()[0]
            z,h = reroute(u,None,np.array([12.,12.]),np.array([.6,.8]),span,.91,.6,-.2)
            self.assertEqual(h,z.graph.edges[-1][1])
            counts.append(len(z.graph.edges))
            segments = list(a.curves(z.graph))
            for k,(p,_) in enumerate(segments):
                r,_ = segments[k-1]
                np.testing.assert_allclose(r[3]-r[2],p[1]-p[0],rtol=0,atol=1e-12)
        self.assertGreater(counts[1],counts[0])

    def test_load_from_passes(self):
        x = np.full((6,25),.5)
        self.assertEqual([v["pressure"] for v in demands(x)],[.25]*4)
        x[2,24] = .73
        loads = demands(x)
        self.assertEqual(loads[0],loads[3])
        self.assertGreater(loads[0]["pressure"],loads[1]["pressure"])
        self.assertAlmostEqual(sum(z["pressure"] for z in loads),1.)


class Synthetic(Symbolic):
    """Preassigned scalars only. Do not exercise any actual search stream."""
    sparse = False

    def project(self,states,label,indices=None):
        tags = super().project(states,label,indices)
        for k in tags:
            r = self.local(k)
            r["key"] = [self.order[k%4],k//4]
            if self.sparse and 4<=k<8:
                r["bad"].append("local")
                r["score"][0] = 1
                self.items[k]["record"]["physical"]["bad"] = ["local"]
            graph = dict(nodes=[0,1],edges=[(0,1)])
            if k>=16:
                graph = dict(nodes=list(range(4)),edges=[(0,1),(1,2),(2,3),(3,1)])
            self.items[k]["record"]["state"]["graph"] = r["axis"] = graph
        return tags

    def compare(self,p,r):
        t = self.table
        if (p,r) not in t.forward:
            roles = dict(self.local(k)["key"] for k in (p[0],r[0]))
            value = .61
            if set(roles)=={0,3}:
                value = .85 if max(roles.values())<4 else .67
            if set(roles)=={1,2} and max(p[2],r[2]) and roles[1]==0:
                value = .86
            t.forward[p,r] = t.forward[r,p] = value
            t.units += 1
            t.records.append(dict(left=p,right=r,maxima=[value,value],transforms=[3,3],
                                  ties=[[1,1],[1,1]]))
        return t.forward[p,r]


def fake(state,signal,load,missing):
    opts = [dict(edges=[0],length=2.,end=j,root=1-j,direction=[1.,0.],merit=j,
                 clearance=1.) for j in (1,0)]
    return state,dict(load=load,missing=missing,action="path allocation",factor=1.,
        width=.91,predicted_mass=60.,predicted_peripheral=.004,span=[3.,3.],
        gap=2.2,options=opts,donor=2.)


class Choices(unittest.TestCase):
    def test_count(self):
        self.assertEqual(len(domain(5)),625)
        self.assertEqual(len(set.union(*(links(k) for k in domain(5)))),150)
        self.assertEqual(len(set.union(*(links(k) for k in domain(2)))),24)
        self.assertLessEqual(672+150+18*25,1295)

    def test_alignment_attribution_and_reversal(self):
        import subdivision_audit as dense
        from placement_evidence import separate
        # Synthetic fields. At any two nonzero placements only the second
        # transform fails, and only in the direction from smaller to larger.
        def field(p,grid):
            k = int(p[0])
            if len(grid)==1:
                return np.eye(8)[[k]]
            table = np.full((2,8),.60)
            if k%2:
                table[1,k+2::2] = .78
            return table
        values = np.full((6,6535,2),.60)
        values[:,1:].reshape(6,6,33,33,2)[:,:,1:,1:,1] = .78
        reverse = values.argmax(-1).astype(bool)
        data = dict(keys=np.array([[i,j,0,0] for i,j in dense.PAIRS]),
            values=values.max(-1),directed=values,choices=(values>.74).astype(int),
            transform=reverse.astype(int),reverse=reverse)
        with TemporaryDirectory() as tmp,patch.object(dense,"fields",side_effect=field), \
             patch.object(dense,"points",side_effect=lambda z,c,h: np.array([2*z+bool(h)])):
            folder = Path(tmp)
            np.savez(folder/"supplement.npz",**data)
            report = dense.verify([list(range(4))],folder,expected_groups=1,within=True,
                phase_count=33,filename="supplement.npz",extra_grid=np.zeros((2,4)),fixed_views=True)
            self.assertEqual(report["winner_error"],0)
            with np.load(folder/"verified.npz") as archive:
                result = dict(archive)
        local = dict(kept=np.ones((4,33,3,2),bool))
        local["kept"][0,1,0,0] = False
        evidence = separate(data,result,local)
        for name in ("requires_change","displaced_from_pass","neither_alone","failures"):
            self.assertTrue((evidence[name]==1024).all())
        self.assertEqual(evidence["intact"][0,0],992)
        self.assertFalse(evidence["sibling_clear"].any())
        result["at_nominal_transforms"][0,1,0] = .61
        self.assertRaises(AssertionError,separate,data,result,local)

    def test_reconstruct_decision(self):
        for sparse in (False,True):
            histories = []
            for order in ([0,1,2,3],[2,0,3,1]):
                log = Synthetic(order)
                log.sparse = sparse
                coeff = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])[order]
                start = log.project(None,"collective")
                with patch("joint_competition.displace",return_value=(None,{})), \
                     patch("joint_routing.allocate",side_effect=fake):
                    chosen,result = optimize(coeff,start,log)
                guards = dict(axes=[dict(key=log.local(k)["key"]) for k in result["final"]],
                              kept=np.ones((4,1,3,2),bool).tolist())
                reply = log.reply(coeff,chosen,result)
                with TemporaryDirectory() as tmp,patch.object(verify,"read",return_value=guards):
                    def check():
                        return verify.inspect_competition(reply,Path(tmp),verify.table(reply["journal"]),
                                                          reopen=True,routing=True)[0]
                    metrics = check()
                    work = metrics["work"]
                    self.assertEqual(work["matched"],450)
                    self.assertEqual(work["initial"],378 if sparse else 672)
                    self.assertLessEqual(work["units"],1295)
                    self.assertEqual(metrics["all"]["pending"]["incomplete"]+len(reply["journal"]["events"][-1]["tested"]),625)
                    self.assertEqual(metrics["prior"]["complete"]["supported"],0)
                    self.assertEqual(metrics["matched"]["size"],16)
                    self.assertEqual(metrics["choice"]["tags"],result["final"])
                    self.assertEqual(metrics["choice"]["local"],[0]*5)
                    with np.load(Path(tmp)/"crossings.npz",allow_pickle=False) as f:
                        self.assertTrue(np.array_equal(f["observed"],np.isfinite(f["values"])))
                        self.assertTrue(np.array_equal(f["covered"],np.isfinite(f["partial_scores"])))
                        self.assertFalse(((f["repaired"]|f["new"])&~f["observed"]).any())
                        self.assertTrue(np.array_equal(f["crossed"][0],result["measured"]))
                        self.assertEqual(f["tags"].shape,(625,4))
                        self.assertEqual(f["matched"].shape,(16,4))
                    histories.append([[tags[order.index(i)]//4 for i in range(4)]
                                     for tags in (e["selected"] for e in log.trace)])
                    events = reply["journal"]["events"]
                    events[3]["requests"][0]["lower"][0] += 1
                    self.assertRaises(AssertionError,check)
                    events[3]["requests"][0]["lower"][0] -= 1
                    events[-1]["matched"] = [0]*4
                    self.assertRaises(AssertionError,check)
            self.assertEqual(*histories)


if __name__=="__main__":
    unittest.main()
