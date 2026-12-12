import tempfile
import unittest
import zipfile
from pathlib import Path
from learning_design import project,link,number,workbook_structure

class Design(unittest.TestCase):
    def test_triplet_and_privacy(self):
        assets={("gray","cat"):"a",("mooney","cat"):"b"}
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"source.csv"
            p.write_text("subject,designmatrix_ID,trial_number,run,condition,filename,image,subject_ProlificID,verbal_id\n"
                         "anonymous1,1,1,1,pre-disambiguation,stim/cat_mooney.jpg,cat,private,secret\n"
                         "anonymous1,1,2,1,gray,stim/cat_gray.jpg,cat,private,secret\n"
                         "anonymous1,1,3,1,post-disambiguation,stim/cat_mooney.jpg,cat,private,secret\n")
            summary,keys=project(p,assets)
            self.assertEqual(summary["triplet_checks"]["ordered_pre_gray_post"],1)
            self.assertEqual(summary["triplet_checks"]["all_assets_matched"],1)
            self.assertEqual(len(keys),3)
            self.assertNotIn("anonymous1",str(summary))
            self.assertNotIn("private",str(keys))
            self.assertNotIn("secret",str(keys))
    def test_link_exact(self):
        a={("mooney","cat"):"b"}
        self.assertEqual(link("pre-disambiguation","stim/cat_mooney.jpg","cat",a),"matched")
        self.assertEqual(link("pre-disambiguation","stim/cat_gray.jpg","cat",a),"filename")
        self.assertEqual(link("unknown","stim/cat_mooney.jpg","cat",a),"condition")
        self.assertEqual(number("12.0"),12)
        self.assertIsNone(number("12.1"))
    def test_workbook_structure(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"source.xlsx"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("xl/worksheets/sheet1.xml",'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>trial</t></is></c><c r="B1" t="inlineStr"><is><t>private name</t></is></c><c r="C1"><v>987654</v></c></row></sheetData></worksheet>')
            r=workbook_structure(p)
            self.assertEqual(r["sheets"][0]["leading_row_structure"][0]["cells"][0]["schema_hint"],"trial")
            self.assertNotIn("private name",str(r))
            self.assertNotIn("987654",str(r))
