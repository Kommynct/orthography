import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
import numpy as np
from contour_dat_design import phase_summary, similarity_signals
from contour_learning_prescore import local_cosine, sequential_weights, score_condition, verify_frozen_design, verify_design_archive, asset_error, sha


class ContourPrescoreTest(unittest.TestCase):
    def test_explicit_similarity_abbreviation(self):
        self.assertEqual(similarity_signals("High sim condition"),["high"])
        self.assertEqual(similarity_signals("Low sim. condition"),["low"])
        self.assertEqual(similarity_signals("Condition 1"),[])
        self.assertEqual(similarity_signals("High group condition"),[])

    def test_context_weights(self):
        local=np.zeros((3,3,4),np.float32)
        local[1,0]=[1,-1,1,-1]
        local[2,1]=[1,-1,1,-1]
        w=sequential_weights(local,np.array([0,1,2]),np.array([0,0,1]))
        np.testing.assert_allclose(w[0],.25)
        self.assertGreater(w[1,0],w[1,1])
        self.assertLess(w[2,0],w[2,1])
        np.testing.assert_allclose(w.sum(axis=1),1)
        np.testing.assert_array_equal(w[:2],sequential_weights(local,np.array([0,1]),np.array([0,0])))

    def test_uniform_local_matches_adaptive_for_uniform_regions(self):
        e=np.eye(3,dtype=np.float32)
        local=local_cosine(np.repeat(e[:,None,:],16,axis=1))
        group=np.zeros((336,10),np.int32)
        group[:,2]=np.arange(336)
        group[:,4]=group[:,5]=np.arange(336)%3
        group[288:,6]=1
        group[:,7:10]=[0,1,2]
        s=score_condition(e,e,local,group)
        self.assertEqual(s.shape,(48,3,5))
        np.testing.assert_allclose(s[:,:,3],s[:,:,4],atol=1e-6)
        np.testing.assert_allclose(s[:,:,0],s[:,:,1])
        np.testing.assert_allclose(s[:,:,1],s[:,:,2])

    def test_no_other_test_exposure(self):
        e=np.eye(3,dtype=np.float32)
        local=local_cosine(np.repeat(e[:,None,:],16,axis=1))
        group=np.zeros((336,10),np.int32)
        group[:,2]=np.arange(336)
        group[:,4]=group[:,5]=np.arange(336)%3
        group[288:,6]=1
        group[:,7:10]=[0,1,2]
        a=score_condition(e,e,local,group)
        group[288,4]=2
        b=score_condition(e,e,local,group)
        np.testing.assert_array_equal(a[1:],b[1:])

    def test_frozen_design_json_round_trip(self):
        train = [(i, f"{'abc'[i % 3]}01.gif", "S") for i in range(288)]
        test = [(288 + i, f"{'abc'[i // 16]}{i % 16 + 1:02d}.gif", "T")
                for i in range(48)]
        actual = {"source_row_filename_sha256": "pinned", "structural_phase_runs": [["S", 288], ["T", 48]],
                  "phase_diagnostics": [phase_summary(train, test)]}
        expected = json.loads(json.dumps(actual))
        self.assertNotEqual(actual["phase_diagnostics"], expected["phase_diagnostics"])
        self.assertEqual(len(verify_frozen_design(actual, expected, 0)), 4)
        self.assertEqual(actual["phase_diagnostics"][0]["study_block_diagnostics"][0]
                         ["category_run_lengths_histogram"], {1: 72})
        for field in ("source_row_filename_sha256", "structural_phase_runs"):
            changed = copy.deepcopy(expected)
            changed[field] = None
            with self.assertRaisesRegex(ValueError, field):
                verify_frozen_design(actual, changed, 0)
        changed = copy.deepcopy(expected)
        changed["phase_diagnostics"][0]["study_block_diagnostics"][0]["category_run_lengths_histogram"]["1"] += 1
        with self.assertRaisesRegex(ValueError, r"file\[0\]\.phase_diagnostics\[0\]\.study_block_diagnostics\[0\]\.category_run_lengths_histogram\.1"):
            verify_frozen_design(actual, changed, 0)
        changed = copy.deepcopy(expected)
        changed["phase_diagnostics"][0]["study_block_diagnostics"][0]["category_run_lengths_histogram"]["01"] = 72
        with self.assertRaisesRegex(ValueError, "category_run_lengths_histogram"):
            verify_frozen_design(actual, changed, 0)
        changed = copy.deepcopy(expected)
        changed["phase_diagnostics"][0]["test_old_count_from_filename"] += 1
        with self.assertRaisesRegex(ValueError, "test_old_count_from_filename"):
            verify_frozen_design(actual, changed, 0)
        changed = copy.deepcopy(actual)
        changed["phase_diagnostics"][0]["study_block_diagnostics"][0]["category_run_lengths_histogram"]["1"] = 72
        with self.assertRaisesRegex(ValueError, "invalid live histogram key"):
            verify_frozen_design(changed, expected, 0)

    def test_asset_failure_reports_specific_source_without_raw_stderr(self):
        a = {"path": "LowSimilarity/d/d02.gif", "public_file_id": "s27mc"}
        e = subprocess.CalledProcessError(22, ["curl"], stderr=b"curl: (22) The requested URL returned error: 503\nsecret")
        self.assertEqual(asset_error(a,e), {"path":a["path"],"public_file_id":"s27mc",
                                           "exception":"CalledProcessError","curl_exit_code":22,"http_status":503})
        self.assertEqual(asset_error(a, subprocess.CalledProcessError(28,["curl"]))["curl_exit_code"],28)
        self.assertEqual(asset_error(a,ValueError("source hash/size"))["check"],"source hash/size")

    def test_reused_design_archive_exact_integrity(self):
        rows=np.zeros((50400,10),dtype="<i4")
        rows[:7200,6]=1
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"design.npz"
            np.savez_compressed(path,records=rows)
            stage={"file":"design.npz","sha256":sha(path.read_bytes()),"arrays":{
                "records":{"shape":[50400,10],"dtype":"<i4","sha256":sha(rows.tobytes())}}}
            np.testing.assert_array_equal(verify_design_archive(path,stage),rows)
            changed=copy.deepcopy(stage)
            changed["arrays"]["records"]["sha256"]="invalid"
            with self.assertRaisesRegex(ValueError,"design array integrity"):
                verify_design_archive(path,changed)
            path.write_bytes(path.read_bytes()+b"x")
            with self.assertRaisesRegex(ValueError,"design archive hash"):
                verify_design_archive(path,stage)
