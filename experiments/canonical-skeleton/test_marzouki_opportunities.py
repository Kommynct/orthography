import json
import unittest
from marzouki_opportunities import HEADER, diagnostic, manifest, reason
from test_retained_response_schema import zipped

def fixture(fields, extra="", row2=""):
    m="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    p="http://schemas.openxmlformats.org/package/2006/relationships"
    header="".join(f'<c r="{chr(65+i)}1" t="inlineStr"><is><t>{v}</t></is></c>'
                   for i,v in enumerate(HEADER))
    cells="".join(f'<c r="{k}2" t="inlineStr"><is><t>{v}</t></is></c>'
                  for k,v in fields.items())
    return zipped({
        "xl/workbook.xml":f'<workbook xmlns="{m}" xmlns:r="{r}"><sheets><sheet name="Data" r:id="r1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels":f'<Relationships xmlns="{p}"><Relationship Id="r1" Type="{r}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        "xl/worksheets/sheet1.xml":f'<worksheet xmlns="{m}"><dimension ref="A1:M5761"/><sheetData><row r="1">{header}</row><row r="2">{cells}{extra}</row>{row2}</sheetData></worksheet>'})

class OpportunitiesTests(unittest.TestCase):
    def test_pin(self):
        self.assertEqual(manifest()[0],399424)

    def test_formula_and_forbidden_cells(self):
        raw=fixture({"B":"private-reader","D":"word","F":"Arabic","G":"hash","H":"3"},
                    '<c r="L2"><f>SECRET</f><v>999</v></c>'
                    '<c r="I2" t="s"><v>999999999</v></c>'
                    '<c r="C2"><f>SECRET</f><v>123</v></c>'
                    '<c r="M2" t="inlineStr"><is><t>SECRET</t></is></c>')
        out=diagnostic(raw)
        self.assertEqual(out["physical_data_rows"],1)
        self.assertEqual(out["complete_design_rows"],0)
        self.assertEqual(out["distinct_resolved_reader_keys"],1)
        self.assertEqual(out["stratum_rows"],1)
        self.assertEqual(out["field_status_counts"]["target"]["formula_not_read"],1)
        self.assertNotIn("SECRET",json.dumps(out))
        self.assertNotIn("private-reader",json.dumps(out))

    def test_target_formatting_preserved(self):
        raw=fixture({"B":"1","D":"word","F":"Arabic","G":"hash","H":"3","L":"ب\u200f"})
        out=diagnostic(raw)
        self.assertEqual(out["complete_design_rows"],1)
        self.assertEqual(out["target_field_codes_by_language"]["Arabic"][0]["codepoints"],["U+0628","U+200F"])
        self.assertEqual(out["field_status_counts"]["target"]["nonprinting_value"],1)
        self.assertFalse(out["offered_response_set_certified"])

    def test_safe_errors(self):
        self.assertEqual(reason(ValueError("design formula")),"design formula")
        self.assertEqual(reason(ValueError("SECRET")),"ValueError")

if __name__=="__main__":
    unittest.main()
