import unittest
import numpy as np

import structural_metric_graph as g

class Tests(unittest.TestCase):
    def test_line_samples_and_subdivision(self):
        a=g.build([[0,0],[2,0]],[(0,1)])
        b=g.build([[0,0],[1,0],[2,0]],[(0,1),(1,2)])
        numbers,_=g.compare(a,b)
        np.testing.assert_allclose(numbers,0.,atol=1e-9)
        self.assertLessEqual(a.cover,g.STEP/2+1e-9)
        self.assertAlmostEqual(a.sample_weights.sum(),2.)

    def test_edge_removal_same_vertices(self):
        pts=[[0,0],[1,0],[1,1],[0,1]]
        a=g.build(pts,[(0,1),(1,2),(2,3),(3,0)])
        b=g.build(pts,[(0,1),(1,2),(2,3)])
        r,w=g.compare(a,b,witness=True)
        self.assertGreater(r[:,1].max(),1.5)
        self.assertAlmostEqual(r[:,3].max(),0.)
        self.assertEqual(w[0]["total_pairs"],len(a.geodesics))

    def test_disconnected_isolate_and_rank_zero(self):
        p=[[0,0],[1,0],[2,0]]
        a=g.build(p,[(0,1),(1,2)])
        b=g.build(p,[(0,1)])
        r,w=g.compare(a,b,witness=True)
        self.assertGreater(r[:,3].max(),0.)
        self.assertGreater(w[0]["lost_connection"],0)
        c=g.build([[0,0]],[])
        r,_=g.compare(c,c)
        np.testing.assert_array_equal(r[:,0],0.)
        self.assertTrue(np.isnan(r[:,1:5]).all())

    def test_cycle_shortest_routes(self):
        a=g.build([[0,0],[1,0],[1,1],[0,1]],[(0,1),(1,2),(2,3),(3,0)])
        k=np.array([0,3]);t=np.array([.1,.9])
        result=g.pair_distances(a.vertex_geodesics,a.edges,a.lengths,k,t,np.array([0]),np.array([1]))
        self.assertAlmostEqual(result[0],.2)
        result=g.pair_distances(a.vertex_geodesics,a.edges,a.lengths,np.array([0,0]),np.array([.1,.4]),np.array([0]),np.array([1]))
        self.assertAlmostEqual(result[0],.3)

    def test_projection_ties_not_incident_vertex(self):
        a=g.build([[0,0],[2,0],[0,2],[2,2]],[(0,1),(2,3)])
        _,_,d,amb=g.project(np.array([[1.,1.]]),a)
        self.assertAlmostEqual(d[0],1.);self.assertTrue(amb[0])
        b=g.build([[0,0],[2,0],[0,2]],[(0,1),(0,2)])
        _,_,_,amb=g.project(np.array([[-1.,-1.]]),b)
        self.assertFalse(amb[0])

    def test_common_rotation_and_reflection(self):
        a=g.build([[0,0],[2,0],[2,2]],[(0,1),(1,2)])
        b=g.build([[0,0],[2,0],[2.1,2]],[(0,1),(1,2)])
        before,_=g.compare(a,b)
        M=np.array([[0.,1.],[1.,0.]])
        after,_=g.compare(g.rotate(a,M),g.rotate(b,M))
        np.testing.assert_allclose(before,after,atol=1e-9)
        with self.assertRaises(ValueError):g.rotate(a,[[1,1],[0,1]])

    def test_pixel_chain_contraction(self):
        mask=np.zeros((8,8),bool);mask[3,1:7]=True
        q=g.pixel_graph(mask)
        self.assertEqual(len(q.points),2);self.assertEqual(len(q.edges),1)

if __name__=="__main__":unittest.main()
