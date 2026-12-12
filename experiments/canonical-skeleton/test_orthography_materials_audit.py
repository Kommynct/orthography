import tempfile
import unittest
import zipfile
from pathlib import Path
from orthography_materials_audit import directory

class DirectoryTest(unittest.TestCase):
    def test_no_members_opened(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "a.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("materials/fonts/BACS.ttf", b"font")
                z.writestr("raw/participant_123.csv", b"never interpret")
            v = directory(p)
            self.assertFalse(v["members_opened"])
            self.assertEqual(v["entries"], 2)
            self.assertEqual(v["source_candidates"][0]["font_filename"], "BACS.ttf")
            self.assertEqual(v["source_candidates"][1]["role"], "restricted")
            self.assertNotIn("participant_123", str(v))
    def test_unsafe_path(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "a.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("../escape.csv", b"x")
            with self.assertRaises(ValueError):
                directory(p)
