import unittest
from wyllie_design import audit, DESIGN, OUTCOME
class DesignTests(unittest.TestCase):
    def test_pair_link(self):
        a={"Subject":"x","Block":"1","Trial":"1","Target":"0","Target Position":"6","RSVP_06":"LETTER_0","RSVP_07":"LETTER_1"}
        b=dict(a,Trial="2",Target="1",RSVP_06="LETTER_1",RSVP_07="LETTER_0")
        s=audit([a,b])
        self.assertEqual(s["target_index_matches"],{"-1":2,"0":0})
        self.assertEqual(s["fixed_pair_blocks"],1)
        self.assertEqual(s["pairs"],2)
        self.assertEqual(s["missing_target_post_links"],0)
    def test_no_outcomes(self):
        self.assertFalse(DESIGN & OUTCOME)
        self.assertNotIn("Reaction Time",DESIGN)
        self.assertNotIn("Age",DESIGN)
    def test_wrong_index(self):
        a={"Subject":"x","Block":"1","Trial":"1","Target":"0","Target Position":"6","RSVP_06":"LETTER_2","RSVP_07":"LETTER_1"}
        self.assertEqual(audit([a])["missing_target_post_links"],1)
