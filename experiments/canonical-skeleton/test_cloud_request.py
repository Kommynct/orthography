"""Dependency-free negative tests for explicit cloud run gating."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cloud_request as request


def active(**changes: object) -> dict:
    data={"schema":1,"state":"requested","kind":"smoke","id":"smoke-01",
          "source_commit":"0"*40,"seed":0,"target":None,
          "max_evals":0,"max_changes":0,"resume_from":None}
    data.update(changes)
    return data


class RequestValidation(unittest.TestCase):
    def parse(self, document: object) -> dict:
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"run-request.json"
            path.write_text(json.dumps(document),encoding="utf-8")
            return request.parse_request(path)

    def test_inert_idle(self):
        self.assertEqual(self.parse({"schema":1,"state":"idle"})["state"],"idle")

    def test_valid_smoke(self):
        self.assertEqual(self.parse(active())["kind"],"smoke")

    def test_valid_bounded_optimize(self):
        d=active(kind="optimize",max_evals=8,max_changes=2,target="w")
        self.assertEqual(self.parse(d)["target"],"w")

    def test_valid_auto_target(self):
        d=active(kind="optimize",max_evals=8,max_changes=1,target=None)
        self.assertIsNone(self.parse(d)["target"])

    def test_unknown_field_rejected(self):
        with self.assertRaises(ValueError):
            self.parse(active(hidden="yes"))

    def test_boolean_work_controls_rejected(self):
        with self.assertRaises(ValueError):
            self.parse(active(max_evals=True))

    def test_nonzero_smoke_rejected(self):
        with self.assertRaises(ValueError):
            self.parse(active(max_evals=1))

    def test_unbounded_optimize_rejected(self):
        with self.assertRaises(ValueError):
            self.parse(active(kind="optimize",max_evals=9,max_changes=1))

    def test_no_invalid_resume_id(self):
        with self.assertRaises(ValueError):
            self.parse(active(resume_from="../main"))

    def test_no_unrecognized_state(self):
        with self.assertRaises(ValueError):
            self.parse(active(state="start"))

    def test_source_commit_must_be_full_sha(self):
        with self.assertRaises(ValueError):
            self.parse(active(source_commit="main"))

    def test_idle_extra_field_rejected(self):
        with self.assertRaises(ValueError):
            self.parse({"schema":1,"state":"idle","kind":"smoke"})

    def test_locked_target_rejected(self):
        with self.assertRaises(ValueError):
            self.parse(active(kind="optimize",max_evals=2,max_changes=1,target="3"))

    def test_self_resume_rejected(self):
        with self.assertRaises(ValueError):
            self.parse(active(kind="optimize",max_evals=2,max_changes=1,resume_from="smoke-01"))


class CommitValidation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.runs=Path(self.tmp.name)
        self.patcher=mock.patch.object(request,"RUNS",self.runs)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.data=active()

    def check(self,parent="0"*40,changed=request.RELATIVE_REQUEST,branch=request.BRANCH):
        def fake_git(args,**kwargs):
            if args[1]=="rev-parse":
                return parent+"\n"
            if args[1]=="diff-tree":
                return changed+"\n"
            raise AssertionError(args)
        with mock.patch.object(request.subprocess,"check_output",side_effect=fake_git):
            request.check_commit(self.data,branch)

    def test_exact_source_and_request_only(self):
        self.check()

    def test_wrong_branch_fails(self):
        with self.assertRaisesRegex(ValueError,"wrong branch"):
            self.check(branch="main")

    def test_stale_parent_fails(self):
        with self.assertRaisesRegex(ValueError,"source_commit"):
            self.check(parent="1"*40)

    def test_unrelated_code_file_fails(self):
        with self.assertRaisesRegex(ValueError,"sole change"):
            self.check(changed=request.RELATIVE_REQUEST+"\nexperiments/canonical-skeleton/engine.py")

    def test_duplicate_published_id_fails(self):
        (self.runs/self.data["id"]).mkdir()
        with self.assertRaisesRegex(ValueError,"already published"):
            self.check()

    def test_missing_resume_candidate_fails(self):
        self.data["resume_from"]="prior-id"
        with self.assertRaisesRegex(ValueError,"prior candidate SVG"):
            self.check()

    def test_resume_candidate_allowed_only_if_present(self):
        self.data["resume_from"]="prior-id"
        folder=self.runs/"prior-id"
        folder.mkdir()
        (folder/"candidate.svg").write_text("<svg/>")
        self.check()



if __name__=="__main__":
    unittest.main()
