"""Dec 26 batch 3a: pure checks of the ghost duel opponent list and rating maths (no MongoDB / Telegram)."""
import unittest

import dec26_pack3 as P


def rows(n=40):
    return [{"user_id": i, "name": f"P{i}", "level": 20 + i, "rating": 1000 + 15 * i} for i in range(1, n + 1)]


class Candidates(unittest.TestCase):
    def test_never_yourself_inside_band_and_at_most_n(self):
        r = rows()
        got = P.candidate_rows(10, 30, 1150, r, seed="a")
        self.assertLessEqual(len(got), P.LIST_SIZE)
        for x in got:
            self.assertNotEqual(x["user_id"], 10)
            self.assertLessEqual(abs(x["level"] - 30), P.GHOST_LEVEL_BAND)

    def test_same_player_same_day_same_list(self):
        r = rows()
        self.assertEqual(P.candidate_rows(10, 30, 1150, r, seed="10:5"), P.candidate_rows(10, 30, 1150, list(reversed(r)), seed="10:5"))

    def test_closest_first(self):
        got = P.candidate_rows(10, 30, 1150, rows(), seed="x")
        keys = [P.closeness(30, 1150, x) for x in got]
        self.assertEqual(keys, sorted(keys))

    def test_min_level_and_empty(self):
        self.assertEqual(P.candidate_rows(1, 5, 1000, [{"user_id": 2, "name": "x", "level": 4, "rating": 1000}], min_level=10), [])
        self.assertEqual(P.candidate_rows(1, 5, 1000, [], seed="s"), [])


class Rating(unittest.TestCase):
    def test_stronger_ghost_pays_more_and_costs_less(self):
        self.assertGreater(P.rating_delta(True, 1000, 1400, 20), P.rating_delta(True, 1000, 1000, 20))
        self.assertLess(P.rating_delta(False, 1000, 1400, 20), P.rating_delta(False, 1000, 1000, 20))

    def test_never_below_one_and_k_scales(self):
        self.assertGreaterEqual(P.rating_delta(False, 3000, 100, 1, k=0.1), 1)
        self.assertGreater(P.rating_delta(True, 1000, 1000, 20, k=1.0), P.rating_delta(True, 1000, 1000, 20, k=0.5))

    def test_fair_at_equal_strength(self):
        self.assertEqual(P.rating_delta(True, 1200, 1200, 20), P.rating_delta(False, 1200, 1200, 20))


if __name__ == "__main__":
    unittest.main()
