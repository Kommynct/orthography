"""Regress geometry, independent evidence and primitive attribution before draws."""
from copy import deepcopy
import json
import unittest

import numpy as np
from shapely.geometry import box

from adaptive_axes import certificate
from elastic_edit import a,atlas,open_path,q
from feasibility_observations import t
from open_sweep import interpolate,redistribute
from test_shared_wall import stroke
from verify_collective_transaction import graph_counts
from verify_open_sweep import check_change
from verify_turn_pixels import capture,describe,inspect,summarize


class OpenSweep(unittest.TestCase):
    signal = np.array([.82,-.62,.24])
    load = dict(pressure=.17,peak=.77)

    def test_conservation_and_reconstruction(self):
        for share in (.56,1.):
            loop = open_path(stroke(),.17,share)
            state = loop.surgery(add=box(10.,10.,11.,11.),cut=box(10.2,10.2,10.4,10.4))
            old = q.serial(state)
            result,e = redistribute(state,self.signal,self.load,0)
            current = q.serial(result)
            self.assertEqual(q.serial(state),old)
            self.assertEqual(state.precision,result.precision)
            self.assertAlmostEqual(state.added.area,result.added.area)
            self.assertAlmostEqual(state.cut.area,result.cut.area)
            restored = t.f.restore(current)
            self.assertEqual(q.serial(restored),current)
            self.assertTrue(result.region(q.v.FINE_TOL).equals(restored.region(q.v.FINE_TOL)))
            self.assertTrue(a.connected(result.graph))
            self.assertEqual(len(atlas(result.graph).paths),1)
            before,new = old["graph"],current["graph"]
            self.assertEqual(graph_counts(new),(2,0,0))
            self.assertEqual(e["donor"]>0,share<1.)
            self.assertAlmostEqual(e["released"]+e["retained"],e["total"])
            self.assertGreater(e["released"],e["donor"])
            self.assertTrue(np.all(np.diff(e["progress"])>0))
            saved = json.loads(json.dumps(e,default=lambda z:z.tolist(),allow_nan=False))
            check_change(before,new,saved,self.signal)
            key,issues = certificate(result.graph)
            self.assertFalse(issues)
            self.assertEqual(certificate(result.graph,True),(key,[]))
            for (i,j),(p,w) in zip(result.graph.edges,a.curves(result.graph),strict=True):
                np.testing.assert_array_equal(p[[0,-1]],result.graph.nodes[[i,j],:2])
                np.testing.assert_array_equal(w[[0,-1]],result.graph.nodes[[i,j],2])
            for field,value in (("released",0.),("options",saved["options"][1:]),
                                ("action","path allocation"),("blend",.0),
                                ("factor",.8*e["factor"]),("load",dict(pressure=.4,peak=.8))):
                self.assertRaises(AssertionError,check_change,before,new,dict(saved,**{field:value}),self.signal)
            bad = deepcopy(new)
            bad["handles"][-1][0][1] += .04
            self.assertRaises(AssertionError,check_change,before,bad,saved,self.signal)
            changed = deepcopy(saved)
            changed["options"][-1]["merit"] -= .1
            self.assertRaises(AssertionError,check_change,before,new,changed,self.signal)
            other,r = redistribute(state,self.signal,dict(pressure=.36,peak=.84),1)
            self.assertNotEqual(q.serial(other),current)
            self.assertNotEqual(r["width"],e["width"])

    def test_projection_reads_physical_cap_after_slopes(self):
        loop = open_path(stroke(),.17,.56)
        trial,report = redistribute(loop,self.signal,self.load,0)
        source = q.serial(loop)["graph"]
        check_change(source,q.serial(trial)["graph"],report,self.signal)
        # Move down exactly one bisection step, keeping the handles,
        # scale and both reported costs consistent with the smaller path.
        graph = trial.graph
        s = report["factor"]
        area = a.axis_quality(graph)["ideal_area"]
        quantum = min(1.045,72.*s/area)/(2**18)
        smaller = s-quantum
        ratio = smaller/s
        nodes = graph.nodes.copy()
        nodes[:,:2] *= ratio
        tiny = a.Graph(nodes,graph.edges,graph.handles*ratio)
        p,w = a.arc_data(tiny)
        p -= np.average(p,axis=0,weights=w)
        cost = np.average(np.maximum(np.linalg.norm(p/[9.,9.2],axis=1)-.55,0.)**2,weights=w)
        mass = a.axis_quality(tiny)["ideal_area"]
        self.assertLessEqual(cost,.94*q.LIMITS["generated_peripheral"][0])
        self.assertLess(mass,area)
        forged = dict(report,factor=smaller,predicted_mass=mass,predicted_peripheral=cost)
        with self.assertRaisesRegex(AssertionError,"next scale is also feasible"):
            check_change(source,tiny.serial(),forged,self.signal)

    def test_ordered_controls_at_short_interval(self):
        p = np.array([[0.,0.],[3.,2.],[3.01,2.01],[8.,0.]])
        g = interpolate(p,np.eye(2),np.ones(len(p)))
        previous = None
        for curve,w in a.curves(g):
            step = np.diff(curve,axis=0)
            self.assertTrue((step[:,0]>0.).all())
            if previous is not None:
                np.testing.assert_allclose(previous,step[0],atol=1.e-12,rtol=0.)
            previous = step[-1]

    def test_policy_and_incoming_variation(self):
        from aperture_flow import redistribute as double
        from path_allocation import allocate
        line = stroke()
        x,e = redistribute(line,self.signal,self.load,0)
        old,ref = allocate(line,self.signal,self.load,0)
        self.assertEqual(q.serial(x),q.serial(old))
        check_change(q.serial(line)["graph"],q.serial(x)["graph"],e,self.signal)
        loop = open_path(line,-.14,.58)
        trial,r = double(loop,self.signal,self.load,0)
        self.assertRaises(AssertionError,check_change,q.serial(loop)["graph"],
                          q.serial(trial)["graph"],r,self.signal)
        first,u = redistribute(loop,self.signal,self.load,0)
        second,v = redistribute(open_path(line,.09,.58),self.signal,self.load,0)
        self.assertNotEqual(q.serial(first),q.serial(second))
        self.assertNotEqual(u["retained"],v["retained"])


