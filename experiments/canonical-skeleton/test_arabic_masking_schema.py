import unittest
from arabic_masking_schema import extension, file_hints, static_probe, verify_file, rsvp_plan, prior_inventory

class SourceSchemaTests(unittest.TestCase):
    def test_known_formats(self):
        self.assertEqual(extension("experiment.PCL"), ".pcl")
        self.assertEqual(extension("participant.secret"), "other")
        self.assertEqual(file_hints("raw Arabic trial names"), ["arabic","raw","trial"])

    def test_static_source(self):
        r = static_probe(b"response_key = 'private_subject_name'\nwrite(response_key)")
        self.assertNotIn("private_subject_name", str(r))
        self.assertEqual(r["participant_data_rows_interpreted"], 0)
        self.assertFalse(r["code_executed"])
        with self.assertRaises(ValueError):
            static_probe(b"\0abc")

    def test_exact_pin(self):
        m = {"size": 7, "sha256": "a"*64}
        self.assertEqual(verify_file(m, m), m)
        with self.assertRaises(ValueError):
            verify_file(m, {"size": 8, "sha256": "a"*64})

    def test_role_allowlist(self):
        a = {"format":".pcl", "filename_hints":["experiment"]}
        b = {"format":".r", "filename_hints":["analysis"]}
        c = {"format":".csv", "filename_hints":["trial"]}
        d = {"format":".mat", "filename_hints":["data"]}
        r = rsvp_plan({"rg9hs":a, "baim7":b, "yptmq":c, "gmyxf":d, "unlisted":a})
        self.assertEqual(r, [(a,"static_source"),(b,"static_source"),(c,"csv_header")])
        self.assertEqual(rsvp_plan({"rg9hs":d}), [])

    def test_exposure_guard(self):
        p = {"nodes":[{"id":"test1", "inventory":{"outcomes_read":True,"files":[]}}]}
        with self.assertRaises(ValueError):
            prior_inventory(p,"test1")

if __name__ == "__main__":
    unittest.main()
