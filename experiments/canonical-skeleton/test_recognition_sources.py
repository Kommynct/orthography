import unittest
from recognition_sources import audit_osf, audit_github
class Audit(unittest.TestCase):
    def test_osf_metadata_not_response(self):
        def get(url):
            if "/children/" in url:return {"data":[]}
            return {"data":[{"attributes":{"kind":"file","name":"secret_subject_123.csv","size":12,"extra":{"hashes":{"sha256":"abc"}}},"links":{"download":"https://osf.io/abcde/download/"}}]}
        # OSF canonical download form ends in the public ID; filenames never exported.
        r=audit_osf("abcde",get)
        self.assertTrue(r["complete"]);self.assertEqual(r["file_count"],1)
        self.assertNotIn("secret_subject",str(r));self.assertFalse(r["outcomes_read"])
    def test_github_tree_only(self):
        seen=[]
        def get(url):
            seen.append(url)
            if "/git/trees/" in url:return {"tree":[{"type":"blob","path":"subject_101.csv","sha":"a"*40,"size":10},{"type":"blob","path":"main.m","sha":"b"*40,"size":20}],"truncated":False}
            if "/commits/" in url:return {"sha":"c"*40}
            return {"default_branch":"master"}
        r=audit_github("owner/repo",get)
        self.assertEqual(len(seen),3);self.assertEqual(r["file_count"],2)
        self.assertNotIn("subject_101",str(r));self.assertEqual(r["source_paths"][0]["path"],"main.m")
        self.assertFalse(r["outcomes_read"])
