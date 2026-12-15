import unittest
import numpy as np
from shapely.geometry import box

import autonomous_free_geometry as q
import free_geometry_state as f
import constructive_information as c
import joint_axis_restoration as a
import vector_topology_constructor as v

class Tests(unittest.TestCase):
    def test_empty_and_deterministic_birth(self):
        blank=q.joint_empty()
        self.assertTrue(all(s.region().is_empty for s in blank))
        s=q.birth(blank[0],1)
        t=q.birth(blank[0],1)
        self.assertEqual(q.serial(s),q.serial(t))
        self.assertTrue(blank[0].region().is_empty)
        self.assertFalse(s.region().is_empty)

    def test_free_operations_and_boundary(self):
        s=f.State(precision=q.GRID)
        s,_=s.insert(np.asarray(c.line([6.,12.],[18.,12.])),[1.,1.])
        h=q.insertion(s,3,"branch")
        self.assertEqual(len(h.graph.edges),3)
        h=q.insertion(h,4,"bridge")
        self.assertEqual(len(h.graph.edges),4)
        h=q.deform(h,5,[],True)
        self.assertEqual(len(h.graph.edges),5)
        self.assertEqual(h.precision,q.GRID)
        h=q.edit(h,6,"delete",[],1.)
        self.assertEqual(len(h.graph.edges),4)
        z=q.patch(13,large=True)
        self.assertTrue(z.is_valid and not z.is_empty)
        self.assertFalse(s.surgery(add=z).added.is_empty)

    def test_region_only_has_no_fabricated_axis(self):
        s=f.State(precision=q.GRID).surgery(add=box(6.,10.,18.,14.))
        d=q.visible_description(s.region())
        self.assertNotIn("axis",d["points"])
        self.assertEqual(set(d["points"]),set(q.VISIBLE))
        self.assertIsNone(q.physical(s,d)["legacy"])

    def test_joint_rank_and_missing_axis(self):
        # Synthetic pair responses exercise coupling without constructing
        # or admitting an individual glyph. Two simultaneous changes win.
        def opt():
            return {"record":{"physical":{"bad":[],"cohesion":(1,0.),"radial":.2,"generated_axis_present":False}}}
        options=[[opt(),opt()],[opt(),opt()],[opt()],[opt()]]
        table={}
        for i,j in q.PAIRS:
            for u in range(len(options[i])):
                for w in range(len(options[j])):
                    score=.95 if (i,j)==(0,1) and u==w==0 else (
                        .99 if (i,j)==(0,1) and u!=w else .65)
                    table[i,j,u,w]=[{"channel":name,"pair":[i,j],"similarity":score} for name in q.VISIBLE]
        base=q.group_rows(table,(0,0,0,0))
        ranked=q.ranked_choices(options,table,True,base,q.phys_for(options,(0,0,0,0)))
        self.assertEqual(ranked[0][1],(1,1,0,0))

    def test_actual_pair_table_matches_legacy(self):
        s=f.State(precision=q.GRID)
        s,_=s.insert(np.asarray(c.line([6.,12.],[18.,12.])),[1.1,1.1])
        t=s
        t,_=t.insert(np.asarray(c.line([12.,7.],[12.,17.])),[1.1,1.1])
        ds=[a.describe(h.graph,allow_disconnected=True,region_override=h.region(v.FINE_TOL)) for h in (s,t,s,t)]
        table=q.pair_tables([[{"d":d}] for d in ds])
        got={(r["channel"],tuple(r["pair"])):r["similarity"] for r in q.group_rows(table,(0,)*4)}
        expected={(r["channel"],tuple(r["pair"])):r["similarity"] for r in a.compare(ds)}
        self.assertEqual(got.keys(),expected.keys())
        np.testing.assert_allclose(list(got.values()),[expected[k] for k in got],atol=1e-6)

if __name__=="__main__":
    unittest.main()
