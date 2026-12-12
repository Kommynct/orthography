import tempfile,unittest
from pathlib import Path
from sfu_design_join import exact_maps,gaze_join
class JoinTests(unittest.TestCase):
    def test_map(self):
        g={"x":{i+1:((i//4,(i//2)%2,i%2),("A1","A2","B1","B2")[i//2],1) for i in range(8)}}
        a=exact_maps(g)
        self.assertEqual(a["local_relevant_feature_indices"]["000"],[1,2])
        self.assertEqual(a["first144_recorded_rows"],8)
    def test_gaze_conflicts_excluded(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"g.csv";p.write_text("ExperimentName,Subject,Trial,TrialPhase,CorrectCategory,Duration,SubjectResponse\nFeedback2,x,1,2,A1,999,private\nFeedback2,x,1,4,A2,888,private\nFeedback2,x,2,4,A2,777,private\n")
            g={"Feedback2":{"x":{1:((0,0,0),"A1",1),2:((0,1,0),"A2",1)}}}
            a=gaze_join(p,g)["Feedback2"]
            self.assertEqual(a["matching_keys"],1)
            self.assertEqual(a["mismatched_target_keys"],1)
            self.assertEqual(a["phase_coverage"],{"none":1,"4":1})
            self.assertNotIn("private",str(a))