class Attribution(unittest.TestCase):
    def test_corner_square_isolated_and_spur(self):
        line = np.zeros((15,15),bool)
        line[7,3:12] = True
        corner = line.copy()
        corner[8:11,11] = True
        self.assertFalse(inspect(corner)["junctions"])
        corner[12,6] = True
        self.assertEqual(inspect(corner)["isolated"],1)
        spur = line.copy()
        spur[6,7] = True
        z = inspect(spur)
        self.assertEqual((z["junctions"],z["spurs"]),([(7,7)],[(6,7)]))
        block = spur.copy()
        block[6,8] = True
        z = inspect(block)
        self.assertEqual((z["squares"],len(z["junctions"]),len(z["tips"])),([[6,7]],2,2))
        row = dict(first_loss=["minimized","incidence"],extraction=[
            dict(terminal_pixels=2,isolated=0,junction_pixels=[],loss=None),
            dict(terminal_pixels=2,isolated=0,junction_pixels=[0,1],loss="incidence")])
        summary = summarize(line,block,row)
        self.assertTrue(summary["new"])
        c = np.array([[7.,3.],[6.,7.],[7.,11.]])
        def part(mask,accepted=True):
            return (dict(start=0,end=8,kind="quadratic",accepted=accepted),c,mask)
        def classify(pieces,fallback=None):
            return describe((line,block),summary,pieces,fallback)["origin"]
        self.assertEqual(classify([part(np.rot90(block))]),"single primitive")
        self.assertEqual(classify([part(block)],"topology"),"unresolved")
        self.assertEqual(classify([part(block,False)]),"unresolved")
        self.assertEqual(classify([part(line),part(block & ~line)]),"assembly")
        row["extraction"][0]["terminal_pixels"] = 3
        self.assertRaises(AssertionError,summarize,line,block,row)

    def test_primitive_records_preserve_outputs(self):
        from verify_turn_pixels import sk,dm
        original = sk.equivariant_thinning,dm.rasterize
        trial,r = redistribute(open_path(stroke(),.17,.56),OpenSweep.signal,OpenSweep.load,0)
        reference = a.describe(trial.graph)
        with capture() as seen:
            observed = a.describe(trial.graph)
        self.assertEqual(original,(sk.equivariant_thinning,dm.rasterize))
        self.assertEqual(len(seen),3)
        for expected,pair in zip(reference["stages"],observed["stages"],strict=True):
            np.testing.assert_array_equal(expected,pair)
            actual,fallback,entries = seen[id(pair[0])]
            self.assertIs(actual[1],pair[1])
            self.assertTrue(entries)
            output = describe(pair,dict(new=False),entries,fallback)
            json.dumps(output,allow_nan=False,default=lambda z:z.tolist())
            self.assertEqual(len(entries),len(output["primitives"]))


if __name__=="__main__":
    unittest.main()
