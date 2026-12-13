import unittest
from numeral_conjunction_source import inspect,osf_url,fig_inventory,FIGSHARE

class Source(unittest.TestCase):
    def test_metadata_only(self):
        calls=[]
        def osf(url):
            calls.append(url)
            if "/children/" in url:
                return {"data":[]}
            return {"data":[{"attributes":{"kind":"file","name":"secret_subject_1.csv","size":100,"extra":{"hashes":{"sha256":"a"*64}}},"links":{"download":"https://osf.io/abcde/download/"}}]}
        def fig(url):
            calls.append(url)
            return {"id":21268509,"version":1,"files":[{"id":7,"size":500,"name":"private_reader.csv","computed_md5":"b"*32}]}
        result=inspect(osf,fig)
        self.assertEqual(result["status"],"NEW_NUMERAL_CONJUNCTION_METADATA_ONLY")
        self.assertEqual(len(calls),3)
        self.assertIn(FIGSHARE,calls)
        self.assertEqual(result["sources"]["garrett"]["file_count"],1)
        self.assertEqual(result["sources"]["karami"]["file_count"],1)
        self.assertNotIn("secret_subject",str(result))
        self.assertNotIn("private_reader",str(result))
        self.assertFalse(result["human_outcome_values_read"])
        self.assertFalse(result["protected_outcomes_read"])
        self.assertFalse(result["stimuli_downloaded"])

    def test_scope(self):
        for url in ["https://osf.io/8sgy3/download/","https://api.osf.io/v2/users/me/","https://api.osf.io.evil.test/v2/nodes/8sgy3/children/","https://api.osf.io/v2/nodes/8sgy3/children/?view_only=secret"]:
            with self.assertRaises(ValueError):
                osf_url(url)
        self.assertEqual(osf_url("https://api.osf.io/v2/nodes/8sgy3/children/"),"https://api.osf.io/v2/nodes/8sgy3/children/")

    def test_partial(self):
        def osf(url):
            raise OSError("unavailable")
        result=inspect(osf,lambda u:{"id":21268509,"files":[]})
        self.assertEqual(result["status"],"NEW_NUMERAL_CONJUNCTION_METADATA_PARTIAL")
        self.assertFalse(result["sources"]["garrett"]["complete"])
        self.assertTrue(result["sources"]["karami"]["complete"])

    def test_figshare_pins(self):
        for j in ({"id":12,"files":[]},{"id":21268509,"files":[{"id":7,"size":-1}]}):
            with self.assertRaises(ValueError):
                fig_inventory(lambda u:j)
