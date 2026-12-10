"""Dependency-free negative tests for explicit cloud run gating."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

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


if __name__=="__main__":
    unittest.main()
