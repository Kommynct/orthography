import unittest
from urllib.parse import urlsplit,parse_qs
from public_recognition_discovery import (requests,request_url,query_one,datacite_record,
    osf_record,annotate,safe_url,PAGE_SIZE,MAX_PAGES,head_probe)

class Discovery(unittest.TestCase):
    def test_scope_and_languages(self):
        q=list(requests())
        self.assertTrue(any("汉字" in x[2] for x in q))
        self.assertTrue(any("한글" in x[2] for x in q))
        self.assertTrue(any("文字" in x[2] for x in q))
        self.assertLessEqual(len(q)*MAX_PAGES,150)
        for p,_,v in q:
            u=urlsplit(request_url(p,v,1))
            self.assertIn(u.netloc,{"api.datacite.org","api.osf.io"})
            self.assertNotIn("download",u.path)
            self.assertNotIn("view_only",u.query)
        with self.assertRaises(ValueError): request_url("osf","anything",1)
        with self.assertRaises(ValueError): head_probe("https://example.org/")
    def test_metadata_only(self):
        x=datacite_record({"id":"10.1000/abc","attributes":{"titles":[{"title":"Novel letter identification"}],
            "url":"https://osf.io/abcde/?view_only=PRIVATE","descriptions":[{"description":"SECRET"}],
            "relatedIdentifiers":[{"relatedIdentifierType":"DOI","relatedIdentifier":"10.1000/other","relationType":"IsSupplementTo"}]}})
        self.assertNotIn("SECRET",str(x))
        self.assertNotIn("PRIVATE",str(x))
        self.assertEqual(x["url"],"https://osf.io/abcde/")
        self.assertTrue(annotate(x,"previous 10.1000/other")["ledger_matches"])
        self.assertIsNone(osf_record({"id":"abcde","attributes":{"title":"Private","public":False}}))
        r=osf_record({"id":"abcde","attributes":{"title":"Public","public":True}})
        self.assertEqual(r["id"],"osf:abcde")
        self.assertFalse(annotate(r,"https://doi.org/10.1000/elsewhere")["ledger_matches"])
    def test_bounded_pagination(self):
        p,label,q=next(iter(requests()))
        calls=[]
        def fake(u):
            calls.append(u)
            i=len(calls)
            return {"data":[{"id":f"10.1000/sample{i}","attributes":{"titles":[{"title":"Test"}]}}],
                    "meta":{"total":1000},"links":{"next":"ignored arbitrary link"}}
        s,r=query_one(p,label,q,fake)
        self.assertEqual(len(calls),MAX_PAGES)
        self.assertEqual(s["status"],"bounded")
        self.assertEqual(len(r),MAX_PAGES)
        self.assertTrue(all("ignored" not in u for u in calls))
    def test_no_extra_requests_on_empty(self):
        p,label,q=next(iter(requests()))
        s,r=query_one(p,label,q,lambda u:{"data":[],"meta":{"total":0}})
        self.assertEqual(s["pages"],1)
        self.assertEqual(s["status"],"complete")
        self.assertFalse(r)
