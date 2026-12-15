"""dec24_cardwheel: the Kidō Card Wheel. Pure helpers only (no database, no Telegram)."""
import random
import unittest

import data_items as I
import dec24_cardwheel as W


class Dec24CardWheel(unittest.TestCase):
    def test_catalog_has_every_card(self):
        idx = W.card_index()
        self.assertEqual(len(idx), 198)
        for b in W.BRANCHES:
            for n in range(1, 100):
                self.assertIn((b, n), idx, (b, n))

    def test_bands_cover_all_points_and_are_monotonic(self):
        last_lo = 0
        for pts in range(0, 200):
            lo, hi = W.prize_band(pts)
            self.assertTrue(1 <= lo <= hi <= 99, (pts, lo, hi))
            self.assertGreaterEqual(lo, last_lo, pts)       # more points never lower the band
            last_lo = lo

    def test_default_bands_for_the_headline_stakes(self):
        mythic = {"rarity": "Mythic"}
        self.assertEqual(W.prize_band(W.stake_points(mythic, 1)), (20, 39))
        self.assertEqual(W.prize_band(W.stake_points(mythic, 2)), (40, 59))
        self.assertEqual(W.prize_band(W.stake_points(mythic, 5)), (60, 79))
        self.assertEqual(W.prize_band(W.stake_points(mythic, 10)), (80, 99))
        self.assertEqual(W.prize_band(W.stake_points({"rarity": "Epic"}, 1)), (1, 19))

    def test_pick_card_is_the_right_branch_and_inside_the_band(self):
        rng = random.Random(5)
        for branch in W.BRANCHES:
            for pts in (0, 1, 3, 8, 16, 40, 80, 500):
                lo, hi = W.prize_band(pts)
                for _ in range(20):
                    cid = W.pick_card(branch, pts, rng)
                    e = I.ALL[cid]["effect"]
                    self.assertEqual(I.ALL[cid]["category"], "kido_card")
                    self.assertEqual(e["branch"], branch)
                    self.assertTrue(lo <= e["num"] <= hi, (branch, pts, e["num"]))

    def test_top_stake_pays_legendary_cards(self):
        cid = W.pick_card("bak", 80, random.Random(1))
        self.assertEqual(I.ALL[cid]["rarity"], "Legendary")

    def test_stakeable_rules(self):
        self.assertTrue(W.stakeable({"rarity": "Mythic", "category": "relic"}))              # Mythic is allowed here (not tradeable, still fine)
        self.assertTrue(W.stakeable({"rarity": "Epic", "category": "potion"}))
        self.assertFalse(W.stakeable({"rarity": "Rare", "category": "potion"}))            # too common
        self.assertFalse(W.stakeable({"rarity": "Mythic", "category": "accessory"}))        # gear is never staked
        self.assertFalse(W.stakeable({"rarity": "Mythic", "category": "key"}))
        self.assertFalse(W.stakeable({"rarity": "Mythic", "category": "relic", "special": True}))
        self.assertFalse(W.stakeable({"rarity": "Mythic", "category": "kido_card"}))       # a card cannot buy a card
        self.assertFalse(W.stakeable(None))

    def test_catalog_has_mythic_items_to_stake(self):
        mythic = [x for x in I.ALL.values() if W.stakeable(x) and x["rarity"] == "Mythic"]
        self.assertGreaterEqual(len(mythic), 5)

    def test_offered_counts(self):
        self.assertEqual(W.offered_counts(1), [1])
        self.assertEqual(W.offered_counts(4), [1, 2, 3, 4])
        self.assertEqual(W.offered_counts(50), [1, 2, 3, 5, 10])
        self.assertEqual(W.offered_counts(0), [])
        self.assertTrue(all(n <= W.MAX_STAKE for n in W.offered_counts(999)))

    def test_win_rate_follows_the_knob(self):
        rng = random.Random(11)
        wins = sum(W.spin_wins(rng) for _ in range(4000))
        self.assertTrue(0.45 < wins / 4000 < 0.55, wins)

    def test_knobs_are_sane(self):
        self.assertEqual(W.WIN_P, 0.5)
        self.assertGreater(W.MAX_STAKE, 0)
        self.assertGreater(W.DAILY_CAP, 0)
        self.assertEqual(W.PRIZE_BANDS[-1][0], 0)     # the last band always catches a small stake


if __name__ == "__main__":
    unittest.main()
