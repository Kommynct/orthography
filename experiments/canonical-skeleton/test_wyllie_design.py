import unittest
from wyllie_design import audit, DESIGN, OUTCOME
class DesignTests(unittest.TestCase):
    def test_pair_link(self):
        a={"Subject":"x","Block":"1","Trial":"1","Target":"A","Target Position":"6","RSVP_06":"A","RSVP_07":"B"}
        b=dict(a,Trial="2",Target="B",RSVP_06="B",RSVP_07="A")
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
        a={"Subject":"x","Block":"1","Trial":"1","Target":"A","Target Position":"6","RSVP_06":"C","RSVP_07":"B"}
        self.assertEqual(audit([a])["missing_target_post_links"],1)
