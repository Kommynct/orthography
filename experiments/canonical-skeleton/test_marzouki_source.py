import json
import unittest
from unittest.mock import patch

from marzouki_source import EXPECTED, manifest, workbook
from retained_response_schema import xlsx_structure
from test_retained_response_schema import zipped

class MarzoukiTests(unittest.TestCase):
    def test_pins(self):
        self.assertEqual(set(manifest()), {"925ns", "8pt3w"})

    def test_exact_header_and_no_trial(self):
        m = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        p = "http://schemas.openxmlformats.org/package/2006/relationships"
        values = ["ExtraA" if i==0 else "ExtraC" if i==2 else "ExtraE" if i==4
                  else "ExtraM" if i==12 else v for i,v in enumerate(EXPECTED)]
        raw = zipped({
            "xl/workbook.xml": f'<workbook xmlns="{m}" xmlns:r="{r}"><sheets><sheet name="Data" r:id="r1"/></sheets></workbook>',
            "xl/_rels/workbook.xml.rels": f'<Relationships xmlns="{p}"><Relationship Id="r1" Type="{r}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
            "xl/worksheets/sheet1.xml": f'<worksheet xmlns="{m}"><dimension ref="A1:M5761"/><sheetData><row r="1">' +
                "".join(f'<c t="s"><v>{i}</v></c>' for i in range(13)) +
                '<c t="inlineStr"><is><t></t></is></c></row><row r="2"><c t="s"><v>13</v></c></row></sheetData></worksheet>',
            "xl/sharedStrings.xml": f'<sst xmlns="{m}">' +
                "".join(f'<si><t>{v}</t></si>' for v in values+["SECRET"]) + '</sst>'})
        # Extra cell deliberately causes exact schema preflight to fail.
        with self.assertRaises(ValueError):
            workbook(raw)
        out = xlsx_structure(raw, literal_header=True)
        self.assertNotIn("SECRET", json.dumps(out))
        self.assertEqual(out["sheets"][0]["literal_header"][:13], values)

    def test_workbook_preflight(self):
        good = {"sheets":[{"dimension":"A1:M5761","first_row_cells":13,
                           "recognized_header":EXPECTED,"literal_header":[""]*13}]}
        with patch("marzouki_source.xlsx_structure", return_value=good):
            self.assertEqual(workbook(b""), good)
        good["sheets"][0]["first_row_cells"] = 12
        with patch("marzouki_source.xlsx_structure", return_value=good):
            with self.assertRaises(ValueError):
                workbook(b"")

if __name__ == "__main__":
    unittest.main()
