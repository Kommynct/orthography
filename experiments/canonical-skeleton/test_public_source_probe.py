"""Safe metadata-only source probe tests; never contact OSF during unit suite."""
import unittest
import urllib.error

import public_source_probe as probe


class SourceProbeTests(unittest.TestCase):
    def test_bounded_inventory_reads_only_names_and_sizes(self):
        called=[]
        def fake(url):
            called.append(url)
            if url.endswith("/files/"):
                return {"data":[{"attributes":{"name":"osfstorage","kind":"folder","size":None},
                                 "relationships":{"files":{"links":{"related":
                                   url+"osfstorage/"}}}}],
                        "links":{"next":None}}
            if url.endswith("/osfstorage/"):
                return {"data":[{"attributes":{"name":"trials.csv","kind":"file","size":12415},
                                 "links":{"download":"https://files.osf.io/must-not-fetch"}},
                                {"attributes":{"name":"PSE.csv","kind":"file","size":1000}}],
                        "links":{"next":None}}
            raise AssertionError(url)
        result=probe.inventory(getter=fake)
        self.assertEqual(result["status"],"metadata_listed")
        self.assertEqual(result["requests"],2)
        self.assertEqual(len(result["entries"]),3)
        self.assertFalse(result["source_data_downloaded"])
        self.assertFalse(result["human_outcomes_examined"])
        self.assertTrue(result["not_research_qualification"])
        self.assertTrue(all(x.startswith("https://api.osf.io/") for x in called))

    def test_metadata_failure_is_explicit_not_empty_dataset(self):
        def offline(url):
            raise OSError("no DNS")
        result=probe.inventory(getter=offline)
        self.assertEqual(result["status"],"metadata_unavailable")
        self.assertEqual(result["requests"],2)
        self.assertEqual(len(result["failures"]),2)
        self.assertFalse(result["source_data_downloaded"])

    def test_unapproved_urls_and_unbounded_limits_rejected(self):
        for url in ("http://api.osf.io/v2/nodes/85h6e/files/",
                    "https://files.osf.io/v2/nodes/85h6e/files/",
                    "https://api.osf.io/v2/nodes/OTHER/files/"):
            with self.assertRaisesRegex(ValueError,"unapproved"):
                probe._fetch_json(url)
        with self.assertRaisesRegex(ValueError,"bounded metadata limits"):
            probe.inventory(max_requests=1000)

    def test_file_count_never_exceeds_metadata_cap(self):
        def fake(url):
            return {"data":[{"attributes":{"name":f"file{i}","kind":"file",
                                           "size":i}} for i in range(30)],
                    "links":{"next":None}}
        result=probe.inventory(getter=fake,max_entries=5)
        self.assertEqual(len(result["entries"]),5)
        self.assertTrue(result["truncated"])


if __name__=="__main__":
    unittest.main()
