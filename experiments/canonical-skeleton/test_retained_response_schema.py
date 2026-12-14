import io
import unittest
import zipfile
from retained_response_schema import (
    schema_name, csv_header, docx_structure, xlsx_structure, documentation, manifest, PLAN,
)

def zipped(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for name, contents in files.items():
            z.writestr(name, contents)
    return b.getvalue()

class RetainedResponseTests(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(manifest().keys(), PLAN.keys())

    def test_schema(self):
        self.assertEqual(schema_name("TargetResp"), "TargetResp")
        self.assertEqual(schema_name("Y"), "Y")
        self.assertIsNone(schema_name("private_sample"))
        self.assertIsNone(schema_name("123"))

    def test_csv(self):
        a = csv_header("Subject\tTarget\tResponse\n1\tSECRET\tSECRET\n".encode("utf-16"))
        self.assertEqual(a["recognized_header"], ["Subject", "Target", "Response"])
        self.assertNotIn("SECRET", str(a))
        self.assertFalse(csv_header(b"1,2,3\n4,5,6\n")["header_confirmed"])

    def test_docx(self):
        w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        raw = zipped({"word/document.xml": (
            f'<w:document xmlns:w="{w}"><w:body><w:tbl><w:tr>'
            '<w:tc><w:p><w:r><w:t>Subject</w:t></w:r></w:p></w:tc>'
            '<w:tc><w:p><w:r><w:t>Response</w:t></w:r></w:p></w:tc>'
            '</w:tr><w:tr><w:tc><w:p><w:r><w:t>SECRET</w:t></w:r></w:p></w:tc>'
            '</w:tr></w:tbl></w:body></w:document>')})
        out = docx_structure(raw)
        self.assertEqual(out["tables"][0]["rows"], 2)
        self.assertEqual(out["tables"][0]["recognized_header"], ["Subject","Response"])
        self.assertNotIn("SECRET", str(out))

    def test_workbook(self):
        m = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        p = "http://schemas.openxmlformats.org/package/2006/relationships"
        raw = zipped({
            "xl/workbook.xml": f'<workbook xmlns="{m}" xmlns:r="{r}"><sheets><sheet name="Data" r:id="r1"/></sheets></workbook>',
            "xl/_rels/workbook.xml.rels": f'<Relationships xmlns="{p}"><Relationship Id="r1" Type="{r}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
            "xl/worksheets/sheet1.xml": (
                f'<worksheet xmlns="{m}"><dimension ref="A1:C2"/><sheetData>'
                '<row r="1"><c t="s"><v>0</v></c><c t="s"><v>1</v></c>'
                '<c t="inlineStr"><is><t>Y</t></is></c></row>'
                '<row r="2"><c t="s"><v>2</v></c></row></sheetData></worksheet>'),
            "xl/sharedStrings.xml": f'<sst xmlns="{m}"><si><t>Subject</t></si><si><t>Target</t></si><si><t>SECRET</t></si></sst>'})
        out = xlsx_structure(raw)
        self.assertEqual(out["sheets"][0]["recognized_header"], ["Subject","Target","Y"])
        self.assertNotIn("SECRET", str(out))

    def test_documentation(self):
        out = documentation(b"1. Participant code\n2. Response key pressed\n")
        self.assertEqual(out["field_documentation"], ["1. Participant code","2. Response key pressed"])

if __name__ == "__main__":
    unittest.main()
