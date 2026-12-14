import copy
import json
import unittest
from developmental_mask_task import PRIOR,PREVIOUS,plan,projection,run,TASKS,SCRIPTS

class MaskTaskTests(unittest.TestCase):
    def setUp(self):
        self.prior=json.loads(PRIOR.read_bytes())
        self.previous=json.loads(PREVIOUS.read_bytes())

    def test_plan_exact_pinned_subset(self):
        rows=plan(self.prior,self.previous,[])
        self.assertEqual(tuple(r["public_file_id"] for r in rows),TASKS+SCRIPTS)
        self.assertTrue(all(r["extension"] in (".psyexp",".r") for r in rows))
        self.assertLessEqual(sum(r["size"] for r in rows),500000)

    def test_invalid_scope(self):
        p=copy.deepcopy(self.previous)
        p["protected_outcomes_read"]=True
        with self.assertRaises(ValueError): plan(self.prior,p,[])
        p=copy.deepcopy(self.previous)
        p["inventory"]["files"]=[f for f in p["inventory"]["files"] if f["public_file_id"]!=TASKS[0]]
        with self.assertRaises(ValueError): plan(self.prior,p,[])

    def test_exposure_casefold(self):
        for term in ("Watanabe", "r4uyx", "fe6ch", "c7b62"):
            for variant in (term.lower(), term.upper(), term.title()):
                for ledgers in ([variant+" prior exposed", ""], ["", variant+" prior exposed"]):
                    with self.subTest(term=term,variant=variant,ledgers=ledgers):
                        with self.assertRaisesRegex(ValueError,"possible ledger match"):
                            plan(self.prior,self.previous,ledgers)

    def test_static_only(self):
        xml=b"""<PsychoPy2experiment><Routines><Routine name="trial">
          <KeyboardComponent name="choice"><Param name="allowedKeys" val="['left','right']"/>
            <Param name="correctAns" val="$answer"/><Param name="store" val="last key"/></KeyboardComponent>
          <CodeComponent name="danger"><Param name="Begin Routine" val="DO_NOT_EXPORT"/></CodeComponent>
          <TextComponent name="prompt"><Param name="text" val="Was the shape visible?"/></TextComponent>
          </Routine></Routines><Flow><Routine name="trial"/></Flow></PsychoPy2experiment>"""
        x=projection(xml)
        self.assertEqual(x["components"][0]["settings"]["correctAns"],"$answer")
        self.assertEqual(x["literal_instruction_hints"][0]["hints"],["identity","visibility"])
        self.assertEqual(x["flow"],[{"kind":"Routine","name":"trial"}])
        self.assertNotIn("DO_NOT_EXPORT",json.dumps(x))
        self.assertNotIn("Was the shape visible?",json.dumps(x))
        with self.assertRaises(ValueError): projection(b'<!DOCTYPE a><PsychoPy2experiment/>')

    def test_stop_after_first_bad_hash(self):
        calls=[]
        def reader(url,path,cap):
            calls.append(url)
            return b"not original"
        def script(*args): self.fail("script reached after integrity failure")
        r=run(self.prior,self.previous,[],reader,script)
        self.assertEqual(len(calls),1)
        self.assertEqual(r["status"],"DEVELOPMENTAL_MASK_TASK_DEFINITIONS_PARTIAL")
        self.assertFalse(r["participant_payloads_downloaded"])
        self.assertFalse(r["independent_qualified"])
        self.assertFalse(r["inventory_complete"])
