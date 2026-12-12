import tempfile, unittest, zipfile
from pathlib import Path
from memory_source_followup import schema_text, inspect_zip

class SourceTest(unittest.TestCase):
    def test_fields(self):
        x = schema_text("data.response = response;\ndata.target = target;")
        self.assertEqual(x["fields"], {"response": 1, "target": 1})
        self.assertEqual(x["line_count"], 2)
    def test_outcome_zip_never_opened(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/"test.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("trial.csv", "secret")
                z.writestr("readme.txt", "data.response")
            x = inspect_zip(p, "7xsfg")
            self.assertFalse(x["members_opened"])
            self.assertEqual(x["entries"], 2)
    def test_path_rejection(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/"test.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("../test.png", "x")
            with self.assertRaises(ValueError):
                inspect_zip(p, "7wkgr")
