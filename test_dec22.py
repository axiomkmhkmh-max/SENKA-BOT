"""dec22_patch: Zanpakutō rarity multiplies Reiatsu, Zanjutsu blows hit harder. Pure helpers + the wrapper (no database)."""
import asyncio
import copy
import random
import unittest

import engine as E
import data_zanpakuto as Z
import dec22_patch as P
from data_races import soft_stat

W = {"attack": 100, "crit": 0.0, "element": "light", "skills": [], "weapon_type": "melee"}


def fighter(blade=None, rei=400, zan=300, zmult=1.0):
    f = E.new_fighter("A", 100, {"zanjutsu": zan, "reiatsu": rei, "hakuda": 1, "hoho": 1, "kido": 1}, 1_000_000, 1500, W,
                      race="shinigami", zmult=zmult)
    f["blade"] = blade
    return f


def blow(att, kind):
    d = E.new_fighter("D", 100, {"zanjutsu": 1, "reiatsu": 1, "hakuda": 1, "hoho": 1, "kido": 1}, 50_000_000, 100, W)
    st = E.new_state(att, d, random.Random(3), duel_rules=False)
    st["cur"] = "a"
    E._deal(st, "a", 1.6 if kind == "hvy" else 1.0, random.Random(3), [], kind, allow_procs=False)
    return d["max_hp"] - d["hp"]


class Dec22(unittest.TestCase):
    def test_table_is_the_base_multiplier_table(self):
        self.assertEqual([P.REIATSU_BLADE_K[t] for t in range(1, 7)], [1.0, 1.2, 1.4, 1.6, 1.8, 2.0])

    def test_inv_soft_roundtrip(self):
        for v in (0, 50, 150, 200, 300, 450, 600, 1000, 2000, 10000):
            self.assertAlmostEqual(soft_stat(P.inv_soft(soft_stat(v))), soft_stat(v), places=6)

    def test_blade_k_by_tier(self):
        self.assertEqual(P.reiatsu_k(None), 1.0)
        self.assertEqual(P.reiatsu_k("kubikiri_orochi"), 1.0)            # Common
        self.assertEqual(P.reiatsu_k("wabisuke"), 1.2)                   # Rare
        self.assertEqual(P.reiatsu_k("senbonzakura"), 1.4)               # Epic
        self.assertEqual(P.reiatsu_k("benihime"), 1.6)                   # Legendary
        self.assertEqual(P.reiatsu_k("zanka_no_tachi"), 1.8)             # Mythic
        saved = copy.deepcopy(Z.BLADE_TIER)
        try:
            Z.BLADE_TIER["original_x"] = 6                               # a future Special blade
            self.assertEqual(P.reiatsu_k("original_x"), 2.0)
        finally:
            Z.BLADE_TIER.clear(); Z.BLADE_TIER.update(saved)

    def test_effective_reiatsu_scales_exactly(self):
        for blade, k in (("wabisuke", 1.2), ("benihime", 1.6), ("zanka_no_tachi", 1.8)):
            for rei in (100, 400, 1500):
                f = fighter(blade, rei=rei)
                before = E.eff(f, "reiatsu")
                P.boost_fighter(f)
                self.assertAlmostEqual(E.eff(f, "reiatsu"), before * k, places=6)

    def test_reiatsu_pool_grows_and_no_blade_keeps_it(self):
        f = fighter("zanka_no_tachi", rei=400)
        P.boost_fighter(f)
        self.assertGreater(f["max_re"], 1500)
        self.assertEqual(f["re"], f["max_re"])
        g = fighter(None, rei=400)
        P.boost_fighter(g)
        self.assertEqual(g["max_re"], 1500)
        self.assertAlmostEqual(E.eff(g, "reiatsu"), soft_stat(400))

    def test_zanjutsu_plain_and_heavy_both_higher_ratio_kept(self):
        base_a, base_h = blow(fighter(), "atk"), blow(fighter(), "hvy")
        f = fighter()
        P.boost_fighter(f)
        new_a, new_h = blow(f, "atk"), blow(f, "hvy")
        self.assertGreater(new_a, base_a)
        self.assertGreater(new_h, base_h)
        self.assertAlmostEqual(new_h / new_a, base_h / base_a, delta=0.02)

    def test_wrapper_boosts_once(self):
        async def orig(ch, name=None):
            return fighter("benihime")
        w = P._wrap_build(orig)
        f = asyncio.run(w({}, None))
        self.assertAlmostEqual(f["zmult"], P.ZAN_DMG_K)
        self.assertTrue(f["_dec22"])
        P.boost_fighter  # a second call through the wrapper on a marked fighter does nothing

        async def orig2(ch, name=None):
            return f
        f2 = asyncio.run(P._wrap_build(orig2)({}, None))
        self.assertAlmostEqual(f2["zmult"], P.ZAN_DMG_K)

    def test_wrapper_survives_a_broken_fighter(self):
        async def orig(ch, name=None):
            return {"blade": "benihime"}                                  # no stats: boost fails, the fighter is returned as is
        f = asyncio.run(P._wrap_build(orig)({}, None))
        self.assertEqual(f["blade"], "benihime")


if __name__ == "__main__":
    unittest.main()
