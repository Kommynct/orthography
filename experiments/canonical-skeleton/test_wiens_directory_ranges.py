import io
import unittest
import zipfile
from unittest.mock import patch

from wiens_directory_ranges import RangeReader, parse_directory, directory_location, EOCD, roles


class RangeTests(unittest.TestCase):
    def fixture(self, force64=False):
        f = io.BytesIO()
        with patch("zipfile.ZIP64_LIMIT", 0 if force64 else 2**31 - 1):
            with zipfile.ZipFile(f, "w", compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("logs/P001.csv", "SECRET\n")
                z.writestr("task/main.psyexp", "SCRIPT")
                z.writestr("EEG/P001.bdf", "EEG")
        return f.getvalue()

    def audit(self, raw):
        calls = []
        def read(offset, n):
            calls.append((offset, n))
            return raw[offset:offset+n]
        result = parse_directory(read, len(raw))
        self.assertEqual(result["entry_count"], 3)
        self.assertEqual(result["candidate_count"], 2)
        self.assertEqual(result["extensions"][".bdf"], 1)
        self.assertEqual(result["role_counts"]["eeg_hint"], 1)
        self.assertTrue(all(offset >= result["directory_offset"] for offset, _ in calls))
        self.assertNotIn("P001", str(result))
        self.assertNotIn("SECRET", str(result))
        return result

    def test_zip32(self):
        self.assertFalse(self.audit(self.fixture())["zip64"])

    def test_zip64(self):
        self.assertTrue(self.audit(self.fixture(True))["zip64"])

    def test_reject_comment_before_directory(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("a.txt", "x")
            z.comment = b"comment"
        calls = []
        def read(offset, n):
            calls.append((offset, n))
            return b.getvalue()[offset:offset+n]
        with self.assertRaises(ValueError):
            directory_location(read, len(b.getvalue()))
        self.assertEqual(len(calls), 1)

    def test_http_200_rejected_before_body(self):
        class Reply:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def geturl(self): return "https://api.figshare.com/v2/file/download/61809187"
            def read(self, *args): raise AssertionError("full response read")
        class Opener:
            def open(self, req, timeout): return Reply()
        reader = RangeReader(61809187, 100, Opener())
        with self.assertRaisesRegex(ValueError, "server did not honor exact range"):
            reader(78, 22)
        self.assertEqual(reader.bytes_read, 0)

    def test_http_exact_range_and_etag(self):
        class Reply:
            status = 206
            headers = {"Content-Range": "bytes 78-99/100", "Content-Length": "22", "ETag": '"abc"'}
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def geturl(self): return "https://api.figshare.com/v2/file/download/61809187"
            def read(self, n):
                if n != 23: raise AssertionError("bad bound")
                return b"X" * 22
        class Opener:
            def open(self, req, timeout):
                if req.get_header("Range") != "bytes=78-99": raise AssertionError("range")
                return Reply()
        reader = RangeReader(61809187, 100, Opener())
        self.assertEqual(reader(78, 22), b"X" * 22)
        self.assertEqual(reader.bytes_read, 22)
        self.assertEqual(reader.etag, '"abc"')

    def test_role_hints_not_certification(self):
        self.assertIn("eeg_hint", roles("EEG/participant.csv")[1])
        self.assertIn("code_extension", roles("task.psyexp")[1])


if __name__ == "__main__":
    unittest.main()
