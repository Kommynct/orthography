import tempfile
import unittest
import zipfile
from pathlib import Path

from peto_source_schema import manifest, csv_structure, workbook_structure, masked

class PetoSchema(unittest.TestCase):
    def test_exact_manifest(self):
        self.assertEqual(len(manifest()),6)
        self.assertEqual(sum(m["size"] for m in manifest()),67150)

    def test_csv_only_header_and_physical_count(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.csv"
            for ending in (b"\r",b"\n",b"\r\n"):
                p.write_bytes(ending.join((b"SubjectID;trial;response_key;practiceAccuracy;PRIVATE271",
                                           b"PRIVATE999;1;SECRET;0;OTHER",b"PRIVATE998;2;SECRET;1;OTHER")))
                result=csv_structure(p)
                self.assertEqual(result["columns"],5)
                self.assertEqual(result["physical_record_count"],3)
                self.assertEqual(result["masked_first_record"],["subject_id","trial","response_key","practice_accuracy",None])
                self.assertEqual(result["participant_data_rows_interpreted"],0)
                self.assertNotIn("PRIVATE",str(result))
                self.assertNotIn("SECRET",str(result))
        self.assertEqual(masked("subject_271_UNRECOGNIZED"),"subject_#_?")

    def test_workbook_no_data_row_read_or_media_extraction(self):
        main="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        relationship="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        package="http://schemas.openxmlformats.org/package/2006/relationships"
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"book.xlsx"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("xl/workbook.xml",f'<workbook xmlns="{main}" xmlns:r="{relationship}"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>')
                z.writestr("xl/_rels/workbook.xml.rels",f'<Relationships xmlns="{package}"><Relationship Id="rId1" Type="{relationship}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
                z.writestr("xl/worksheets/sheet1.xml",f'<worksheet xmlns="{main}"><dimension ref="A1:C81"/><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Subject</t></is></c><c r="B1" t="inlineStr"><is><t>Trial</t></is></c><c r="C1" t="inlineStr"><is><t>Response</t></is></c></row><row r="2"><c r="A2" t="inlineStr"><is><t>SECRET271</t></is></c></row></sheetData></worksheet>')
                z.writestr("xl/media/image1.png",b"NOT_DECODED")
            result=workbook_structure(p)
        self.assertEqual(result["worksheet_dimensions"][0]["declared_dimension"],"A1:C81")
        self.assertEqual(result["headers"][0]["header"],["subject","trial","response"])
        self.assertEqual(result["embedded_media_count"],1)
        self.assertEqual(result["participant_data_rows_interpreted"],0)
        self.assertNotIn("SECRET",str(result))
