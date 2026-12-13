import hashlib
import io
import unittest
import zipfile
from wiens_directory_ranges import parse_directory
from wiens_member_schema import fetch_member, role, code_schema, log_schema, load_prior


class MemberTests(unittest.TestCase):
    def test_prior(self):
        self.assertEqual(len(load_prior()), 2)

    def test_member_and_no_eeg(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("experiment/task.py", "from psychopy import visual\nfont='Arial'\nvisual.TextStim(win,font=font,height=0.5)")
            z.writestr("experiment/logfiles/P001.tsv", "target\tresponse\nA\tSECRET\n")
            z.writestr("experiment/EEG/P001.tsv", "SECRET")
            z.writestr("experiment/analysis/task.py", "SECRET")
        raw = stream.getvalue()
        selected = []
        def visit(name, record):
            r = role(name, record)
            if r:
                selected.append((r, record))
        read = lambda offset, length: raw[offset:offset+length]
        directory = parse_directory(read, len(raw), visit)
        self.assertEqual([r for r, _ in selected], ["task", "log"])
        body = fetch_member(read, selected[0][1], directory["directory_offset"])
        s = code_schema(body, ".py")
        self.assertEqual(s["psychophysics_imports"], ["psychopy"])
        self.assertIn("Arial", str(s))
        self.assertIn("0.5", str(s))
        body = fetch_member(read, selected[1][1], directory["directory_offset"])
        self.assertNotIn("SECRET", str(log_schema(body)))
        with self.assertRaises(ValueError):
            fetch_member(read, dict(selected[0][1], crc32="00000000"), directory["directory_offset"])

    def test_no_code_execution(self):
        s = code_schema(b"raise RuntimeError('NEVER EXECUTE')\nfont='Arial'\n", ".py")
        self.assertIn("Arial", str(s))
        self.assertFalse(s["code_executed"])


if __name__ == "__main__":
    unittest.main()
