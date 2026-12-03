"""Race awakening (pure rules), the guild-quest board bands, the tower season and the solo raid bonus."""
import random
import unittest

import data_awaken as A
import data_guildquest as G
from config import GAME_DEFAULTS
from data_races import RACES


class Awakening(unittest.TestCase):
    def test_every_race_has_three_stages(self):
        for r in RACES:
            self.assertEqual(len(A.PATHS[r]), A.AWAKEN_MAX, r)

    def test_bonus_is_cumulative(self):
        for r in RACES:
            prev = 0
            for s in range(0, 4):
                b = A.awaken_bonus(r, s)
                tot = sum(v for k, v in b.items() if k in ("dmg", "def", "hp"))
                self.assertGreaterEqual(tot, prev - 1e-9, r)
                prev = tot
        self.assertEqual(A.awaken_bonus("quincy", 0), {})

    def test_merge_on_evo(self):
        m = A.merge_with_evo({"dmg": 0.1, "sig_cd": 3, "cero_mult": 1.2}, {"dmg": 0.1, "sig_cd": 2, "cero_mult": 1.25})
        self.assertAlmostEqual(m["dmg"], 0.2)
        self.assertEqual(m["sig_cd"], 2)
        self.assertAlmostEqual(m["cero_mult"], 1.5)

    def test_next_requirement(self):
        self.assertEqual(A.next_requirement({})[0], 1)
        self.assertEqual(A.next_requirement({"rawake": 2})[0], 3)
        self.assertIsNone(A.next_requirement({"rawake": 3}))
        self.assertEqual(A.awaken_stage({"rawake": "x"}), 0)


class Board(unittest.TestCase):
    def test_sorted_and_always_has_S(self):
        for seed in range(300):
            offs = [G.SLOT_OFFSETS[i][0] + random.Random(seed).randint(0, G.SLOT_OFFSETS[i][1] - G.SLOT_OFFSETS[i][0]) for i in range(5)]
            self.assertEqual(offs, sorted(offs))
        hi = G.SLOT_OFFSETS[-1]
        self.assertEqual(G.rank_of(hi[0]), 6)
        self.assertEqual(G.rank_of(G.SLOT_OFFSETS[-2][1]), 5)
        for a, b in zip(G.SLOT_OFFSETS, G.SLOT_OFFSETS[1:]):
            self.assertLess(a[1], b[0])


class Settings(unittest.TestCase):
    def test_keys(self):
        self.assertGreater(GAME_DEFAULTS["abyss_solo_k"], 1.0)
        self.assertLess(GAME_DEFAULTS["abyss_solo_k"], 1.3)
        self.assertGreater(GAME_DEFAULTS["tower_reset_days"], 0)

    def test_tower_season(self):
        from data_extras import tower_season
        st = {"tower_reset_days": 30}
        s1, left = tower_season(st, 0)
        self.assertEqual((s1, left), (0, 30))
        s2, _ = tower_season(st, 31 * 86400)
        self.assertEqual(s2, 1)
        self.assertEqual(tower_season({"tower_reset_days": 0}), (0, 0))


if __name__ == "__main__":
    unittest.main()
