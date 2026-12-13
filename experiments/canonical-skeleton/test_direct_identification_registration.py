import unittest
import urllib.parse
from direct_identification_registration import inspect, relations, osf_title

DOI = "10.1111/opo.13167"


class DirectRegistrationTests(unittest.TestCase):
    def test_exact_crossref_and_safe_relations(self):
        result = relations(DOI, lambda _: {"message": {"DOI": DOI,
            "relation": {"is-supplemented-by": [{"id-type": "doi", "id": "10.1234/TEST"},
                        {"id-type": "uri", "id": "https://osf.io/abcde/?token=secret"}],
                         "references": [{"id-type": "doi", "id": "10.1234/other"}]}}})
        self.assertEqual(result["relations"], [
            {"relation": "is-supplemented-by", "doi": "10.1234/test"},
            {"relation": "is-supplemented-by", "url": "https://osf.io/abcde/"}])
        with self.assertRaises(ValueError):
            relations(DOI, lambda _: {"message": {"DOI": "10.1234/unrelated"}})

    def test_only_public_osf_records(self):
        def get(url):
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
            self.assertEqual(query["filter[public]"], ["true"])
            return {"data": [{"id": "abcde", "attributes": {"title": "Study", "public": True}},
                             {"id": "fghij", "attributes": {"title": "Private", "public": False}}]}
        self.assertEqual([r["id"] for r in osf_title("Study", get)["records"]], ["osf:abcde"])

    def test_bounded_exact_studies(self):
        urls = []
        def get(url):
            urls.append(url)
            return {"data": [], "links": {}, "meta": {"total": 0}}
        report = inspect(get, lambda d: {"message": {"DOI": d, "relation": {}}})
        self.assertEqual(len(report["studies"]), 2)
        self.assertEqual(len(urls), 5)
        self.assertFalse(report["human_outcome_values_read"])
        self.assertFalse(report["independent_qualified"])
        self.assertTrue(all(urllib.parse.urlsplit(u).hostname in {"api.datacite.org", "api.osf.io"} for u in urls))


if __name__ == "__main__":
    unittest.main()
