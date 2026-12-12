import unittest
from hobj_source import audit,AUTHOR

class HOBJ(unittest.TestCase):
    def test_metadata_only(self):
        urls=[]
        def get(url):
            urls.append(url)
            if "/children/" in url:
                return {"data":[]}
            return {"data":[{"attributes":{"kind":"file","name":"human-behavior-highvar-subtasks.csv","size":1234,"extra":{"hashes":{"sha256":"a"*64}}},"links":{"download":"https://osf.io/abcde/download/"}}]}
        result=audit(get)
        self.assertEqual(result["status"],"SOURCE_METADATA_ONLY")
        self.assertTrue(result["inventory"]["complete"])
        self.assertEqual(result["inventory"]["file_count"],1)
        self.assertEqual(len(urls),4)
        self.assertTrue(all(u.startswith(("https://api.osf.io/v2/nodes/pj6wm/","https://api.osf.io/v2/nodes/vy7jn/")) for u in urls))
        self.assertTrue(result["orientation_feedback_inventory"]["complete"])
        self.assertFalse(result["human_outcome_values_read"])
        self.assertFalse(result["independent_qualified"])
    def test_binary_not_multiclass(self):
        self.assertEqual(AUTHOR["documented_tasks"],["highvar_binary","oneshot_binary"])
        self.assertFalse(AUTHOR["chosen_action_certified"])
        self.assertTrue(all(len(v)==40 for v in AUTHOR["source_blobs"].values()))
