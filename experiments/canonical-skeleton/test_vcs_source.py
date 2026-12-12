import unittest
from vcs_source import angle,blob,sorting,discrimination,memory

class TestVCS(unittest.TestCase):
    def test_angle(self):
        self.assertEqual(angle("images/VCS_360.png"),360)
        self.assertEqual(angle("VCS_10"),10)
        self.assertIsNone(angle("VCS_0.jpg"))
        self.assertIsNone(angle("other_10.png"))
    def test_projection(self):
        x=sorting(b"subjCode,Item,cluster_IDs\nreader,VCS_10,NOT_INTERPRETED\nreader,VCS_20,OTHER\n")
        self.assertEqual(x["possible_unordered_pairs"],1)
        self.assertEqual(x["reader_groups"],1)
    def test_design(self):
        x=discrimination(b"subjCode,expName,block_num,trial_num,top_stim,left_stim,right_stim,correct_resp,distance,response\nr,test,1,1,VCS_360,VCS_10,VCS_360,R,10,UNREAD\n")
        self.assertEqual(x["valid_design_rows"],1)
        self.assertEqual(x["correct_code_by_side"],[["R","right",1]])
        self.assertEqual(x["distance_label_vs_circular"],[["10",10,1]])

if __name__=="__main__":unittest.main()
