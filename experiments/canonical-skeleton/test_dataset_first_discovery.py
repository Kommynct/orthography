import unittest
from urllib.error import HTTPError
from dataset_first_discovery import public_record, query_host, search_url, HOSTS, ProviderStop

class DatasetFirstTests(unittest.TestCase):
    def test_endpoint(self):
        url = search_url(HOSTS[0], "variableName:target AND variableName:response", 0)
        self.assertIn("type=file", url)
        self.assertIn("variableName%3Atarget", url)
        with self.assertRaises(ValueError):
            search_url("example.com", "x", 0)

    def test_record_only_metadata(self):
        record = public_record({"type":"file","file_id":17,"name":"subject_private.csv",
            "dataset_citation":"Author, 2023, dataset, https://doi.org/10.7910/DVN/TEST.",
            "description":"participant outcome 123","size_in_bytes":14,"restricted":False},
            ["10.7910/dvn/test"])
        self.assertEqual(record["dataset_dois"], ["10.7910/dvn/test"])
        self.assertEqual(record["ledger_doi_matches"], ["10.7910/dvn/test"])
        self.assertNotIn("private", str(record))
        self.assertNotIn("outcome 123", str(record))

    def test_empty_complete(self):
        def fetch(url):
            return {"status":"OK","data":{"total_count":0,"items":[]}}
        result=query_host(HOSTS[0], [], fetch)
        self.assertTrue(result["all_noncontrol_queries_complete"])
        self.assertEqual(result["unique_file_count"], 0)

    def test_provider_stop(self):
        count=0
        def fetch(url):
            nonlocal count
            count+=1
            raise HTTPError(url,429,"rate limit",{},None)
        result=query_host(HOSTS[0],[],fetch)
        self.assertEqual(count,1)
        self.assertEqual(result["queries"][1]["status"],"not_attempted")
        self.assertFalse(result["all_noncontrol_queries_complete"])

    def test_osf_stop(self):
        count=0
        def fetch(url):
            nonlocal count
            count+=1
            raise HTTPError(url,403,"forbidden",{},None)
        guarded=ProviderStop(fetch)
        with self.assertRaises(HTTPError):
            guarded("https://api.osf.io/v2/nodes/tye24/")
        with self.assertRaises(OSError):
            guarded("https://api.osf.io/v2/nodes/e8htb/")
        self.assertEqual(count,1)

if __name__ == "__main__":
    unittest.main()
