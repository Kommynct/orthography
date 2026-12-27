"""Prospective unit cases. Never construct a search activation or an audit draw."""
from copy import deepcopy
from hashlib import sha1
from importlib.util import cache_from_source
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from shapely.geometry import box

from adaptive_axes import certificate
from development_journal import Journal
from elastic_edit import a,atlas,open_path,q
from feasibility_observations import t
from joint_routing import domain
from shared_wall import redistribute
from verify_routing import intervention,live_intervention,partition,verify_optical
from verify_worker_inputs import sources


def stroke():
    s = q.joint_empty()[0]
    for k in range(4):
        p = q.c.line([6.+3*k,12.],[9.+3*k,12.])
        s,_ = s.insert(p,[1.,1.],(k if k else None,None))
    return s


class Wall(unittest.TestCase):
    signal = np.array([.74,-.35,.32])
    load = dict(pressure=.27,peak=.76)

    def test_contacts_restart_and_layers(self):
        for share in (.56,1.):
            base = open_path(stroke(),.17,share)
            state = base.surgery(add=box(10.,10.,11.,11.),cut=box(10.2,10.2,10.4,10.4))
            old = q.serial(state)
            fresh,e = redistribute(state,self.signal,self.load,0)
            self.assertEqual(e["action"],"share wall")
            self.assertEqual(e["donor"]>0,share<1.)
            self.assertEqual(old,q.serial(state))
            self.assertEqual(state.precision,fresh.precision)
            self.assertAlmostEqual(state.added.area,fresh.added.area)
            self.assertAlmostEqual(state.cut.area,fresh.cut.area)
            new = q.serial(fresh)
            live_intervention(old["graph"],new["graph"],e)
            restored = t.f.restore(new)
            self.assertEqual(q.serial(restored),new)
            self.assertTrue(restored.region(q.v.FINE_TOL).equals(fresh.region(q.v.FINE_TOL)))
            self.assertTrue(a.connected(fresh.graph))
            paths = atlas(fresh.graph).paths
            self.assertEqual(len(paths),3)
            self.assertTrue(all({p.vertices[0],p.vertices[-1]}==set(e["contacts"]) for p in paths))
            for (i,j),(c,r) in zip(fresh.graph.edges,a.curves(fresh.graph),strict=True):
                np.testing.assert_array_equal(c[[0,-1]],fresh.graph.nodes[[i,j],:2])
                np.testing.assert_array_equal(r[[0,-1]],fresh.graph.nodes[[i,j],2])
            bad = deepcopy(e)
            bad["options"].pop()
            self.assertRaises(AssertionError,live_intervention,old["graph"],new["graph"],bad)
            bad = deepcopy(e)
            bad["predicted_mass"] -= .01
            self.assertRaises(AssertionError,live_intervention,old["graph"],new["graph"],bad)

    def test_open_and_closed(self):
        s = stroke()
        x,e = redistribute(s,self.signal,self.load,0)
        self.assertEqual(e["action"],"path allocation")
        base = open_path(s,.0,1.)
        u,left = redistribute(base,self.signal,self.load,0)
        v,right = redistribute(base,self.signal,dict(pressure=.4,peak=.89),1)
        self.assertNotEqual(q.serial(u),q.serial(v))
        self.assertNotEqual(left["width"],right["width"])
        key,issues = certificate(u.graph)
        self.assertFalse(issues)
        self.assertEqual((key,[]),certificate(u.graph,True))
        log = Journal()
        k, = log.project([u],"generic shared path")
        log.local(k)
        log.extend([k],1,"second placement")
        info = log.local(k)
        self.assertEqual(len(info["cavities"]),2)
        item = dict(local=info,phases=2)
        verify_optical(item)
        z = info["optical"][-1]["spaces"][1]
        z[1] = not z[1]
        self.assertRaises(AssertionError,verify_optical,item)

    def test_historical_and_live_obligations(self):
        from path_allocation import allocate
        line = stroke()
        for fraction in (.56,1.):
            base = open_path(line,.17,fraction)
            before = q.serial(base)["graph"]
            bridge,old = allocate(base,self.signal,self.load,0)
            wall,new = redistribute(base,self.signal,self.load,0)
            left = q.serial(bridge)["graph"]
            right = q.serial(wall)["graph"]
            intervention(before,left,old)
            live_intervention(before,right,new)
            self.assertRaises(AssertionError,intervention,before,right,new)
            self.assertRaises(AssertionError,live_intervention,before,left,old)
            forged = dict(old,action="share wall")
            self.assertRaises(AssertionError,live_intervention,before,left,forged)
            self.assertRaises(AssertionError,live_intervention,before,left,new)
        trial,e = allocate(line,self.signal,self.load,0)
        live_intervention(q.serial(line)["graph"],q.serial(trial)["graph"],e)

    def test_coverage(self):
        keys = domain(5)
        for count in range(5):
            tags = set(range(16,16+count))
            off,on = partition(keys,tags)
            self.assertEqual(len(off),4**count*5**(4-count))
            self.assertFalse(set(off)&set(on))
            self.assertEqual(set(keys),set(off)|set(on))
            self.assertTrue(all(not set(p)&tags for p in off))
            self.assertTrue(all(set(p)&tags for p in on))


class Pins(unittest.TestCase):
    def test_source_cache_and_tamper(self):
        name = "phase114/curve_regions.py"
        names = sorted([name,cache_from_source(name)])
        found = sources(names)
        self.assertEqual(set(found),{name})
        self.assertEqual(found[name],"5f3f70af0a9b7f08dae28b50ae52fee82bc3fd99")
        for p in ("results/curve_regions.py","phase114/unpinned.py","../"+name,"/"+name):
            self.assertRaises(AssertionError,sources,[p])
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root/"ci").mkdir()
            (root/"phase114").mkdir()
            (root/name).write_bytes(b"x")
            pin = sha1(b"blob 1\0x").hexdigest()
            manifest = root/"ci/response-audit-inputs.txt"
            manifest.write_text(f"{pin}  {name}\n")
            self.assertEqual(sources(names,root),{name:pin})
            (root/name).write_bytes(b"y")
            self.assertRaises(AssertionError,sources,names,root)
            manifest.write_text("")
            self.assertRaises(AssertionError,sources,names,root)


if __name__=="__main__":
    unittest.main()
