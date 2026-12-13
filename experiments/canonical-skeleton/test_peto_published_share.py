import unittest
from urllib.parse import urlsplit, parse_qs
from peto_published_share import share_url, inspect, PUBLISHED_SHARE

class PublishedShare(unittest.TestCase):
    def test_scope(self):
        u="https://api.osf.io/v2/nodes/kb9qc/files/osfstorage/?page%5Bsize%5D=100"
        out=share_url(u)
        self.assertEqual(share_url(out),out)
        self.assertEqual(parse_qs(urlsplit(out).query)["view_only"],parse_qs(urlsplit(PUBLISHED_SHARE).query)["view_only"])
        for bad in ("https://osf.io/kb9qc/download/", "https://api.osf.io/v2/nodes/kb9qc/",
                    "https://api.osf.io/v2/users/me/",u+"&view_only=other",
                    "https://api.osf.io.evil.test/v2/nodes/kb9qc/children/"):
            with self.assertRaises(ValueError):
                share_url(bad)

    def test_inventory_never_downloads(self):
        called=[]
        def fetch(url):
            called.append(url)
            if "/children/" in url:
                return {"data":[]}
            return {"data":[{"attributes":{"kind":"file","name":"practice.csv","size":123,"extra":{"hashes":{"sha256":"a"*64}}},
                             "links":{"download":"https://osf.io/abc12/download/"}}]}
        out=inspect(fetch)
        self.assertEqual(out["status"],"PUBLISHED_SHARE_METADATA_ONLY")
        self.assertEqual(out["inventory"]["file_count"],1)
        self.assertEqual(len(called),2)
        self.assertFalse(out["human_outcome_values_read"])
        self.assertFalse(out["protected_outcomes_read"])
        self.assertNotIn("practice.csv",str(out))
