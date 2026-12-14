import io
import json
import unittest
from unittest.mock import patch
from pypdf import PdfWriter, PdfReader

from marzouki_design import HEADER, manifest, design_rows, summarize_design, pdf_inventory, pdf_parser
from test_retained_response_schema import zipped

class MarzoukiDesignTests(unittest.TestCase):
    def test_pins_and_parser(self):
        self.assertEqual(set(manifest()), {"925ns", "8pt3w"})
        self.assertEqual(pdf_parser().__version__, "7.3.1")

    def test_no_response_interpretation(self):
        m = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        p = "http://schemas.openxmlformats.org/package/2006/relationships"
        header = "".join(f'<c r="{chr(65+i)}1" t="inlineStr"><is><t>{v}</t></is></c>'
                         for i,v in enumerate(HEADER))
        fields = {"B":"1", "D":"word", "F":"Arabic", "G":"hash", "H":"3", "L":"ب"}
        cells = "".join(f'<c r="{k}2" t="inlineStr"><is><t>{v}</t></is></c>'
                        for k,v in fields.items())
        # Forbidden cells contain malformed shared indexes/formulas. Reading them fails or leaks.
        ignored = '<c r="C2" t="s"><v>999999999</v></c><c r="I2" t="s"><v>999999998</v></c>' \
                  '<c r="M2" t="inlineStr"><is><t>SECRET</t></is></c><c r="J2"><f>SECRET</f><v>1</v></c>'
        raw = zipped({
            "xl/workbook.xml": f'<workbook xmlns="{m}" xmlns:r="{r}"><sheets><sheet name="Data" r:id="r1"/></sheets></workbook>',
            "xl/_rels/workbook.xml.rels": f'<Relationships xmlns="{p}"><Relationship Id="r1" Type="{r}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
            "xl/worksheets/sheet1.xml": f'<worksheet xmlns="{m}"><dimension ref="A1:M5761"/><sheetData><row r="1">{header}</row><row r="2">{cells}{ignored}</row></sheetData></worksheet>'})
        out = summarize_design(*design_rows(raw))
        self.assertEqual(out["physical_data_rows"], 1)
        self.assertEqual(out["complete_design_rows"], 1)
        self.assertEqual(out["distinct_source_reader_keys"], 1)
        self.assertEqual(out["target_field_codes_by_language"]["Arabic"][0]["codepoints"], ["U+0628"])
        self.assertNotIn("SECRET", json.dumps(out))
        self.assertFalse(out["valid_response_trials_certified"])

    def test_missing_fields(self):
        result = summarize_design([{"subject_nr":"1","language":"Arabic"}], 1, [])
        self.assertEqual(result["complete_design_rows"], 0)
        self.assertEqual(result["missing_design_fields"]["target"], 1)

    def test_pdf_structure(self):
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=200)
        b = io.BytesIO()
        writer.write(b)
        out = pdf_inventory(b.getvalue(), PdfReader)
        self.assertEqual(out["page_count"], 1)
        self.assertEqual(out["pages"][0]["width_points"], 100)
        self.assertFalse(out["deployed_rasters_certified"])

if __name__ == "__main__":
    unittest.main()
