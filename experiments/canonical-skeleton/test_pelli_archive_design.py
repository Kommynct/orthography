import unittest
from pelli_archive_design import parse_design, git_blob, inventory, TREE, page_rows

class TestDesign(unittest.TestCase):
    def test_older_and_current_fonts(self):
        v = parse_design("1: o.font Sloan\n2: o.targetFont Songti TC\n3: o.targetFont unknown private string\n")
        self.assertEqual(v["font_classes"], ["Sloan", "Songti TC", "other"])
    def test_ignore_outcomes_and_ids(self):
        v = parse_design("observer PRIVATE\ntrial 6 response 9 target 3 isRight 0\n1: o.alternatives 20\n2: o.task identify\n3: o.pixPerDeg 7.5, o.viewingDistanceCm 30\n")
        self.assertEqual(v["offered_count_design"], [20])
        self.assertEqual(v["task_classes"], ["identify"])
        self.assertNotIn("PRIVATE", str(v))
        self.assertNotIn("response", str(v))
    def test_known_condition(self):
        v = parse_design('1: condition "Katakana" o.canvasSize 10 10\n2: o.conditionName private\n')
        self.assertEqual(v["condition_classes"], ["Katakana", "other"])
    def test_tree_fail_closed(self):
        with self.assertRaises(ValueError):
            inventory({"sha": TREE, "truncated": True, "tree": []})
    def test_empty_tree(self):
        with self.assertRaises(ValueError):
            inventory({"sha": TREE, "truncated": False, "tree": []})
    def test_pagination_fail_closed(self):
        with self.assertRaises(ValueError):
            page_rows({"page": {"totalPages": 2}}, "bundles")
    def test_git_hash(self):
        self.assertEqual(git_blob(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")

if __name__ == "__main__":
    unittest.main()
