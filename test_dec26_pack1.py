"""Dec 26 batch 1: pure checks of the dispatch bonus odds and the wheel pity counter (no MongoDB / Telegram)."""
import random
import unittest

import dec26_pack1 as P


class DispatchBonus(unittest.TestCase):
    def test_short_missions_never_bonus(self):
        for h in (1, 2, 3):
            self.assertEqual(P.dispatch_bonus_chance(h, "Mythic"), 0.0)

    def test_longer_is_better(self):
        a, b, c = (P.dispatch_bonus_chance(h, "Rare") for h in (4, 8, 12))
        self.assertLess(a, b)
        self.assertLess(b, c)

    def test_rarity_helps_and_cap_holds(self):
        self.assertLess(P.dispatch_bonus_chance(12, "Common"), P.dispatch_bonus_chance(12, "Mythic"))
        self.assertLessEqual(P.dispatch_bonus_chance(12, "Mythic", k=100), P.BONUS_CAP)

    def test_off_switch(self):
        self.assertEqual(P.dispatch_bonus_chance(12, "Mythic", k=0), 0.0)
        self.assertIsNone(P.dispatch_bonus_roll(12, "Mythic", random.Random(1), k=0))

    def test_pool_matches_special_key_inputs(self):
        self.assertEqual(P.dispatch_bonus_pool(12)[0], "relic")
        self.assertEqual(P.dispatch_bonus_pool(4)[0], "material")
        for _cat, idxs in (P.dispatch_bonus_pool(4), P.dispatch_bonus_pool(12)):
            self.assertTrue(all(i >= 3 for i in idxs))  # Epic or better: what the special keys ask for

    def test_rate_is_close_to_the_chance(self):
        rng = random.Random(7)
        n = 20000
        hits = sum(1 for _ in range(n) if P.dispatch_bonus_roll(12, "Rare", rng))
        self.assertAlmostEqual(hits / n, P.dispatch_bonus_chance(12, "Rare"), delta=0.01)


class WheelPity(unittest.TestCase):
    def test_forced_only_at_the_limit(self):
        self.assertFalse(P.pity_forced(0, 25))
        self.assertFalse(P.pity_forced(23, 25))
        self.assertTrue(P.pity_forced(24, 25))
        self.assertTrue(P.pity_forced(99, 25))

    def test_zero_turns_it_off(self):
        self.assertFalse(P.pity_forced(10 ** 6, 0))

    def test_rare_resets_and_plain_counts(self):
        for pid in P.RARE_WHEEL_IDS:
            self.assertEqual(P.pity_after(17, pid), 0)
        self.assertEqual(P.pity_after(17, "coins_s"), 18)

    def test_a_rare_is_guaranteed_within_the_limit(self):
        from data_extras import WHEEL  # pure data module of the repo
        rng = random.Random(3)
        weights = [w[1] for w in WHEEL]
        for _ in range(300):
            count, gap, worst = 0, 0, 0
            for _spin in range(400):
                pid = rng.choices(WHEEL, weights)[0][0]
                if P.pity_forced(count, 25) and pid not in P.RARE_WHEEL_IDS:
                    pid = "relic"
                gap = 0 if pid in P.RARE_WHEEL_IDS else gap + 1
                worst = max(worst, gap)
                count = P.pity_after(count, pid)
            self.assertLessEqual(worst, 24)


if __name__ == "__main__":
    unittest.main()
