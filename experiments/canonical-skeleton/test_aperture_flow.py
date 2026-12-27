"""Prospective synthetic checks. No audit inputs, prior examples or fresh starts."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from shapely.geometry import box

from adaptive_axes import certificate
from aperture_flow import energy,maps,redistribute
from elastic_edit import a,atlas,open_path,q
from feasibility_observations import t
from joint_routing import optimize
from test_path_allocation import Synthetic,fake
from test_shared_wall import stroke
from verify_apertures import check_change
import verify_collective_transaction as verify
from verify_connectivity import examine


class Apertures(unittest.TestCase):
    signal = np.array([.57,-.26,.82])
    load = dict(pressure=.21,peak=.77)

    def test_gradient(self):
        source = open_path(stroke(),.18,1.)
        state,r = redistribute(source,self.signal,self.load,0)
        first = r["initial_knots"]
        edges,controls = maps(r["counts"],r["flare"])
        f = energy(first,state.graph.nodes[:,2],edges,controls,r["options"][0],r["blur"])
        for x in (first,r["knots"],first*.94,first*1.055):
            _,grad,_ = f(x)
            for i in range(5):
                d = np.sin(.21+np.arange(x.size)*(i+.39)).reshape(x.shape)
                actual = (f(x+1.e-6*d)[0]-f(x-1.e-6*d)[0])/2.e-6
                self.assertAlmostEqual(float((grad*d).sum()),actual,delta=2.e-6)
            np.testing.assert_allclose(grad.sum(0),0.,atol=1.e-11,rtol=0.)
        self.assertLess(r["trace"]["final"]["energy"],r["trace"]["initial"]["energy"])

    def test_rigid_shift_and_internal_motion(self):
        base = open_path(stroke(),-.22,.57)
        state,r = redistribute(base,self.signal,self.load,1)
        start = r["initial_knots"]
        edges,controls = maps(r["counts"],r["flare"])
        def setup(origin):
            return energy(origin,state.graph.nodes[:,2],edges,controls,r["options"][0],r["blur"])
        shift = np.array([1.27,-.935])
        f = setup(start)
        g = setup(start-shift)
        bent = start.copy()
        bent[2] += [.11,-.08]
        bent[-1] += [-.04,.14]
        for x in (start,bent,r["knots"],start*.92):
            ref,d,field = f(x)
            for fun,k in ((f,x+shift),(g,x),(g,x-shift)):
                val,v,z = fun(k)
                self.assertAlmostEqual(ref,val,delta=1.e-11)
                np.testing.assert_allclose(d,v,atol=1.e-11,rtol=0.)
                np.testing.assert_allclose(field["estimated"],z["estimated"],atol=1.e-11,rtol=0.)
                np.testing.assert_allclose(v.sum(0),0.,atol=1.e-11,rtol=0.)
        self.assertGreater(np.linalg.norm(f(bent)[1]-f(start)[1]),1.e-6)
        np.testing.assert_allclose((r["knots"]-start).sum(0),0.,atol=1.e-11,rtol=0.)
        trial = deepcopy(r)
        trial["knots"] += .01*shift
        self.assertRaises(AssertionError,check_change,q.serial(base)["graph"],q.serial(state)["graph"],trial)

    def test_transport(self):
        for share in (.56,1.):
            base = open_path(stroke(),-.17,share)
            state = base.surgery(add=box(10.,10.,11.,11.),cut=box(10.2,10.2,10.4,10.4))
            initial = q.serial(state)
            result,r = redistribute(state,self.signal,self.load,0)
            self.assertEqual(initial,q.serial(state))
            self.assertEqual(state.precision,result.precision)
            self.assertAlmostEqual(state.added.area,result.added.area)
            self.assertAlmostEqual(state.cut.area,result.cut.area)
            self.assertEqual(r["donor"]>0,share<1.)
            current = q.serial(result)
            old,new = initial["graph"],current["graph"]
            check_change(old,new,r)
            restored = t.f.restore(current)
            self.assertEqual(q.serial(restored),current)
            self.assertTrue(result.region(q.v.FINE_TOL).equals(restored.region(q.v.FINE_TOL)))
            self.assertTrue(a.connected(result.graph))
            self.assertEqual(len(atlas(result.graph).paths),3)
            self.assertEqual(verify.graph_counts(new),(0,2,2))
            for (i,j),(p,v) in zip(result.graph.edges,a.curves(result.graph),strict=True):
                np.testing.assert_array_equal(p[[0,-1]],result.graph.nodes[[i,j],:2])
                np.testing.assert_array_equal(v[[0,-1]],result.graph.nodes[[i,j],2])
            key,issues = certificate(result.graph)
            self.assertFalse(issues)
            self.assertEqual(certificate(result.graph,True),(key,[]))
            for attr,value in (("contacts",(0,1)),("predicted_mass",.1),("action","share wall"),
                               ("factor",.5*r["factor"]),("options",r["options"][1:])):
                self.assertRaises(AssertionError,check_change,old,new,dict(r,**{attr:value}))
            bad = deepcopy(new)
            bad["handles"][0][1][1] += .1
            self.assertRaises(AssertionError,check_change,old,bad,r)
            z,e = redistribute(state,self.signal,dict(pressure=.4,peak=.89),1)
            self.assertNotEqual(q.serial(z),current)
            self.assertNotEqual(e["width"],r["width"])

    def test_policy(self):
        from shared_wall import redistribute as wall
        from path_allocation import allocate
        s = stroke()
        u,r = redistribute(s,self.signal,self.load,0)
        check_change(q.serial(s)["graph"],q.serial(u)["graph"],r)
        s = open_path(s,-.14,.58)
        for method in (wall,allocate):
            z,r = method(s,self.signal,self.load,0)
            self.assertRaises(AssertionError,check_change,q.serial(s)["graph"],q.serial(z)["graph"],r)

    def test_corner(self):
        ring = np.zeros((13,13),bool)
        ring[1:12,1:12] = True
        ring[2:11,2:11] = False
        for k,values in enumerate(((1,1),(2,2),(2,1),(2,1))):
            mask = ring.copy()
            if k==1:
                mask[1:12,6] = True
            if k>=2:
                mask[np.arange(2,11),np.arange(2,11)] = True
            if k==3:
                mask = mask[:,::-1]
            r,image = examine(mask)
            self.assertEqual((r["edge"],r["corner"]),values)
            self.assertEqual(bool(r["contacts"]),k>=2)
            np.testing.assert_array_equal((image==0).all(axis=-1),mask)


class Vetoed(Synthetic):
    rejected = set()
    def project(self,*args,**kwargs):
        ids = super().project(*args,**kwargs)
        for k in ids:
            if k>=16 and self.order[k%4] in self.rejected:
                z = self.local(k)
                z["bad"].append("synthetic veto")
                z["score"][0] += 1
                self.items[k]["record"]["physical"]["bad"] = ["synthetic veto"]
        return ids


class Purchases(unittest.TestCase):
    def test_reuse_and_exact_exclusion(self):
        for failures in (1,2,4):
            order = [2,0,3,1]
            log = Vetoed(order)
            log.rejected = set(range(failures))
            signal = np.array([[1.,1.,1.],[1.,-1.,-1.],[-1.,1.,-1.],[-1.,-1.,1.]])[order]
            start = log.project(None,"collective")
            with patch("joint_competition.displace",return_value=(None,{})), \
                 patch("joint_routing.allocate",side_effect=fake):
                chosen,result = optimize(signal,start,log)
            reply = log.reply(signal,chosen,result)
            guards = dict(axes=[dict(key=log.local(k)["key"]) for k in result["final"]],
                          kept=np.ones((4,1,3,2),bool).tolist())
            with TemporaryDirectory() as tmp,patch.object(verify,"read",return_value=guards):
                def check():
                    return verify.inspect_competition(reply,Path(tmp),verify.table(reply["journal"]),
                                                      reopen=True,routing=True)[0]
                stats = check()
                self.assertEqual(len(stats["blocked"]),failures)
                self.assertEqual(stats["matched"]["complete"]["bounds"]["all"]["choices"],
                                 2**(4-failures))
                self.assertLessEqual(stats["work"]["units"],1295)
                self.assertGreater(stats["work"]["saved"],0)
                self.assertEqual(stats["work"]["matched"]+stats["work"]["saved"],450)
                self.assertEqual(sum(z["complete"] for z in stats["matched_rows"]),2**(4-failures))
                last = reply["journal"]["events"][-1]
                last["paid"] += 1
                self.assertRaises(AssertionError,check)
                last["paid"] -= 1
                last["blocked"] = []
                self.assertRaises(AssertionError,check)


if __name__=="__main__":
    unittest.main()
