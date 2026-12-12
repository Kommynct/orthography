import unittest
from learned_identity_closure import task_flow
class TestFlow(unittest.TestCase):
    def test_flow_only(self):
        raw=b'<PsychoPy2experiment><Routines><Routine name="unused"/><Routine name="name"><KeyboardComponent name="choice"><Param name="allowedKeys" val="a,b,c"/></KeyboardComponent></Routine></Routines><Flow><LoopInitiator name="trials"><Param name="conditionsFile" val="names.xlsx"/></LoopInitiator><Routine name="name"/><LoopTerminator name="trials"/></Flow></PsychoPy2experiment>'
        x=task_flow(raw)
        self.assertEqual(x[1]["loops"],["trials"])
        self.assertEqual(x[1]["components"][0]["params"]["allowedKeys"],"a,b,c")
        self.assertEqual(x[0]["params"]["conditionsFile"],"names.xlsx")
    def test_malformed_loop(self):
        with self.assertRaises(ValueError):task_flow(b'<PsychoPy2experiment><Routines/><Flow><LoopTerminator name="bad"/></Flow></PsychoPy2experiment>')
if __name__=="__main__":unittest.main()
