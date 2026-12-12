import unittest
from grammar_candidate_audit import grammar
class Grammar(unittest.TestCase):
    def test_source_projection(self):
        b=grammar(b"RAW DATA for Word trials\n Separation Version Side Word Correct Word# Response\n 0.20 Word 1 Left AXIS 0 0 Q\n Word 1 Left Extra Header\n")
        self.assertEqual(len(b),1)
        self.assertEqual(b[0]["matches"],1)
        self.assertEqual(b[0]["prefixes"],[(1,False,2)])
        self.assertTrue(b[0]["header"])
        self.assertNotIn("Q",str(b))
