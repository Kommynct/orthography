import unittest

from contour_learning_source import SOURCES, audit


class ContourLearningSourceTest(unittest.TestCase):
    def test_only_explicit_public_nodes(self):
        visited = []
        def inspect(node):
            visited.append(node)
            return {"root": node, "outcomes_read": False}
        result = audit(inspect)
        self.assertEqual(visited, list(SOURCES.values()))
        self.assertEqual(set(result["sources"]), set(SOURCES))
        self.assertFalse(result["human_outcome_values_read"])
        self.assertFalse(result["protected_outcomes_read"])
        self.assertFalse(result["independent_qualified"])

    def test_failure_does_not_claim_source_success(self):
        def inspect(node):
            raise ValueError("unavailable")
        result = audit(inspect)
        self.assertTrue(all(x["exception"] == "ValueError" for x in result["sources"].values()))
        self.assertFalse(result["independent_qualified"])
