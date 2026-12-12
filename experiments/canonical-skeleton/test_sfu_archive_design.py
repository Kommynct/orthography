import io,tempfile,unittest,zipfile
from pathlib import Path
from sfu_archive_design import archive_index,trial_design,gaze_design

class AuditTests(unittest.TestCase):
    def test_inventory_does_not_open_payload(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("sato4/triallvl.mat",b"not a matrix")
            z.writestr("subject123/anything.csv",b"Response\nprivate")
            z.writestr("../bad.png",b"not an image")
        with zipfile.ZipFile(b) as z:r=archive_index(z)
        self.assertEqual(r["members_opened"],0)
        self.assertEqual(r["known_members"][0]["parent_labels"],["sato4"])
        self.assertEqual(r["unsafe_paths"],1)
        self.assertNotIn("subject123",str(r))
    def test_design_ignores_outcomes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"d.csv"
            p.write_text("Subject,TrialID,Feature1Value,Feature2Value,Feature3Value,CorrectResponse,FeedbackRT,Response\n"+
                         "\n".join(f"reader,{t},0,1,0,A,1000,unparsed" for t in range(1,145))+"\n")
            a=trial_design(p)
            self.assertEqual(a["complete_first_144_groups"],1)
            self.assertEqual(a["complete144_category_counts"],{"A":144})
            self.assertNotIn("reader",str(a).replace("reader_",""))
            self.assertNotIn("unparsed",str(a))
    def test_gaze_collapses_fixations(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"g.csv"
            p.write_text("ExperimentName,Subject,Trial,TrialPhase,CorrectCategory,SubjectResponse,Duration\nsato4,x,1,2,A,no,anything\nsato4,x,1,4,A,no,anything\n")
            a=gaze_design(p)["sato4"]
            self.assertEqual(a["fixation_rows"],2)
            self.assertEqual(a["distinct_reader_trial_keys"],1)
            self.assertEqual(a["trial_phase_pattern_counts"],{"2,4":1})
