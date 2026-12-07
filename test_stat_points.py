import unittest
from config import GAME_DEFAULTS as G


class StatPoints(unittest.TestCase):
    def test_total_points_and_cap(self):
        total = sum(G["pts_per_level"] + (G["pts_every5"] if lv % 5 == 0 else 0) for lv in range(2, min(G["level_max"], G["pts_max_level"]) + 1))
        self.assertEqual(G["pts_per_level"], 2)
        self.assertEqual(G["stat_max"], 450)
        self.assertEqual(G["level_max"], 2000)
        self.assertEqual(G["pts_max_level"], 1000)
        self.assertEqual(G["pts_every5"], 1)
        self.assertEqual(total, 2 * 999 + 200)    # 2198 points from level 1 to 1000; none above (+1 on every 5th level)
        self.assertLess(total, 5 * G["stat_max"])  # cannot max every stat


if __name__ == "__main__":
    unittest.main()
