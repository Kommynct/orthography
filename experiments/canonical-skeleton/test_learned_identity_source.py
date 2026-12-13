import unittest
from urllib.parse import urlsplit, parse_qs
from learned_identity_source import metadata_url, inspect, SOURCES

class Metadata(unittest.TestCase):
    def test_scope(self):
        share=SOURCES["jacoby"][2]
        url="https://api.osf.io/v2/nodes/gt724/files/osfstorage/?page%5Bsize%5D=100"
        out=metadata_url(url,share)
        self.assertEqual(metadata_url(out,share),out)
        self.assertEqual(parse_qs(urlsplit(out).query)["view_only"],parse_qs(urlsplit(share).query)["view_only"])
        self.assertNotIn("view_only",metadata_url(url,SOURCES["diel"][2]))
        for bad in ("https://osf.io/gt724/download/", "https://api.osf.io/v2/nodes/gt724/", "https://api.osf.io/v2/users/me/", url+"&view_only=other", "https://api.osf.io.evil.test/v2/nodes/gt724/children/"):
            with self.assertRaises(ValueError):
                metadata_url(bad,share)

    def test_inventory_no_payload(self):
        seen=[]
        def fetch(url):
            seen.append(url)
            if "/children/" in url:
                return {"data":[]}
            return {"data":[{"attributes":{"kind":"file","name":"private_subject_123.csv","size":42,"extra":{"hashes":{"sha256":"a"*64}}},"links":{"download":"https://osf.io/abcde/download/"}}]}
        out=inspect(fetch)
        self.assertEqual(len(seen),4)
        self.assertEqual(out["status"],"LEARNED_IDENTITY_METADATA_ONLY")
        self.assertEqual(out["sources"]["jacoby"]["inventory"]["file_count"],1)
        self.assertEqual(out["sources"]["diel"]["inventory"]["file_count"],1)
        self.assertNotIn("private_subject",str(out))
        self.assertFalse(out["human_outcome_values_read"])
        self.assertFalse(out["protected_outcomes_read"])
        self.assertFalse(out["stimuli_downloaded"])
        self.assertFalse(out["independent_qualified"])

    def test_incomplete(self):
        def fetch(url):
            if "gt724" in url:
                raise OSError("unavailable")
            return {"data":[]}
        out=inspect(fetch)
        self.assertEqual(out["status"],"LEARNED_IDENTITY_METADATA_PARTIAL")
        self.assertFalse(out["sources"]["jacoby"]["inventory"]["complete"])
        self.assertTrue(out["sources"]["diel"]["inventory"]["complete"])
