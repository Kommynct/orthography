import unittest
from unittest.mock import patch
import numpy as np

import feedback_restoration as f

q=f.q
r=f.r

class Tests(unittest.TestCase):
    def test_all_incident_pairs_and_passing_protection(self):
        d={"physical":{"14/raw":(np.array([[3.,4.],[5.,6.]]),np.ones(2))}}
        group=[{"d":d,"phases":[d]*len(r.PHASES)} for _ in range(q.N)]
        rows=[]
        for j in range(1,4):
            rows.append({"pair":[0,j],"channel":"14/raw","similarity":.8 if j==1 else .6,
                "flags":1 if j==1 else 0,"target":0,"source":j,"target_phase":1,
                "source_phase":2,"transform":0})
        with patch.object(q.ic,"skeleton_witness",return_value=(np.eye(2),np.zeros(2))):
            trees,guide=f.all_rival_views(group,rows,0)
        self.assertEqual([z["pair"] for z in guide],[[0,1],[0,2],[0,3]])
        self.assertEqual(len(trees),3)
        np.testing.assert_allclose(trees[0].data,d["physical"]["14/raw"][0]-np.asarray(r.PHASES[1]))

    def test_terminal_loss_and_actual_whole_path_edit(self):
        s=q.f.State(precision=q.GRID)
        s,(i,j)=s.insert(np.asarray(q.c.line([6.,12.],[18.,12.])),[1.1,1.1])
        s,k=s.split(0,.5)
        s,_=s.insert(np.asarray(q.c.line([12.,12.],[12.,7.])),[1.1,1.1],(k,None))
        d=q.a.describe(s.graph,allow_disconnected=True,region_override=s.region(q.v.FINE_TOL))
        option={"s":s,"d":d}
        option["phases"]=r.phase_descriptions(option)
        loss=f.terminal_loss(option)
        self.assertIsNotNone(loss)
        self.assertEqual(len(loss[3]["terminal_distances"]),15)
        trees=[f.cKDTree(q.a.axis_points(s.graph))]
        z,guide=f.terminal_repair(option,226001,trees)
        self.assertIsNotNone(z)
        self.assertTrue(z.region().is_valid)
        self.assertEqual(guide["loss"]["terminal"],loss[1])
        self.assertGreater(z.region().symmetric_difference(s.region()).area,.1)

    def test_first_stage_parity_with_appended_option(self):
        def sample(p):
            return {"phases":[{"points":{k:np.asarray(p,float) for k in q.VISIBLE}}]}
        one=sample([[2,2],[3,3],[4,4],[5,5],[6,6]])
        two=sample([[2,2],[2,3],[2,4],[3,4],[4,4]])
        initial=[[one],[two],[one],[two]]
        n,_,tensor,keys,_=r.phase_tables(initial,((0.,0.),))
        extended=[[one,two],[two],[one],[two]]
        m,_,after,ak,_=r.phase_tables(extended,((0.,0.),))
        self.assertLessEqual(f.parity(n,tensor,keys,m,after,ak),1e-6)
        changed=after.copy()
        changed[ak.index(keys[0]),0,0,0]+=.01
        with self.assertRaises(ValueError):f.parity(n,tensor,keys,m,changed,ak)

    def test_feedback_slots_are_disjoint_from_exchange_slots(self):
        self.assertEqual(len(set(f.RESERVED)),len(f.OPS))
        self.assertFalse(set(f.RESERVED)&set(f.e.EXCHANGE_SLOTS))

if __name__=="__main__":
    unittest.main()
