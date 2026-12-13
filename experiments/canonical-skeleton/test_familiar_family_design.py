import hashlib
import unittest
from familiar_family_design import prior, project, versioned_manifest, WIENS_DOI, WIENS_ID
from learned_identity_schema import csv_schema


class FamiliarDesignTests(unittest.TestCase):
    def test_pins(self):
        evidence, files = prior()
        self.assertEqual(len(files), 5)
        self.assertEqual(evidence["article"]["version"], 1)

    def test_design_projection_does_not_export_values(self):
        raw = b"Subject\tTrial\tTargetWord\tResponse\tSentence\nPRIVATE\t1\tABC\tSECRET\tCONTEXT\n"
        schema, _ = csv_schema(raw)
        m = {"id": "test", "source": "scaltritti", "sha256": hashlib.sha256(raw).hexdigest(),
             "size": len(raw), "header": schema}
        report, keys = project(raw, m)
        self.assertEqual(report["distinct_subject_codes"], 1)
        self.assertEqual(report["outcome_columns_indexed"], 0)
        self.assertEqual(sum(keys.values()), 1)
        for value in ("PRIVATE", "ABC", "SECRET", "CONTEXT"):
            self.assertNotIn(value, str(report))

    def test_exact_version_and_excludes_eeg(self):
        evidence, _ = prior()
        j = dict(evidence["article"], license={"name": evidence["article"]["license"]})
        j["files"] = [{"id": 1, "name": "logfiles.zip", "size": 100, "computed_md5": "a"*32},
                      {"id": 2, "name": "EEG_logfiles.zip", "size": 100, "computed_md5": "b"*32}]
        result = versioned_manifest(evidence, lambda _: j)
        self.assertTrue(result[0]["eligible_schema_probe"])
        self.assertFalse(result[1]["eligible_schema_probe"])
        with self.assertRaises(ValueError):
            versioned_manifest(evidence, lambda _: dict(j, version=2))


if __name__ == "__main__":
    unittest.main()
