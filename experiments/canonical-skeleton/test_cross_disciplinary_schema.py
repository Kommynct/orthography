import unittest
from cross_disciplinary_schema import manifest, py_schema, allowed_landing, landing_schema, SHARES
from learned_identity_schema import csv_schema

class Schema(unittest.TestCase):
    def test_manifest(self):
        _,m=manifest()
        self.assertEqual(len(m),7)
        self.assertEqual(sum(x["extension"]==".csv" for x in m),4)
        self.assertEqual(sum(x["extension"]==".py" for x in m),3)
    def test_header_no_rows(self):
        j,_=csv_schema(b"trial,target,response\n1,SECRET,SECRET2\n")
        self.assertEqual(j["columns"],3)
        self.assertEqual(j["participant_data_rows_interpreted"],0)
        self.assertNotIn("SECRET",str(j))
    def test_static_schema(self):
        j=py_schema(b"response = df['selected_choice']\nsecret = '/home/person/private.csv'\n")
        self.assertIn("response",str(j))
        self.assertNotIn("private.csv",str(j))
        self.assertFalse(j["source_executed"])
    def test_landing_scope(self):
        for u in SHARES.values(): self.assertTrue(allowed_landing(u))
        for u in ("https://api.figshare.com/v2/articles/123",
                  "https://leicester.figshare.com/s/8d820fa0eaccf82b29f0/download",
                  "https://leicester.figshare.com.evil.example/s/8d820fa0eaccf82b29f0"):
            self.assertFalse(allowed_landing(u))
        j=landing_schema(b'<title>Public study</title><meta property="og:title" content="Study"><a href="/ndownloader/files/12345">file</a><script>{"articleId":54321}</script>')
        self.assertEqual(j["article_id_candidates"],[54321])
        self.assertEqual(j["linked_file_id_candidates"],[12345])
