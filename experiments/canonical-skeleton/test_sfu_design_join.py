import tempfile,unittest
from pathlib import Path
from sfu_design_join import exact_maps,gaze_join,load_design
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

    def test_tail_timing_not_prefix_condition(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"trial.csv"
            lines=["Subject,TrialID,Feature1Value,Feature2Value,Feature3Value,CorrectResponse,FeedbackRT"]
            for i in range(8):
                lines.append(f"x,{i+1},{i//4},{(i//2)%2},{i%2},{('A1','A2','B1','B2')[i//2]},1000")
            lines.append("x,145,0,0,0,A1,0")
            p.write_text("\n".join(lines)+"\n")
            r=exact_maps(load_design(p))
            self.assertEqual(r["prefix_timing_counts"],{1:8})
            self.assertEqual(r["tail_timing_counts"],{0:1})
            self.assertEqual(r["rows"],9)
