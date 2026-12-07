"""Dungeon Elite Challenge Mode (data_expansion.ELITE, service_dungeonshop.award_elite_bonus, pve_start scaling).
Run: python -m unittest test_elite_dungeon -v"""
import asyncio, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _testenv  # noqa: F401
import data_expansion as X
import engine_combo as CB
import engine as E
from test_combo_chain import fighter


def run(c):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(c)
    finally:
        loop.close()


class Bonus(unittest.TestCase):
    def setUp(self):
        import service_dungeonshop as DS
        self.DS = DS
        self.counters, self.dp = {}, {"dp": 0}
        self._b, self._c, self._g = DS.bump_counter, DS.col, DS.game_settings

        async def bump(key, n, cap):
            cur = self.counters.get(key, 0)
            if cur + n > cap:
                return False
            self.counters[key] = cur + n
            return True

        class Col:
            async def update_one(inner, q, upd):
                self.dp["dp"] += upd["$inc"]["dp"]
        async def gs(): return {}
        DS.bump_counter, DS.col, DS.game_settings = bump, lambda name: Col(), gs

    def tearDown(self):
        self.DS.bump_counter, self.DS.col, self.DS.game_settings = self._b, self._c, self._g

    def dg(self, **kw):
        return {"id": "dg_x", "diff": "hard", "stage": 3, "total": 3, "elite": True, **kw}

    def test_once_per_dungeon_per_day(self):
        first = run(self.DS.award_elite_bonus(1, self.dg()))
        self.assertGreater(first, 0)
        self.assertEqual(run(self.DS.award_elite_bonus(1, self.dg())), 0)  # repeated settlement pays nothing more
        self.assertEqual(self.dp["dp"], first)

    def test_other_dungeon_and_other_player_independent(self):
        a = run(self.DS.award_elite_bonus(1, self.dg()))
        b = run(self.DS.award_elite_bonus(1, self.dg(id="dg_y")))
        c = run(self.DS.award_elite_bonus(2, self.dg()))
        self.assertTrue(a > 0 and b > 0 and c > 0)

    def test_non_elite_pays_nothing(self):
        self.assertEqual(run(self.DS.award_elite_bonus(1, self.dg(elite=False))), 0)
        self.assertEqual(self.dp["dp"], 0)

    def test_bonus_is_share_of_normal_and_capped_by_daily_dp(self):
        base = self.DS.dp_for_clear(self.dg())
        got = run(self.DS.award_elite_bonus(1, self.dg()))
        self.assertEqual(got, max(1, int(base * X.ELITE["dp_bonus"])))
        self.counters.clear()
        self.counters["dp:1:" + __import__("data_world").day_id()] = 10 ** 9  # daily DP cap already used
        self.assertEqual(run(self.DS.award_elite_bonus(1, self.dg(id="dg_z"))), 0)


class Rules(unittest.TestCase):
    def test_elite_enemy_chains_normal_enemy_does_not(self):
        w = fighter("W"); w["foe"] = "pve"
        self.assertFalse(CB.active(w))
        w["cc"] = True
        self.assertTrue(CB.active(w))

    def test_elite_enemy_chain_builds_in_fight(self):
        import random
        p, w = fighter("P"), fighter("W"); w["foe"] = "pve"; w["cc"] = True
        for f in (p, w):
            f["mods"]["dodge"] = -5.0; f["weapon"]["crit"] = -5.0; f["mods"]["crit"] = -5.0; f["hp"] = f["max_hp"] = 10 ** 9
        st = E.new_state(p, w, random.Random(1)); st["dist"] = 0
        for act in ("atk", "hvy"):
            st["cur"] = "b"; st["done"] = False
            E.do_action(st, act, random.Random(3))
        self.assertEqual(CB.stacks(st["b"]), 2)

    def test_scale_constants_sane(self):
        self.assertTrue(1.0 < X.ELITE["scale"] <= 1.5)
        self.assertLessEqual(X.ELITE["dp_bonus"], 0.5)

    def test_combo_with_world_modifier_scale_is_multiplicative_only_via_dungeon(self):
        # dungeons are 'fixed' (no world-event scaling, service_combat.pve_start), so elite scale is the only extra factor
        import inspect, service_combat
        src = inspect.getsource(service_combat.pve_start)
        self.assertIn("ELITE", src)
        self.assertIn("not tower and not fixed_dg", src)

    def test_locale(self):
        import i18n
        for lang in ("fa", "en"):
            for k in ("elite_btn", "elite_dp"):
                self.assertIn(k, i18n.LOCALES[lang])


if __name__ == "__main__":
    unittest.main()
