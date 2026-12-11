"""Verify failure and rejection results remain inspectable without an optimizer run."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cloud_runner
import engine


class CloudEvidence(unittest.TestCase):
    def request(self):
        return {"schema":1,"state":"requested","kind":"optimize","id":"test-rejected",
                "source_commit":"1"*40,"seed":7,"target":None,
                "max_evals":1,"max_changes":1,"resume_from":None}

    def verify(self, outcome, error=None):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/"out"
            request=self.request()
            # This fixture deliberately does not invoke the proposal engine.
            def fake_run(*args):
                if error is not None:
                    raise error
                (args[-1]/"report.json").write_text(json.dumps(outcome))
                return outcome
            with (mock.patch.object(cloud_runner.cloud_request,"parse_request",
                                    return_value=request),
                  mock.patch.object(cloud_runner,"git",return_value="f"*40),
                  mock.patch.object(cloud_runner.engine,"run",side_effect=fake_run)):
                code=cloud_runner.main(["--out",str(output)])
            summary=json.loads((output/"summary.json").read_text())
            manifest=json.loads((output/"manifest.json").read_text())
            self.assertEqual(summary["status"],"engine_error" if error else "no_improvement")
            self.assertEqual(summary["accepted_changes"],0)
            self.assertTrue((output/"candidate.svg").is_file())
            self.assertTrue((output/"chart.png").is_file())
            for name in ("canonical_skeletons.png",
                         "canonical_focus_before.png",
                         "canonical_focus_after.png",
                         "u_skeleton_stages.png","skeleton_diagnostics.json",
                         "q_skeleton_stages.png","junction_diagnostics.json"):
                self.assertTrue((output/name).is_file(), name)
            from PIL import Image
            self.assertEqual(Image.open(output/"canonical_skeletons.png").size,
                             (1548,792))
            self.assertEqual(Image.open(output/"canonical_focus_before.png").size,
                             (930,390))
            self.assertEqual(Image.open(output/"u_skeleton_stages.png").size,
                             (540,558))
            self.assertEqual(Image.open(output/"q_skeleton_stages.png").size,
                             (540,558))
            qtrace=json.loads((output/"junction_diagnostics.json").read_text())
            self.assertEqual(qtrace["summary"]["glyph"],"q")
            self.assertEqual(len(qtrace["model_traces"]),3)
            diagnostics=json.loads((output/"skeleton_diagnostics.json").read_text())
            self.assertEqual(diagnostics["glyph"],"u")
            self.assertTrue(all(diagnostics["pre_post_topology_equal"]))
            self.assertEqual((output/"canonical_focus_before.png").read_bytes(),
                             (output/"canonical_focus_after.png").read_bytes())
            self.assertEqual(len(json.loads((output/"all_pairs.json").read_text())["composite"]),630)
            self.assertEqual(summary["status"],manifest["status"])
            self.assertFalse(manifest["human_validated"])
            self.assertTrue((output/"report.json").is_file())
            self.assertEqual(len(manifest["outputs_sha256"]),len([p for p in output.iterdir() if p.is_file()])-1)
            return code,summary

    def test_fatal_geometry_produces_evidence(self):
        code,summary=self.verify(None,engine.InvalidGeometry("fixture geometry failure"))
        self.assertEqual(code,2)
        self.assertIn("fixture geometry failure",summary["failures"][0]["reason"])


    def test_no_improvement_preserves_rejection_and_nonzero_exit(self):
        result={"status":"no_improvement","human_validated":False,
                "accepted_steps":[],"attempts":[{"trial":0,"outcome":"rejected",
                                                 "reason":"fixture global regression"}]}
        code,summary=self.verify(result)
        self.assertEqual(code,3)
        self.assertEqual(summary["failures"][0]["reason"],"fixture global regression")
