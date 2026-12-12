import tempfile
import unittest
import zipfile
from pathlib import Path
from recognition_targeted_schema import read_headers, priority

class TargetedSchemaTests(unittest.TestCase):
    def test_headers_only(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"test.xlsx"
            ns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
            rn="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            pn="http://schemas.openxmlformats.org/package/2006/relationships"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("xl/workbook.xml",f'<workbook xmlns="{ns}" xmlns:r="{rn}"><sheets><sheet name="Exp1" r:id="rId1"/></sheets></workbook>')
                z.writestr("xl/_rels/workbook.xml.rels",f'<Relationships xmlns="{pn}"><Relationship Id="rId1" Target="worksheets/sheet1.xml" Type="{rn}/worksheet"/></Relationships>')
                z.writestr("xl/sharedStrings.xml",f'<sst xmlns="{ns}"><si><t>target_id</t></si><si><t>response_key</t></si><si><t>PRIVATE_SENTINEL</t></si></sst>')
                z.writestr("xl/worksheets/sheet1.xml",f'<worksheet xmlns="{ns}"><sheetData><row r="1"><c t="s"><v>0</v></c><c t="s"><v>1</v></c></row><row r="2"><c t="s"><v>2</v></c></row></sheetData></worksheet>')
            result=read_headers(p)
            self.assertEqual(result[0]["header"],["target_id","response_key"])
            self.assertNotIn("PRIVATE_SENTINEL",str(result))
            self.assertEqual(result[0]["participant_rows_read"],0)
    def test_priority(self):
        self.assertLess(priority(("E6","Data")),priority(("Materials","Images")))
        self.assertLess(priority(("Data and Analysis",)),priority(("Shapes",)))
