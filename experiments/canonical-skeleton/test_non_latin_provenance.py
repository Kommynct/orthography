import unittest
from non_latin_provenance import ARTICLE, Metadata, article_url, search_exact


class NonLatinTest(unittest.TestCase):
    def test_restrict_landing(self):
        self.assertTrue(article_url(ARTICLE))
        for url in ("https://example.com/article/x/_article",
                    ARTICLE.replace("_article", "_pdf"),
                    ARTICLE.replace("https:", "http:"),
                    ARTICLE + "#table"):
            self.assertFalse(article_url(url))

    def test_ignore_outcomes_and_abstract(self):
        p = Metadata(ARTICLE)
        p.feed('<meta name="citation_title" content="Paper">'
               '<meta name="description" content="Outcome 999">'
               '<table><tr><td>Held cell 999</td></tr></table>'
               '<a href="/article/x/_pdf">Full text</a>'
               '<a class="supplementary" href="/article/x/_supplement">Data</a>')
        self.assertEqual(p.fields, {"citation_title": ["Paper"]})
        self.assertEqual(len(p.links), 1)
        self.assertNotIn("999", str(p.fields) + str(p.links))

    def test_exact_search_metadata(self):
        queries = []
        def fetcher(url):
            queries.append(url)
            return {"data": [], "links": {}, "meta": {"total": 0}}
        result = search_exact("Exact title", ["10.4992/jjpsy.40.109"], fetcher)
        self.assertEqual(len(result), 2)
        self.assertEqual(len(queries), 2)
        self.assertEqual(result[0]["reported_total"], 0)


if __name__ == "__main__":
    unittest.main()
