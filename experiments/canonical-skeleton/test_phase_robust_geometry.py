import unittest
import numpy as np

import phase_robust_geometry as r

q=r.q

def synthetic(points):
    return {"points":{name:np.asarray(points,float) for name in q.VISIBLE}}

class Tests(unittest.TestCase):
    def test_independent_phase_pairs_detect_cross_phase_collision(self):
        line=synthetic([[2,2],[3,3],[4,4],[5,5],[6,6]])
        bend=synthetic([[2,2],[2,3],[2,4],[3,4],[4,4]])
        phases=((0.,0.),(.05,0.))
        options=[[{"phases":[x,y]}] for x,y in [(line,bend),(bend,line),(line,line),(bend,bend)]]
        nominal,robust,tensor,keys,_=r.phase_tables(options,phases)
        index=keys.index((0,1,0,0))
        matrix=tensor[index,0]
        self.assertGreater(matrix[0,1],.999)
        self.assertGreater(matrix[1,0],.999)
        self.assertGreater(matrix[0,1],matrix[0,0])
        row=robust[(0,1,0,0)][0]
        self.assertEqual(row["comparisons"],4)
        self.assertNotEqual(row["target_phase"],row["source_phase"])
        self.assertAlmostEqual(nominal[(0,1,0,0)][0]["similarity"],float(matrix[0,0]))

    def test_nominal_parity(self):
        p=synthetic([[2,2],[3,3],[4,4],[5,5],[6,6]])
        b=synthetic([[2,2],[2,3],[2,4],[3,4],[4,4]])
        options=[[{"d":x,"phases":[x]}] for x in (p,b,p,b)]
        nominal,_,_,_,_=r.phase_tables(options,((0.,0.),))
        expected=q.pair_tables(options)
        for k in expected:
            np.testing.assert_allclose([x["similarity"] for x in nominal[k]],
                                       [x["similarity"] for x in expected[k]],atol=1e-6)

    def test_actual_shifted_description_unchanged_observer(self):
        s=q.f.State(precision=q.GRID)
        s,_=s.insert(np.asarray(q.c.line([6.,12.],[18.,12.])),[1.1,1.1])
        d=q.a.describe(s.graph,allow_disconnected=True,region_override=s.region(q.v.FINE_TOL))
        phases=r.phase_descriptions({"s":s,"d":d},((0.,0.),(.05,0.)))
        shifted=q.translated(s,np.array([.05,0.]))
        actual=q.a.describe(shifted.graph,allow_disconnected=True,region_override=shifted.region(q.v.FINE_TOL))
        for name in q.VISIBLE:np.testing.assert_array_equal(phases[1]["points"][name],actual["points"][name])
        self.assertEqual(r.topology_profile(phases)["tested"],12)

    def test_phase_rank_counts_not_only_worst_row(self):
        rows=[{"similarity":.8,"flags":3,"excess_sum":.12},
              {"similarity":.76,"flags":2,"excess_sum":.03}]
        worst,flags,total,similarity=r.phase_rank(rows)
        self.assertAlmostEqual(worst,.06)
        self.assertEqual(flags,5)
        self.assertAlmostEqual(total,.15)
        self.assertAlmostEqual(similarity,.8)

if __name__=="__main__":
    unittest.main()
