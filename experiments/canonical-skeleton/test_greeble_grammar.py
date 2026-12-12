import unittest
from greeble_grammar import candidate
class GrammarTest(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(candidate("['n']",set()),("singleton_container","n"))
        self.assertEqual(candidate("['n','t']",set()),("multiple_string_container_2",None))
        self.assertEqual(candidate("[",set()),("single_codepoint_Ps","["))
        self.assertEqual(candidate("é",set()),("single_codepoint_Ll","é"))
        self.assertEqual(candidate("None",set()),("missing",None))
if __name__=="__main__":unittest.main()
