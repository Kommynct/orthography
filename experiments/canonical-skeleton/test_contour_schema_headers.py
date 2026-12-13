import subprocess
import tempfile
import unittest
from pathlib import Path
from contour_schema_headers import mask_header, csv_schema, dat_header, first_record, source_error

class Headers(unittest.TestCase):
    def test_subject_and_unknown_mask(self):
        self.assertEqual(mask_header("Data for subject 271 in condition 8"),
                         "data for subject # in condition #")
        self.assertNotIn("sensitive",mask_header("sensitive 99"))
    def test_csv_header_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"source.csv"
            p.write_bytes(b'Subject,Block,Prop.Correct,unknown\nSECRET,12,0.7,SENSITIVE\n')
            v=csv_schema(p)
            self.assertEqual(v["masked_header"],["subject","block","prop.correct","?"])
            self.assertEqual(v["data_rows_interpreted"],0)
    def test_dat_stops_at_exact_trial(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"source.dat"
            p.write_text("Data for subject 271 in condition 8\n1 2 3 4 5 6 7 8 9 a01.gif 1 q\nsensitive\n")
            h,s,n=dat_header(p,{"a01.gif"})
            self.assertEqual(h,("data for subject # in condition #",))
            self.assertEqual(s,("271","8"))
            self.assertEqual(n,1)

    def test_cr_only_and_crlf_first_record(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"source.csv"
            for ending,expected in ((b"\r","CR"),(b"\r\n","CR"),(b"\n","LF")):
                p.write_bytes(b"Subject,Block,Prop.Correct"+ending+b"PRIVATE,12,0.7"+ending)
                raw,term=first_record(p)
                self.assertEqual(raw,b"Subject,Block,Prop.Correct")
                self.assertEqual(term,expected)
                v=csv_schema(p)
                self.assertEqual(v["masked_header"],["subject","block","prop.correct"])
                self.assertEqual(v["data_rows_interpreted"],0)
            p.write_bytes(b"x"*8192+b"\r")
            with self.assertRaisesRegex(ValueError,"first-line bound"):
                first_record(p)
            p.write_bytes(b"Subject,Block")
            with self.assertRaisesRegex(ValueError,"unterminated"):
                first_record(p)

    def test_sanitized_source_failure(self):
        v=source_error("65sv6",subprocess.CalledProcessError(22,["curl"],stderr=b"curl: returned error: 503\nSECRET"))
        self.assertEqual(v,{"id":"65sv6","exception":"CalledProcessError","curl_exit_code":22,"http_status":503})
        self.assertEqual(source_error("65sv6",ValueError("SECRET")),{"id":"65sv6","exception":"ValueError"})
