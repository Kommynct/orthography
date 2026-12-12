import tempfile
import unittest
import zipfile
from pathlib import Path
from new_learning_schema import workbook_schema,csv_schema,script_schema

class Schema(unittest.TestCase):
    def test_csv_header(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"data.csv"
            p.write_text("trial,stimulus,response\n1,secret_stimulus,secret_response\n")
            r=csv_schema(p)
            self.assertEqual(r["header_labels"],["trial","stimulus","response"])
            self.assertNotIn("secret",str(r))
    def test_nonheader(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"data.csv"
            p.write_text("1,shapeA,shapeB\n")
            self.assertIsNone(csv_schema(p)["header_labels"])
    def test_xlsx(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"data.xlsx"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("xl/worksheets/sheet1.xml",'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><dimension ref="A1:B2"/><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>trial</t></is></c><c r="B1" t="inlineStr"><is><t>response</t></is></c></row><row r="2"><c r="B2" t="inlineStr"><is><t>secret_response</t></is></c></row></sheetData></worksheet>')
            r=workbook_schema(p)
            self.assertEqual(r["sheets"][0]["header_labels"],["trial","response"])
            self.assertNotIn("secret",str(r))
    def test_script_static(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"script.py"
            p.write_text('raise RuntimeError("do not execute")\nresponse = df["response"]\n')
            r=script_schema(p)
            self.assertFalse(r["executed"])
            self.assertEqual(r["matching_line_count"],1)
