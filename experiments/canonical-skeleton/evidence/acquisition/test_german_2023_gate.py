"""Fail-closed tests for the German source-only qualification guard."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import german_2023_gate as gate


class ReadTrap:
    def __init__(self):
        self.read_names = []

    def getinfo(self, name):
        return type("Entry", (), {"file_size": 7})()

    def read(self, name):
        if name.startswith(gate.PREFIX + "raw_data/"):
            raise AssertionError("human-outcome bytes accessed")
        self.read_names.append(name)
        return b"safe"


class GateTests(unittest.TestCase):
    def test_response_files_never_permitted(self):
        archive = ReadTrap()
        for name in gate.RAW_FILES:
            with self.assertRaisesRegex(ValueError, "access denied"):
                gate.source_read(archive, gate.PREFIX + "raw_data/" + name)
        self.assertEqual(archive.read_names, [])

    def test_no_unlisted_assets(self):
        archive = ReadTrap()
        for name in ("elsewhere/1-123.png", "runtime_learning_code/data/deva_stims.npy",
                     gate.PREFIX + "other.py", gate.PNG_DIR + "../raw_data/deva_answers.npy"):
            with self.assertRaises(ValueError):
                gate.source_read(archive, name)
        self.assertEqual(archive.read_names, [])

    def test_explicitly_permitted_source_only(self):
        archive = ReadTrap()
        gate.source_read(archive, gate.PREFIX + "README.txt")
        gate.source_read(archive, gate.PNG_DIR + "1-12941.png")
        self.assertEqual(len(archive.read_names), 2)

    def test_no_inferred_geometry_or_independence(self):
        valid = dict(independent_family=True, deployed_pixels=True,
                     viewing_geometry=True, frozen_exemplar_adapter=True,
                     committed_prediction=True)
        self.assertTrue(gate.candidate_source_ready(**valid))
        for key in valid:
            for unverified in (None, False, "true", 1):
                candidate = dict(valid)
                candidate[key] = unverified
                self.assertFalse(gate.candidate_source_ready(**candidate))

    def test_original_frozen_observer_and_gate_present(self):
        root = gate.ROOT
        import hashlib
        import json
        cfg = json.loads((root / "experiments/canonical-skeleton/INDEPENDENT_PRESCORE_V1.json").read_text())
        payload = (root / "experiments/canonical-skeleton/geometry_observer.py").read_bytes()
        self.assertEqual(hashlib.sha256(payload).hexdigest(),
                         cfg["source_models"]["sha256"])
        acceptance = json.loads((root / "ci/protocols/acceptance-v1.json").read_text())
        self.assertTrue(any("source-disjoint families" in item
                            for item in acceptance["gates"]["observer"]["requires"]))


if __name__ == "__main__":
    unittest.main()
