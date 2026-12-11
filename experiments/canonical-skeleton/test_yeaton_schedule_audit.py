import unittest
from yeaton_schedule_audit import target_position,cue_consistent,integer

class TestYeatonSchedule(unittest.TestCase):
    def test_relative(self):
        for exp in ("1A","1B","2"):
            for pos in range(1,6):
                self.assertEqual(target_position(exp,f"pos{pos}",str(pos)),pos)
                self.assertTrue(cue_consistent(exp,f"pos{pos}",pos,0))
        self.assertFalse(cue_consistent("1A","pos1",2,0))

    def test_absolute_overlap(self):
        for cue,offset,pos in (("pos5a",-4,5),("pos5b",0,1),("pos9a",0,5),("pos9b",4,1)):
            self.assertEqual(target_position("3",cue,"0"),pos)
            self.assertTrue(cue_consistent("3",cue,pos,offset))
        self.assertFalse(cue_consistent("3","pos5b",5,-4))

    def test_integer(self):
        self.assertEqual(integer("400.0"),400)
        with self.assertRaises(ValueError): integer("1.5")
