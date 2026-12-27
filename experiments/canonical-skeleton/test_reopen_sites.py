"""Numerical differentiability checks and a designed change in the limiting relation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import physical_response as motion
from elastic_edit import a,q,spread
from test_network_growth import Record
import reopen_sites as search
import verify_collective_transaction as verify


class Tangent(unittest.TestCase):
    def test_adjoint_of_cached_normalized_splat(self):
        rng = np.random.default_rng(7301)
        x = rng.normal(size=(39,2))
        y = rng.normal(size=(25,2))
        def field(z,grid):
            return a.old.point_vectors(z,[grid],dtype=np.float64)[0]
        target = field(y,a.ID)
        vector = rng.normal(size=x.shape)
        for index in (0,341,702,1011):
            grid = a.old.FINE[index]
            u = field(x,grid)
            gradient = motion.gradient(x,a.MATRICES[index],u,target,float(u@target))
            np.testing.assert_allclose(gradient.sum(0),0.,rtol=0,atol=1e-12)
            self.assertAlmostEqual(float(np.sum(gradient*x)),0.,delta=1e-12)
            step = 1.e-7
            numerical = ((field(x+step*vector,grid)-field(x-step*vector,grid))@target)/(2*step)
            self.assertAlmostEqual(np.sum(gradient*vector),numerical,delta=2e-7)

    def test_pivot_table_transport(self):
        # Only numerical clouds. Exercise all point, channel and witness keys
        # with asymmetric coordinates. The isolated binding LP is tested below.
        from types import SimpleNamespace
        from development_table import Table
        table = Table()
        table.near = {}
        rng = np.random.default_rng(3702)
        graph,_ = q.joint_empty()[0].insert(q.c.line([6.,12.],[18.,12.]),[1.,1.])
        items = []
        for k in range(2):
            phases = []
            for h in range(2):
                points = {c:12.+rng.normal(size=(11+k,2)) for c in a.CHANNELS}
                physical = {c:(z,np.ones(2)) for c,z in points.items()}
                phases.append(dict(points=points,physical=physical))
            table.register(k,phases)
            items.append(dict(s=graph,phases=phases))
        table.rows(0,1,2)
        def step(graphs,blocks,samples):
            self.assertEqual(len({(x[2],x[3]) for x in samples}),50)
            self.assertTrue(all(np.isfinite(r[-1]).all() for r in samples))
            return np.linspace(-.1,.1,blocks[-1]),dict()
        with patch.object(motion,"minimize",side_effect=step):
            states,record = motion.propose(SimpleNamespace(items=items,table=table),(0,1),[1,0])
        self.assertEqual(table.units,25)
        self.assertEqual(record["order"],[1,0])
        self.assertEqual(len(states),2)
        self.assertTrue(50<=len(record["faces"])<=300)

    def test_weighted_displacement_at_shared_nodes(self):
        state = q.joint_empty()[0]
        for k in range(4):
            state,_ = state.insert(q.c.line([6.+3*k,12.],[9.+3*k,12.]),[1.,1.],
                                   (k if k else None,None))
        for source in (state,spread(state,.5)):
            before = q.serial(source)
            z = source.graph.nodes[:,:2]
            field = np.column_stack([.38*np.cos(z[:,1]),.2*np.sin(z[:,0])])
            self.assertIs(motion.displace(source,field*0.),source)
            trial = motion.displace(source,field)
            self.assertEqual(before,q.serial(source))
            self.assertEqual(source.graph.edges,trial.graph.edges)
            self.assertTrue(a.connected(trial.graph))
            self.assertGreater(np.linalg.norm(trial.graph.nodes[:,:2]-z),.01)
            if source is state:
                parts = [p for p,_ in a.curves(trial.graph)]
                for left,right in zip(parts,parts[1:]):
                    np.testing.assert_allclose(left[3]-left[2],right[1]-right[0],rtol=0.,atol=1.e-12)

    def test_minimax_with_a_pass_at_risk(self):
        from collective_worker import run
        data,_,_ = run({"method":"smoke"})
        self.assertEqual(data["denied"],["checkout","directory","process","socket"])
        self.assertAlmostEqual(data["result"]["binding"],.5,delta=1.e-7)
        self.assertAlmostEqual(data["result"]["peak"],.76,delta=1.e-7)


class Shift(Record):
    def project(self,states,label,indices=None):
        tags = super().project(states,label,indices)
        for k in tags:
            i = self.items[k]["record"]["identity"]
            if label=="transport":
                p = self.trace[5]["selected"][i]
                body = self.items[p]["record"]["state"]["graph"]
                self.local(k)["axis"] = self.items[k]["record"]["state"]["graph"] = body
        return tags

    def compare(self,p,r):
        t = self.table
        if (p,r) not in t.forward:
            roles = dict(self.local(k)["key"] for k in (p[0],r[0]))
            value = .58
            if set(roles)=={1,2} and min(roles.values())<4:
                value = .84
            if set(roles)=={0,1} and roles[1]>=4 and roles[0]<6:
                value = .80
            t.forward[p,r] = t.forward[r,p] = value
            t.units += 1
            t.records.append(dict(left=p,right=r,maxima=[value,value],transforms=[2,2],
                                  ties=[[1,1],[1,1]]))
        return t.forward[p,r]


def model(log,pivot,priority):
    order = sorted(range(4),key=priority.__getitem__)
    faces = [[p,r,2,v,0.,0.] for (p,r),v in log.table.forward.items()
             if p[0] in pivot and r[0] in pivot]
    incident = [max(v for p,r,k,v,x,y in faces if p[0]==pivot[i]) for i in order]
    fields = [np.zeros((len(log.local(pivot[i])["axis"]["nodes"]),2)) for i in order]
    return None,dict(order=order,fields=fields,faces=faces,peak=max(incident),incident=incident)


class Dominated(Shift):
    """Inject synthetic local losses without reference to a drawn start."""
    def project(self,states,label,indices=None):
        tags = super().project(states,label,indices)
        for k in tags:
            if k<16 and self.local(k)["key"][1] in (0,3):
                self.local(k)["unresolved"].append(["fixture",k])
                self.local(k)["score"][1] = 1
        return tags


class Joint(unittest.TestCase):
    def test_dense_parity(self):
        from joint_competition import initialize
        for order in ([0,1,2,3],[2,0,3,1]):
            coeff = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])[order]
            histories = []
            costs = []
            for prune in (False,True):
                journal = Dominated(order)
                start = journal.project(None,"collective")
                with patch("joint_competition.displace",return_value=(None,{})):
                    initialize(coeff,start,journal,3,prune=prune)
                histories.append([(v["selected"],v["key"],v["greedy"],v["greedy_key"])
                                  for v in journal.trace])
                costs.append(journal.table.units)
            self.assertEqual(*histories)
            self.assertEqual(costs,[672,210])

    def test_all_restrictions(self):
        from itertools import combinations,product
        groups = list(product(*[[i,i+4] for i in range(4)]))
        for sites in combinations(range(4),2):
            keep = [t for t in groups if all(k==i or i in sites for i,k in enumerate(t))]
            edges = set.union(*(search.links(t) for t in keep))
            self.assertEqual(len(edges),13)
            costs = [len(search.links(t)-edges) for t in groups]
            self.assertEqual(sorted(costs),[0]*4+[3]*8+[5]*4)

    def test_reopen_and_reconstruct(self):
        for fixture in (Shift,Dominated):
            self.check_reconstruction(fixture)

    def check_reconstruction(self,fixture):
        histories = []
        for order in ([0,1,2,3],[2,0,3,1]):
            coeff = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])[order]
            def grow(s,join,c,loss,pressure):
                return s,dict(action="branch",link=[0],pressure=pressure,outlets=2,inserted=False,
                              contraction=.8,observed_loss=loss)
            def reach(s,step,c,loss,pressure):
                return s,dict(step=step,paths=[1],observed_loss=loss,pressure=pressure)
            log = fixture(order)
            start = log.project(None,"collective")
            with patch("joint_competition.displace",return_value=(None,{})), \
                 patch.object(search,"restore",side_effect=reach),patch.object(search,"grow",side_effect=grow), \
                 patch.object(search,"propose",side_effect=model):
                states,decision = search.optimize(coeff,start,log)
            reply = log.reply(coeff,states,decision)
            guards = dict(axes=[dict(key=log.local(k)["key"]) for k in decision["final"]],
                       kept=np.ones((4,1,3,2),bool).tolist())
            with TemporaryDirectory() as tmp,patch.object(verify,"read",return_value=guards):
                def check():
                    return verify.inspect_competition(reply,Path(tmp),verify.table(reply["journal"]),reopen=True)
                summary,_ = check()
                self.assertEqual(summary["restricted"]["complete"]["supported"],0)
                self.assertGreater(summary["second"]["complete"]["supported"],0)
                self.assertEqual(summary["forecast"]["witnesses"],300)
                work = summary["work"]
                self.assertEqual(work["restricted"],7)
                self.assertEqual(work["total"],1288 if fixture is Shift else 1078)
                self.assertEqual(work["late"],3 if fixture is Shift else 11)
                with np.load(Path(tmp)/"crossings.npz",allow_pickle=False) as f:
                    self.assertEqual(bool((~f["observed"]).any()),fixture is Dominated)
                    self.assertTrue(np.array_equal(f["observed"],np.isfinite(f["values"])))
                    self.assertFalse(((f["new"]|f["repaired"])&~f["observed"]).any())
                self.assertEqual(len(summary["finalists"])==16,fixture is Dominated)
                labels = [log.local(decision["final"][order.index(i)])["key"] for i in range(4)]
                histories.append(labels)
                final = reply["journal"]["events"][-1]
                saved = final["requests"][0]["edge"]
                final["requests"][0]["edge"] = [0,1]
                self.assertRaises(AssertionError,check)
                final["requests"][0]["edge"] = saved
                reply["journal"]["events"][6]["model"]["faces"][0][3] += .1
                self.assertRaises(AssertionError,check)
        self.assertEqual(histories[0],histories[1])


if __name__=="__main__":
    unittest.main()
