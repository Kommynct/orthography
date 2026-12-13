import tempfile
import unittest
import zipfile
from pathlib import Path
from numeral_conjunction_schema import prior_manifest,full_inventory,static_code,zip_directory

class Audit(unittest.TestCase):
    def test_prior(self):
        p,s=prior_manifest()
        self.assertEqual(len(p),206)
        self.assertEqual(len(s),41)
        self.assertEqual(sum(x["extension"]==".csv" for x in s),7)

    def test_inventory(self):
        calls=[]
        def fetch(url):
            calls.append(url)
            if "/children/" in url:return {"data":[]}
            return {"data":[{"attributes":{"kind":"file","name":"private_subject.csv","size":10,"extra":{"hashes":{"sha256":"a"*64}}},"links":{"download":"https://osf.io/abcde/download/"}}]}
        r=full_inventory([],fetch)
        self.assertEqual(len(calls),2)
        self.assertTrue(r["complete"])
        self.assertEqual(r["file_count"],1)
        self.assertNotIn("private_subject",str(r))
        self.assertFalse(r["outcomes_read"])

    def test_static(self):
        r=static_code(b"T = readtable('PRIVATE.csv');\nresponse = data(:,3);\ncorrect = T.target;\n")
        self.assertEqual(r["signals"]["readtable"],1)
        self.assertEqual(r["statement_index"][1]["column_refs"],[["data",3]])
        self.assertIn("T.target",r["field_refs"])
        self.assertNotIn("PRIVATE",str(r))
        self.assertFalse(r["source_executed"])


    def test_literals_and_comments(self):
        raw=b"Screen('DrawText',win,'PRIVATE.csv'); % response = SECRET.target\nA = data'; response = A(:,2);\n%{\nresponse = COMMENT.target;\n%}\n"
        r=static_code(raw)
        self.assertIn("drawtext",r["signals"])
        self.assertNotIn("PRIVATE",str(r))
        self.assertNotIn("SECRET",str(r))
        self.assertNotIn("COMMENT",str(r))
        self.assertTrue(any(["A",2] in x["column_refs"] for x in r["statement_index"]))
        r=static_code(b'response <- readtable("PRIVATE.csv") # SECRET.target\n',".r")
        self.assertNotIn("PRIVATE",str(r))
        self.assertNotIn("SECRET",str(r))

    def test_zip_directory(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"sample.zip"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("raw/private_subject.csv","SECRET")
                z.writestr("analysis/main.m","SECRET")
            r=zip_directory(p)
            self.assertEqual(r["members_opened"],0)
            self.assertEqual(r["file_count"],2)
            self.assertIn("main.m",str(r))
            self.assertNotIn("private_subject",str(r))
            self.assertNotIn("SECRET",str(r))
            with zipfile.ZipFile(p,"w") as z:z.writestr("../escape.csv","SECRET")
            with self.assertRaises(ValueError):zip_directory(p)
