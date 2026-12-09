"""Dec 9: Hidden Hollow game logic (pure) and its locale strings."""
import random
import re
import unittest

from data_hollow_hunt import GRID, TRIES, hint, judge, new_target


class Hint(unittest.TestCase):
    def test_hit_and_neighbours(self):
        t = 5  # row 1, col 1
        self.assertEqual(hint(t, 5), "hit")
        self.assertEqual(hint(t, 6), "hot")   # right
        self.assertEqual(hint(t, 0), "hot")   # diagonal
        self.assertEqual(hint(t, 10), "hot")  # diagonal down-right
        self.assertEqual(hint(t, 3), "cold")  # two cells away on the row
        self.assertEqual(hint(t, 13), "cold")

    def test_corner_has_three_hot_neighbours(self):
        hot = [c for c in range(GRID * GRID) if c != 0 and hint(0, c) == "hot"]
        self.assertEqual(sorted(hot), [1, 4, 5])


class Judge(unittest.TestCase):
    def test_invalid_repeat_win_and_lose(self):
        self.assertEqual(judge(3, [], 99)[0], "invalid")
        self.assertEqual(judge(3, [7], 7)[0], "repeat")
        self.assertEqual(judge(3, [], 3)[0], "win")
        self.assertEqual(judge(3, [7, 8, 9, 10], 0)[0], "lose")  # last of TRIES
        self.assertIn(judge(3, [7], 0)[0], ("hot", "cold"))

    def test_target_is_always_on_grid(self):
        for seed in range(50):
            self.assertTrue(0 <= new_target(random.Random(seed)) < GRID * GRID)


class LocaleKeys(unittest.TestCase):
    def test_keys_present_once_in_both_languages(self):
        for path in ("locale_fa.py", "locale_en.py"):
            src = open(path, encoding="utf-8").read()
            for k in ["m_hhs", "hh_board", "hh_win", "hh_lose", "hh_repeat"]:
                self.assertEqual(len(re.findall(rf'"{k}":', src)), 1, f"{k} in {path}")


if __name__ == "__main__":
    unittest.main()
