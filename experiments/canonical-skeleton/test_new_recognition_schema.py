import unittest
from new_recognition_schema import manifest,file_link,FILES
from learned_identity_schema import csv_schema

class TestSchema(unittest.TestCase):
    def test_manifest(self):
        _,files=manifest()
        self.assertEqual(len(files),8)
    def test_exact_link(self):
        base="https://figshare.le.ac.uk/s/8d820fa0eaccf82b29f0"
        raw=b'<meta property="og:title" content="Participant_visualspan_RawAccuracy.xlsx"><a href="/ndownloader/files/14452640">download</a><a href="/ndownloader/files/999">other</a>'
        self.assertEqual(file_link(base,raw,14452640),"https://figshare.le.ac.uk/ndownloader/files/14452640")
        with self.assertRaises(ValueError):file_link(base,raw,14452634)
        with self.assertRaises(ValueError):file_link(base,raw.replace(b'/ndownloader/files/14452640',b'https://other.example/files/14452640'),14452640)
    def test_header_only(self):
        x,_=csv_schema(b"trial,target,chosen_response\nSECRET,SECRET,SECRET\n")
        self.assertEqual(x["participant_data_rows_interpreted"],0)
        self.assertNotIn("SECRET",str(x))
