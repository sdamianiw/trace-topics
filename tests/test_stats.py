"""Known values from published tables and closed forms."""
import unittest

from tt import stats


class Stats(unittest.TestCase):
    def test_clopper_pearson_closed_forms(self):
        low, high = stats.clopper_pearson(0, 64)
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 1 - 0.025 ** (1 / 64), places=6)
        low, high = stats.clopper_pearson(64, 64)
        self.assertAlmostEqual(low, 0.025 ** (1 / 64), places=6)
        self.assertEqual(high, 1.0)

    def test_clopper_pearson_table_value(self):
        low, high = stats.clopper_pearson(5, 10)  # 0.187 to 0.813 in standard tables
        self.assertAlmostEqual(low, 0.1871, places=3)
        self.assertAlmostEqual(high, 0.8129, places=3)

    def test_mcnemar(self):
        self.assertEqual(stats.mcnemar_exact(10, 0), 2 * 0.5 ** 10)
        self.assertEqual(stats.mcnemar_exact(0, 0), 1.0)
        self.assertEqual(stats.mcnemar_exact(3, 3), 1.0)
        self.assertAlmostEqual(stats.mcnemar_exact(8, 2), 2 * (1 + 10 + 45) / 1024)

    def test_paired_diff(self):
        est, low, high = stats.paired_diff_ci([(1, 0)] * 30 + [(1, 1)] * 70)
        self.assertAlmostEqual(est, 0.30)
        self.assertTrue(0.20 < low < 0.30 < high < 0.40)
        est, low, high = stats.paired_diff_ci([(1, 1)] * 50)
        self.assertEqual((est, low, high), (0.0, 0.0, 0.0))

    def test_newcombe_published_example(self):
        d, low, high = stats.newcombe_diff(56, 70, 48, 80)  # Newcombe 1998, method 10: 0.0524 to 0.3339
        self.assertAlmostEqual(d, 0.2, places=6)
        self.assertAlmostEqual(low, 0.0524, places=3)
        self.assertAlmostEqual(high, 0.3339, places=3)


if __name__ == "__main__":
    unittest.main()
