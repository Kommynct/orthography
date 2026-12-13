import unittest
from learned_identity_schema import manifest,csv_schema,task_schema,selected_key_links,static_value

class Schema(unittest.TestCase):
    def test_manifest(self):
        items=manifest()
        self.assertEqual(len(items),108)
        self.assertEqual(sum(x["source"]=="jacoby" for x in items),6)
        self.assertEqual(sum(x["extension"]==".psyexp" for x in items),7)
        self.assertEqual(sum(x["extension"]==".xlsx" for x in items),20)
        self.assertEqual(sum(x["extension"]==".csv" for x in items),81)
        self.assertFalse(any(x["extension"] in {".png",".tif",".bmp"} for x in items))

    def test_csv_schema_no_outcomes(self):
        for ending in (b"\r",b"\n",b"\r\n"):
            raw=ending.join([b"participant,trial,stimulus,key_resp.keys,key_resp.corr,key_resp.rt,PRIVATE271",
                             b"SECRET,1,SECRET,SECRET,1,0.1,SECRET",b"SECRET,2,SECRET,SECRET,0,0.1,SECRET"])
            r,fields=csv_schema(raw)
            self.assertEqual(r["physical_record_count"],3)
            self.assertEqual(r["columns"],7)
            self.assertEqual(r["participant_data_rows_interpreted"],0)
            self.assertIn("key_resp.keys",fields)
            self.assertNotIn("SECRET",str(r))
            self.assertNotIn("PRIVATE",str(r))

    def test_task_static_only(self):
        raw=b'<PsychoPy2experiment><Routines><Routine name="naming"><KeyboardComponent name="response"><Param name="allowedKeys" val="[&apos;a&apos;,&apos;b&apos;,&apos;c&apos;]"/><Param name="correctAns" val="$answer"/></KeyboardComponent><ImageComponent name="target"><Param name="image" val="$stimfile"/></ImageComponent><CodeComponent name="untrusted"><Param name="Begin Routine" val="SECRET"/></CodeComponent></Routine></Routines><Flow><LoopInitiator name="trials"><Param name="conditionsFile" val="conditions.xlsx"/></LoopInitiator></Flow></PsychoPy2experiment>'
        r=task_schema(raw)
        self.assertEqual(r["components"][0]["settings"]["correctAns"],"$answer")
        self.assertEqual(r["loops"][0]["settings"]["conditionsFile"],"conditions.xlsx")
        self.assertEqual(r["code_components_ignored"],1)
        self.assertFalse(r["task_code_executed"])
        self.assertNotIn("SECRET",str(r))
        task=dict(r,id="abcde")
        self.assertEqual(selected_key_links({"response.corr"},[task]),[])
        links=selected_key_links({"response.keys","response.corr","response.rt"},[task])
        self.assertEqual(len(links),1)
        self.assertTrue(links[0]["correctness_field_present"])
        self.assertTrue(links[0]["rt_field_present"])

    def test_static_scope(self):
        self.assertIsNone(static_value("/home/user/file.xlsx"))
        self.assertIsNone(static_value("../file.xlsx"))
        self.assertIsNone(static_value("C:\\Users\\name"))
        self.assertIsNone(static_value("open('x');evil()"))
        with self.assertRaises(ValueError):
            task_schema(b'<!DOCTYPE x [<!ENTITY a "bad">]><PsychoPy2experiment/>')
