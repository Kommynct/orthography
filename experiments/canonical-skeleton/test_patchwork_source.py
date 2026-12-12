import io
import unittest
import zipfile
from patchwork_source import workbook,blob_sha
class Workbook(unittest.TestCase):
    def test_git_object(self):
        self.assertEqual(blob_sha(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
    def test_header_only(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("xl/workbook.xml",'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Data" r:id="rId1"/></sheets></workbook>')
            z.writestr("xl/_rels/workbook.xml.rels",'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"/></Relationships>')
            z.writestr("xl/worksheets/sheet1.xml",'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><dimension ref="A1:B2"/><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Response</t></is></c><c r="B1" t="inlineStr"><is><t>randomperson</t></is></c></row><row r="2"><c r="A2" t="inlineStr"><is><t>SECRET</t></is></c></row></sheetData></worksheet>')
        s=workbook(b.getvalue())[0]
        self.assertEqual(s["first_row"][0]["header"],"Response")
        self.assertIsNone(s["first_row"][1]["header"])
        self.assertNotIn("SECRET",repr(s))
        self.assertEqual(s["row_elements"],2)
if __name__=="__main__":unittest.main()
