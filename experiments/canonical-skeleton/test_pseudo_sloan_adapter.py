"""Synthetic-only tests for source-specific ROAR-MEP six-way response export."""
import unittest

import pseudo_sloan_adapter as adapter


def fixture():
    return {
        "task":"test_response",
        "isPseudoSloan":True, "isGeneric":False,
        "stimulusString":"HDK+PFG", "choicesString":"KDPFGH",
        "cueLocationIdx":4, "correctResponse":"P",
        "correctResponseIdx":2, "response":4,
        "correct":False, "trial_index":12,
        "pid":"TEST-SCHOOL-CHILD-ID-MUST-NOT-SURVIVE"
    }


class PseudoSloanAdapterTests(unittest.TestCase):
    def test_directed_six_way_wrong_identity_without_raw_child_identifier(self):
        row=adapter.decode_trial(fixture(),"deidentified-reader-5")
        self.assertEqual(row["target"],"P")
        self.assertEqual(row["chosen"],"G")
        self.assertTrue(row["actual_wrong_identity"])
        self.assertEqual(row["offered"],list("KDPFGH"))
        self.assertEqual(row["source_svg"]["G"],
                         "src/assets/svg/latinSmallG.svg")
        self.assertNotIn("pid",row)
        self.assertNotIn("TEST-SCHOOL",str(row))
        self.assertFalse(row["human_validated"])

    def test_correct_traces_true_identity_and_csv_fields(self):
        rec=fixture()
        rec.update({"response":"2","correct":"true",
                    "correctResponseIdx":"2","cueLocationIdx":"4",
                    "trial_index":"12","isPseudoSloan":"true",
                    "isGeneric":"false"})
        row=adapter.decode_trial(rec,"anonymous")
        self.assertEqual(row["chosen"],"P")
        self.assertFalse(row["actual_wrong_identity"])

    def test_cannot_reinterpret_latin_or_generic_dot_trials(self):
        row=fixture()
        row["isPseudoSloan"]=False
        with self.assertRaisesRegex(ValueError,"Latin task"):
            adapter.decode_trial(row,"r")
        row=fixture()
        row["isGeneric"]=True
        with self.assertRaisesRegex(ValueError,"generic-dot"):
            adapter.decode_trial(row,"r")
        row=fixture()
        row["task"]="practice_response"
        with self.assertRaisesRegex(ValueError,"practice"):
            adapter.decode_trial(row,"r")

    def test_refuse_unverified_option_order_and_missing_answers(self):
        row=fixture()
        row["choicesString"]="KDPFHG"
        with self.assertRaisesRegex(ValueError,"inventory"):
            adapter.decode_trial(row,"r")
        row=fixture()
        row["response"]=None
        with self.assertRaisesRegex(ValueError,"must be integer"):
            adapter.decode_trial(row,"r")
        row=fixture()
        row["response"]=6
        with self.assertRaisesRegex(ValueError,"not among offered"):
            adapter.decode_trial(row,"r")

    def test_reject_inconsistent_geometry_or_derived_correctness(self):
        row=fixture()
        row["correctResponse"]="H"
        with self.assertRaisesRegex(ValueError,"cue and target"):
            adapter.decode_trial(row,"r")
        row=fixture()
        row["correct"]=True
        with self.assertRaisesRegex(ValueError,"correctness conflicts"):
            adapter.decode_trial(row,"r")
        row=fixture()
        row["stimulusString"]="HDK+PPG"
        with self.assertRaisesRegex(ValueError,"geometry"):
            adapter.decode_trial(row,"r")

    def test_duplicate_response_and_raw_identity_do_not_qualify(self):
        row=fixture()
        with self.assertRaisesRegex(ValueError,"duplicate trial_index"):
            adapter.decode_reader_trials([row,row],"r")
        with self.assertRaisesRegex(ValueError,"no trial responses"):
            adapter.decode_reader_trials([],"r")
        with self.assertRaisesRegex(ValueError,"reader_token"):
            adapter.decode_trial(row,"")

    def test_source_revision_is_pinned_and_all_glyph_ids_available(self):
        self.assertEqual(len(adapter.SOURCE_REVISION),40)
        self.assertEqual(len(adapter.CHOICES),6)
        self.assertEqual(set(adapter.CHOICES),{"K","D","P","F","G","H"})
        self.assertTrue(adapter.SOURCE_REPOSITORY.endswith("/roar-mep"))


if __name__ == "__main__":
    unittest.main()
