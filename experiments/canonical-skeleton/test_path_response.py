"""Pre-draw unit tests. No solution, complete challenge or tuning."""
import ast
from itertools import combinations
import unittest
from unittest.mock import patch

import numpy as np

from blind_worker import invoke
import phase_robust_geometry as phase
from recovery_screen import a, assemble, choose_source, method, q, selection_input
from recovery_task import ROOT


class PathTests(unittest.TestCase):
    def test_unrelated_knots_and_straight_limit(self):
        source = method(ROOT)
        self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom))
                             for n in ast.walk(ast.parse(source))))
        result,_ = invoke(source+"""
def propose(data):
    turn = np.array([0.,math.pi/2])
    p,t,h,r = path_block(np.zeros(2),np.array([6.,3.]),0.,turn,
                         np.array([3.,1.5*math.pi]),2.)
    assert np.isinf(r[0]) and abs(r[1]-3)<1e-12
    assert abs(h[0,0]-1)<1e-12 and np.max(abs(p[1]-[3.,0.]))<1e-12
    assert close_lengths(np.eye(2),np.array([1.,3.]),np.ones(2),np.ones(2)*2) is None
    turns = distribute(np.array([-1.,2.,4.]),2.,np.zeros(3))
    assert turns[0]==0 and abs(sum(turns)-2)<1e-12
    decode,d,_,_ = coupled_chart(np.array([7.,11.,1.]),np.array([17.,11.,1.125]))
    programs = []
    for z in np.vstack((np.eye(d),-np.eye(d),np.linspace(-.9,.7,d))):
        path,nodes,r = decode(z)
        assert np.array_equal(path[:,0],nodes[:,:2])
        assert np.array_equal(path[:,-1],np.roll(nodes[:,:2],-1,axis=0))
        assert np.min(r)>=2.125-1e-10
        programs.append(public_state(path,nodes))
    return programs
""",{})
        self.assertEqual(len(result),17)
        for geometry in result:
            state = assemble(geometry,q.joint_empty()[0])
            self.assertEqual(state.graph.nodes[[0,6]].tolist(),[[17.,11.,1.125],[7.,11.,1.]])
            self.assertGreater(a.axis_quality(state.graph)["shortest_edge"],1.5)
        self.assertGreater(len({str(x["nodes"]) for x in result}),2)

    def test_physical_ranking_sees_only_public_data(self):
        cloud = [[-2.,0.],[0.,1.],[2.,-1.]]
        pairs = [dict(pair=[i,j],witnesses={str(k):[cloud]*7 for k in (i,j)})
                 for i,j in combinations(range(4),2)]
        data = dict(pairs=pairs,maps=a.MATRICES[[0,49]].tolist(),private="do not project")
        def projected(hidden):
            views = [dict(veto=v,clouds=[[cloud]]+[[cloud]*3]*6,private=hidden)
                     for v in (True,False,False)]
            return selection_input(data,2,views)
        self.assertEqual(projected(0),projected(1))
        self.assertNotIn("private",str(projected(0)))
        result,_ = invoke(choose_source(method(ROOT)),projected(12))
        self.assertEqual(result["others"],[0,1,3])
        self.assertEqual(result["selected"],1)
        self.assertEqual(len(result["scores"][1]),19)
        self.assertEqual(result["scores"][0],result["scores"][1])

    def test_public_scores_independent_of_hidden_block(self):
        # Vary length, order, repeats and overlap. Include a hidden point
        # identical to a later public one and retain all hidden comparisons.
        xs = [np.array([[1.,1.],[3.,i+.25],[i+.75,5.]]) for i in range(11)]
        def start(points,mask):
            ties = []
            s,w,index,n = phase.directional_scores(points,ties=ties,public=mask)
            self.assertEqual(len(ties),n)
            self.assertEqual(index[mask].tolist(),[0,1,2])
            return [v[:3,:3].tobytes() for v in (s,w,np.stack(ties,axis=1))]
        with patch.object(a.old,"FINE",a.old.FINE[:12]):
            expected = start(xs[:3],[True]*3)
            for h in (xs[3:5],xs[::-1],xs[2:3]*4):
                p = xs[:1]+h+xs[1:3]
                self.assertEqual(start(p,[True]+[False]*len(h)+[True]*2),expected)
            with self.assertRaises(ValueError):
                phase.directional_scores(xs,public=[False]*11)
