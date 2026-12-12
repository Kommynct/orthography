import unittest
from training_source_followup import psyexp, doc

class SourceSchema(unittest.TestCase):
    def test_psyexp(self):
        r=psyexp('<PsychoPy2experiment><Routine name="test"><KeyboardComponent name="choice"><Param name="allowedKeys" val="[a,b,c]"/></KeyboardComponent></Routine></PsychoPy2experiment>')
        self.assertIn({"name":"allowedKeys","value":"[a,b,c]"},r)
    def test_no_external_entity(self):
        with self.assertRaises(ValueError):psyexp('<!DOCTYPE foo><foo/>')
    def test_r(self):
        self.assertEqual(doc('x = read.csv("data.csv")\n# unrelated',".r")[0]["line"],1)

if __name__=="__main__":unittest.main()
