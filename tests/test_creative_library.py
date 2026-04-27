"""
创意库的不联网回归测试。
"""

import unittest

from src.creative_library import load_creative_library, summarize_creative_library


class CreativeLibraryTests(unittest.TestCase):
    def test_load_creative_library_has_audience_and_metrics(self):
        library = load_creative_library()
        self.assertGreaterEqual(len(library["ideas"]), 5)
        first = library["ideas"][0]
        self.assertIn("target_users", first)
        self.assertIn("creative_type", first)
        self.assertIn("performance", first)
        self.assertIsInstance(first["performance"]["ctr_index"], int)

    def test_summary_sorts_by_ctr_index(self):
        summary = summarize_creative_library()
        ideas = summary["ideas"]
        ctr_values = [item["performance"]["ctr_index"] for item in ideas]
        self.assertEqual(ctr_values, sorted(ctr_values, reverse=True))
        self.assertGreaterEqual(summary["summary"]["total_ideas"], 5)
        self.assertTrue(summary["summary"]["top_users"])


if __name__ == "__main__":
    unittest.main()
