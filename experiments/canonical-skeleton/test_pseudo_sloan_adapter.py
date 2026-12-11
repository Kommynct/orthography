"""Synthetic-only tests for source-specific ROAR-MEP six-way response export."""
import unittest

import pseudo_sloan_adapter as adapter


def fixture():
    return {
        "task":"test_response",
        "isPseudoSloan":True, "isGeneric":False,
        "stimulusString":"FG+PK", "choicesString":"KDPFGH",
        "cueLocationIdx":3, "correctResponse":"P",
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
                    "correctResponseIdx":"2","cueLocationIdx":"3",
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
        row["stimulusString"]="FG+PP"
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

    def test_unloaded_six_character_template_is_not_admitted(self):
        record=fixture()
        record["stimulusString"]="HDK+PFG"
        record["cueLocationIdx"]=4
        with self.assertRaisesRegex(ValueError,"geometry"):
            adapter.decode_trial(record,"reader")
        self.assertEqual(adapter.LOADED_LENGTHS,(2,4))

    def test_default_session_respects_conditional_four_element_gate(self):
        design=adapter.pinned_default_design()
        self.assertEqual(len(design),40)
        self.assertEqual(design[0]["stimulus_string"],"H+F")
        self.assertEqual(design[0]["target"],"F")

        def make_row(i,correct):
            expected=design[i]
            correct_index=adapter.CHOICES.index(expected["target"])
            record=fixture()
            record.update({
                "trial_index":i*7,
                "stimulusString":expected["stimulus_string"],
                "cueLocationIdx":expected["cue_index"],
                "correctResponse":expected["target"],
                "correctResponseIdx":correct_index,
                "response":correct_index if correct else (correct_index+1)%6,
                "correct":correct})
            return record

        below=[make_row(i,i<4) for i in range(24)]
        audit=adapter.audit_default_session(below,"r1")
        self.assertEqual(audit["easy_trials"],24)
        self.assertEqual(audit["easy_correct"],4)
        self.assertEqual(audit["conditional_trials"],0)
        self.assertEqual(audit["completed_test_trials"],24)
        self.assertFalse(audit["deployed_version_verified"])
        self.assertFalse(audit["human_validated"])

        at_gate=[make_row(i,i<5) for i in range(24)]
        with self.assertRaisesRegex(ValueError,"conditional-stage"):
            adapter.audit_default_session(at_gate,"r1")
        complete=at_gate+[make_row(i,False) for i in range(24,40)]
        audit=adapter.audit_default_session(complete,"r2")
        self.assertEqual(audit["easy_correct"],5)
        self.assertEqual(audit["conditional_trials"],16)
        self.assertEqual(audit["completed_test_trials"],40)
        self.assertTrue(audit["verified_against_published_stage_counts"])
        self.assertTrue(audit["matched_trial_rows_to_source_csv"])

        altered=[dict(row) for row in complete]
        altered[0]["stimulusString"]="F+H"
        altered[0]["cueLocationIdx"]=0
        with self.assertRaisesRegex(ValueError,"pinned published CSV"):
            adapter.audit_default_session(altered,"r2")
        with self.assertRaisesRegex(ValueError,"conditional-stage"):
            adapter.audit_default_session(
                below+[make_row(24,False)],"r1")
        with self.assertRaisesRegex(ValueError,"easy-stage"):
            adapter.audit_default_session(below[:-1],"r1")
        premature=[dict(row) for row in complete]
        premature[24]["trial_index"]=19*7+1
        with self.assertRaisesRegex(ValueError,"precede easy"):
            adapter.audit_default_session(premature,"r2")

    def test_source_revision_is_pinned_and_all_glyph_ids_available(self):
        self.assertEqual(len(adapter.SOURCE_REVISION),40)
        self.assertEqual(len(adapter.CHOICES),6)
        self.assertEqual(set(adapter.CHOICES),{"K","D","P","F","G","H"})
        self.assertTrue(adapter.SOURCE_REPOSITORY.endswith("/roar-mep"))


if __name__ == "__main__":
    unittest.main()
