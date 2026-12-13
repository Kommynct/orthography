import unittest
from recognition_task_provenance import manifest,inspect,BASE

class ProvenanceTest(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(len(manifest()),8)
    def test_pinned_metadata_only(self):
        calls=[]
        old=manifest()
        def fetch(url):
            calls.append(url)
            if url==BASE:return {"data":{"id":"6ej8g","attributes":{"public":True,"title":"Test","description":"Partial report"},"relationships":{}}}
            self.assertEqual(url,BASE+"files/osfstorage/?page[size]=100")
            return {"data":[{"attributes":{"name":"PartialReport.csv","size":x["size"],"extra":{"hashes":{"sha256":x["sha256"]}}},"links":{"download":"https://osf.io/download/"+i+"/"}} for i,x in old.items()],"links":{"next":None}}
        j=inspect(fetch)
        self.assertEqual(len(calls),2)
        self.assertTrue(all(x["task_hints"]==["partial","report"] for x in j["files"]))
        self.assertFalse(j["human_outcome_values_read"])
