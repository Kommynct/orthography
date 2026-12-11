"""Regression for exposed source-only predictions (not human outcomes)."""
import unittest
import exposed_v2_transfer as transfer


class ExposedV2TransferTests(unittest.TestCase):
    def test_source_only_fitted_parameters_and_probability_concentration(self):
        result=transfer.compute()
        self.assertIsNone(result["human_auckland_outcomes"])
        self.assertEqual(result["status"],"EXPOSED_SOURCE_ONLY_UNVALIDATED_TRANSFER")
        self.assertEqual(result["original_upstream_git_commit"],
                         "6ac435c63893ddb6706ec08dfdc1a6bf381a8d39")
        for size,data in result["by_render_px"].items():
            with self.subTest(size=size):
                self.assertGreater(data["max_conditional_wrong_share"],1/9)
                self.assertGreater(data["mean_wrong_entropy"],0)
                self.assertLessEqual(data["mean_wrong_entropy"],1)
                self.assertTrue(0<data["mean_error_probability_hypothesis"]<1)


if __name__=="__main__":
    unittest.main()
