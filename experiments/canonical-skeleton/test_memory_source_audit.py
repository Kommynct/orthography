import tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
from memory_source_audit import ROOTS, main

class SourceAuditTest(unittest.TestCase):
    def test_fixed_public_roots(self):
        self.assertEqual(len(ROOTS), 7)
        self.assertEqual(len(set(ROOTS.values())), 7)
        self.assertTrue(all(len(v)==5 and v.isalnum() for v in ROOTS.values()))
    def test_metadata_only(self):
        with tempfile.TemporaryDirectory() as d, patch("memory_source_audit.audit_osf", return_value={"outcomes_read":False}) as osf, patch("memory_source_audit.audit_github", side_effect=OSError):
            p=Path(d)/"result.json"
            main(p)
            j=json.loads(p.read_text())
            self.assertEqual(osf.call_count,7)
            self.assertFalse(j["human_outcomes_read"])
            self.assertFalse(j["protected_outcomes_read"])
            self.assertFalse(j["independent_qualified"])
            self.assertEqual(j["vinci_code"]["exception"],"OSError")
