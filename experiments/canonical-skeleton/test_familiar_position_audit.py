import unittest
from familiar_position_audit import pinned_design, burt, scaltritti, role_evidence


class PositionTests(unittest.TestCase):
    def test_prior_pins(self):
        _, manifest, tables = pinned_design()
        self.assertEqual(len(tables), 2)
        self.assertEqual(manifest["file_count"], 3)

    def test_burt_design_only(self):
        h = ["PID", "Trial No.", "Target", "Target position", "L1", "L2", "L3", "L4", "L5", "Response", "Acc"]
        rows = [["PRIVATE", "1", "F", "3", "B", "D", "F", "H", "L", "SECRET", "SECRET"]]
        r = burt(rows, h)
        self.assertEqual(r["position_binding_hypotheses"]["position_base_1"]["matches"], 1)
        self.assertEqual(r["position_binding_hypotheses"]["position_base_0"]["matches"], 0)
        self.assertNotIn("PRIVATE", str(r))
        self.assertNotIn("SECRET", str(r))

    def test_scaltritti_design_only(self):
        h = ["Subject", "Trial", "Running", "Sublist", "W1", "W2", "W3", "WS1", "WS2", "WS3",
             "Target_Word", "Tgt_Word_Pos", "Tgt_Letter_Pos", "Tgt_Letter", "RespDisplayLT_RESP"]
        rows = [["PRIVATE", "1", "condition", "1", "ABC", "DEF", "GHI", "CBA", "FED", "IHG",
                 "DEF", "2", "1", "D", "SECRET"]]
        r = scaltritti(rows, h)
        self.assertEqual(r["binding_hypotheses"]["W_word_base_1_letter_base_1"]["matches"], 1)
        self.assertEqual(r["binding_hypotheses"]["WS_word_base_1_letter_base_1"]["matches"], 0)
        self.assertNotIn("PRIVATE", str(r))
        self.assertNotIn("SECRET", str(r))

    def test_role_certification(self):
        self.assertFalse(role_evidence("misc.zip", "The study has logfiles.")["role_certified"])
        self.assertTrue(role_evidence("misc.zip", "<p>misc.zip contains logfiles and PsychoPy scripts.</p>")["role_certified"])
        self.assertTrue(role_evidence("log files.zip", "")["role_certified"])
        self.assertFalse(role_evidence("misc.zip", "misc.zip contains logfiles and EEG recordings.")["role_certified"])
        self.assertFalse(role_evidence("EEG logfiles.zip", "")["role_certified"])


if __name__ == "__main__":
    unittest.main()
