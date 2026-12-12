import unittest
import numpy as np
from alice_similarity import split,coords_for,response,fit,predictions,group_features,rank_corr,same_design
class Similarity(unittest.TestCase):
    def test_split(self):
        groups={(u,1):set(range(1,13)) for u in "abc"}
        rd=dict(zip("abc",range(3)))
        tr=split(groups,rd,0,0,True);te=split(groups,rd,0,0,False)
        self.assertEqual(set(tr),{("b",1),("c",1)})
        self.assertEqual(te,{("a",1):[3,6,9,12]})
        self.assertTrue(all(i%3!=0 for v in tr.values() for i in v))
    def test_coordinate_seal(self):
        raw=b"uid,trial_id,object_id,x,y\na,1,1,0,0\na,1,2,1,0\na,1,3,2,0\na,1,4,SECRET,SECRET\nb,1,1,SECRET,SECRET\n"
        x=coords_for(raw,{("a",1):[1,2,3]})
        self.assertTrue(np.allclose(response(x[("a",1)],[1,2,3]),[.75,1.5,.75]))
    def test_fit(self):
        x=np.array([[.5,1,1.5,1,1,1,1],[1,1.5,.5,1,1,1,1],[1.5,.5,1,1,1,1,1]])
        w=fit([(x,x[:,0])])
        self.assertTrue(np.allclose(w,[1,0,0],atol=1e-5))
        self.assertTrue(np.allclose(predictions(x,w,w)[:,0],x[:,0]))
    def test_serialized_histogram(self):
        self.assertTrue(same_design({"hist":{16:582}},{"hist":{"16":582}}))
        self.assertFalse(same_design({"hist":{16:581}},{"hist":{"16":582}}))
    def test_constant(self):
        x,p,z=group_features(np.zeros((7,30,30)),[1,2,3])
        self.assertTrue(z.all());self.assertTrue(np.all(x==1))
        self.assertEqual(rank_corr(x[:,0],np.arange(3)),0)
if __name__=="__main__":unittest.main()
