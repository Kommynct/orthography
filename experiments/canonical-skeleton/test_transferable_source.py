import tempfile
import unittest
import zipfile
from pathlib import Path
from transferable_source import archive_materials

class Source(unittest.TestCase):
    def test_zip_allowlist(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"test.zip"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("stimuli/shape.png",b"test asset")
                z.writestr("data/participant.csv","Response,Target\nSECRET,1")
                z.writestr("data/participant.txt","Response SECRET")
                z.writestr("task.py","target = 'shape.png'")
            rows=archive_materials(p)
            self.assertEqual(len(rows),4)
            self.assertIn("sha256",rows[0])
            self.assertEqual(set(rows[1]),{"extension","size"})
            self.assertEqual(set(rows[2]),{"extension","size"})
            self.assertIn("relevant_lines",rows[3])
    def test_path_guard(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"test.zip"
            with zipfile.ZipFile(p,"w") as z:z.writestr("../outside.png",b"x")
            with self.assertRaises(ValueError):archive_materials(p)

if __name__=="__main__":
    unittest.main()
