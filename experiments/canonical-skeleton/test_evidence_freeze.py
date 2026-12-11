"""Synthetic freeze and replay safety checks; no participant data or reserves."""
import copy
import unittest

import evidence_freeze as ef


def fixtures():
    dev_source="3"*64
    options={"F0":["F0/0","F0/1","F0/2"],
             "F1":["F1/0","F1/1","F1/2"]}
    trials=[]
    responses=[]
    for family,packet,reader,root in (
            ("F0","P0","reader0","4"*64),
            ("F1","P1","reader1","5"*64)):
        for index,target in enumerate(options[family]):
            scores={key:(.7 if key==target else
                         .2 if key==options[family][(index+1)%3] else .1)
                    for key in options[family]}
            trials.append({
                "packet_id":packet,"trial_id":f"trial{index}",
                "family":family,"source_root_sha256":root,
                "stimulus_sha256":f"{20+len(trials):064x}",
                "target":target,"options":options[family],
                "predicted":scores,"non_identity_choices":[]})
            chosen=(options[family][(index+1)%3] if index==0 else target)
            responses.append({"packet_id":packet,"trial_id":f"trial{index}",
                              "reader":reader,"chosen":chosen})
    plan={"observer_sha256":"1"*64,"protocol_sha256":"2"*64,
          "development_source_roots":[dev_source],"trials":trials}
    dev=[{"family":"training","reader":"training-reader",
          "target":"dev/a","chosen":"dev/a",
          "predicted":{"dev/a":.7,"dev/b":.2,"dev/c":.1}}]
    return plan,responses,dev


class EvidenceFreezeTests(unittest.TestCase):
    def test_correct_freeze_replays_identically(self):
        plan,responses,dev=fixtures()
        manifest=ef.freeze_plan(plan)
        self.assertEqual(len(manifest["plan_sha256"]),64)
        self.assertEqual(ef.verify_freeze(manifest),plan)
        first=ef.score_complete_packet(manifest,responses,dev,top_k=1)
        second=ef.score_complete_packet(
            copy.deepcopy(manifest),list(reversed(responses)),dev,top_k=1)
        self.assertEqual(first,second)
        self.assertEqual(first["wrong_choices"],2)
        self.assertEqual(first["trials"],6)
        self.assertEqual(first["complete_frozen_trials"],6)
        self.assertEqual(first["packet_count"],2)
        self.assertEqual(first["source_root_count"],2)
        self.assertFalse(first["human_validated"])
        self.assertEqual(first["status"],"diagnostic_only")

    def test_prediction_changes_after_freeze_fail(self):
        plan,_,_=fixtures()
        manifest=ef.freeze_plan(plan)
        corrupted=copy.deepcopy(manifest)
        corrupted["plan"]["trials"][0]["predicted"]["F0/0"]-=.1
        with self.assertRaisesRegex(ValueError,"predictions or geometry"):
            ef.verify_freeze(corrupted)
        corrupted=copy.deepcopy(manifest)
        corrupted["plan"]["trials"][0]["stimulus_sha256"]="f"*64
        with self.assertRaisesRegex(ValueError,"predictions or geometry"):
            ef.verify_freeze(corrupted)

    def test_rejects_trial_containing_postoutcome_response(self):
        plan,_,_=fixtures()
        plan["trials"][0]["chosen"]="F0/1"
        with self.assertRaisesRegex(ValueError,"exact prescore fields"):
            ef.freeze_plan(plan)

    def test_dev_reuse_or_crossfamily_lineage_rejected(self):
        plan,_,_=fixtures()
        plan["trials"][0]["source_root_sha256"]=plan["development_source_roots"][0]
        with self.assertRaisesRegex(ValueError,"reuses development source"):
            ef.freeze_plan(plan)
        plan,_,_=fixtures()
        for record in plan["trials"]:
            if record["family"]=="F1":
                record["source_root_sha256"]="4"*64
        with self.assertRaisesRegex(ValueError,"share source root"):
            ef.freeze_plan(plan)
        plan,_,_=fixtures()
        plan["trials"][3]["stimulus_sha256"]=plan["trials"][0]["stimulus_sha256"]
        with self.assertRaisesRegex(ValueError,"same rendered stimulus"):
            ef.freeze_plan(plan)

    def test_partial_packet_is_not_scored(self):
        plan,responses,dev=fixtures()
        manifest=ef.freeze_plan(plan)
        with self.assertRaisesRegex(ValueError,"incomplete frozen packet"):
            ef.score_complete_packet(manifest,responses[:-1],dev)
        with self.assertRaisesRegex(ValueError,"duplicate response"):
            ef.score_complete_packet(manifest,responses+[responses[0]],dev)

    def test_response_cannot_change_frozen_options(self):
        plan,responses,dev=fixtures()
        manifest=ef.freeze_plan(plan)
        injected=copy.deepcopy(responses)
        injected[0]["predicted"]={"F0/0":1.0}
        with self.assertRaisesRegex(ValueError,"cannot include forecast"):
            ef.score_complete_packet(manifest,injected,dev)
        incorrect=copy.deepcopy(responses)
        incorrect[0]["chosen"]="unoffered"
        with self.assertRaisesRegex(ValueError,"was not offered"):
            ef.score_complete_packet(manifest,incorrect,dev)

    def test_packet_has_one_reader_and_reader_one_packet(self):
        plan,responses,dev=fixtures()
        manifest=ef.freeze_plan(plan)
        inconsistent=copy.deepcopy(responses)
        inconsistent[1]["reader"]="imposter"
        with self.assertRaisesRegex(ValueError,"multiple readers"):
            ef.score_complete_packet(manifest,inconsistent,dev)
        repeated=copy.deepcopy(responses)
        for response in repeated:
            response["reader"]="same-reader"
        with self.assertRaisesRegex(ValueError,"same reader"):
            ef.score_complete_packet(manifest,repeated,dev)


if __name__=="__main__":
    unittest.main()
