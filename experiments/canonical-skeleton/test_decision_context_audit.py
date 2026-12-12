import unittest
import numpy as np
from decision_context_audit import schema,project,candidate_words,source_table
class DecisionContext(unittest.TestCase):
    def test_schema_no_values(self):
        a=np.zeros((1,1),dtype=[("stim",object),("response",object)])
        a["stim"][0,0]=np.array([[1,2]])
        a["response"][0,0]=np.array([["secret"]])
        x=schema(a)
        self.assertEqual(x["fields"]["stim"]["cell_layouts"][0]["schema"]["shape"],[1,2])
        self.assertNotIn("secret",str(x))
    def test_table(self):
        table=source_table("char Word[96][5] = {"+",".join("'"+c+"'" for c in "AXIES"*96)+"};")
        self.assertEqual(len(table),96)
        self.assertEqual(candidate_words(table[0],0,"word"),{"AXIS"})
        self.assertEqual(candidate_words(table[0],1,"nonword"),{"SAEX","SXEA"})
    def test_project(self):
        t=["AXIES"]*96
        a=project(b"RAW DATA for Word trials\n Separation Version Side Word Correct Word# Response\n 0.25 Word 1 Left AXIS 0 0 Q\n 0.25 Word 2 Right AXES 1 1 E\n END\n 0.50 Word 1 Left AXIS 0 3 X\n",t)
        self.assertEqual(len(a[0]["rows"]),3)
        self.assertTrue(all(r["matched"] for r in a[0]["rows"]))
        self.assertNotIn("response",str(a[0]["rows"]))
        self.assertEqual(a[0]["unrecognized_nonempty_lines"],1)
