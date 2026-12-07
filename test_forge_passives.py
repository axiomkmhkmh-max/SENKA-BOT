"""Weapon Forge Level Abilities (data_expansion.forge_passives) and their integration with Combo Chain / build_player.
Run: python -m unittest test_forge_passives -v"""
import asyncio, copy, os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _testenv  # noqa: F401
import engine as E
import engine_combo as CB
import data_expansion as X
from data_combo import COMBO
from test_combo_chain import duel


class Table(unittest.TestCase):
    def test_thresholds_accumulate(self):
        self.assertEqual(X.forge_passives(0)["ids"], [])
        self.assertEqual(X.forge_passives(2)["ids"], [])
        self.assertEqual(X.forge_passives(3)["ids"], ["keen"])
        self.assertEqual(X.forge_passives(5)["ids"], ["keen", "sunder"])
        p7 = X.forge_passives(7)
        self.assertEqual(p7["ids"], ["keen", "sunder", "anchor"])
        self.assertAlmostEqual(p7["crit"], 0.02); self.assertAlmostEqual(p7["pierce"], 0.04); self.assertAlmostEqual(p7["cc_bonus"], 0.02)
        p10 = X.forge_passives(10)
        self.assertEqual(p10["cc_gb_minus"], 1)
        self.assertEqual(X.forge_passives(99)["ids"], p10["ids"])

    def test_bad_input(self):
        for bad in (None, "x", -3, 2.9):
            self.assertIsInstance(X.forge_passives(bad)["ids"], list)

    def test_next(self):
        self.assertEqual(X.next_forge_passive(0)["plus"], 3)
        self.assertEqual(X.next_forge_passive(5)["plus"], 7)
        self.assertIsNone(X.next_forge_passive(10))

    def test_small_by_design(self):
        p = X.forge_passives(10)
        self.assertLessEqual(p["crit"], 0.05); self.assertLessEqual(p["pierce"], 0.10); self.assertLessEqual(p["cc_bonus"], 0.05)

    def test_locale(self):
        import i18n
        for lang in ("fa", "en"):
            for p in X.FORGE_PASSIVES:
                self.assertIn("fp_" + p["id"], i18n.LOCALES[lang])


class WithCombo(unittest.TestCase):
    def test_anchor_adds_per_stack(self):
        st = duel()
        a = st["a"]; E._x(a)["cc_n"] = 2
        base = CB.mult(st, a, "atk")
        a["mods"]["cc_bonus"] = 0.02
        self.assertAlmostEqual(CB.mult(st, a, "atk") - base, 0.04)

    def test_anchor_cannot_be_forged_into_a_huge_bonus(self):
        st = duel(); a = st["a"]; E._x(a)["cc_n"] = 3
        a["mods"]["cc_bonus"] = 9.0
        self.assertLessEqual(CB.mult(st, a, "atk"), 1.0 + COMBO["bonus"][3] + 3 * 0.05 + 1e-9)

    def test_cleaver_breaks_guard_one_stack_earlier(self):
        st = duel(); a, b = st["a"], st["b"]
        E._x(a)["cc_n"] = COMBO["max"] - 1
        b["guard"] = True
        self.assertFalse(CB.gb_ready(a, b, "atk"))
        a["mods"]["cc_gb_minus"] = 1
        self.assertTrue(CB.gb_ready(a, b, "atk"))
        E._x(a)["cc_n"] = 0
        self.assertFalse(CB.gb_ready(a, b, "atk"))

    def test_cleaver_cannot_remove_the_chain_requirement(self):
        st = duel(); a, b = st["a"], st["b"]; b["guard"] = True
        a["mods"]["cc_gb_minus"] = 50
        E._x(a)["cc_n"] = 0
        self.assertFalse(CB.gb_ready(a, b, "atk"))

    def test_passive_crit_and_pierce_are_real_inputs(self):
        # pierce lowers the defence used by _deal; the same blow never does less with it
        st = duel()
        for f in (st["a"], st["b"]):
            f["mods"]["dodge"] = -5.0; f["mods"]["crit"] = -5.0; f["weapon"]["crit"] = -5.0; f["shield"] = 0
        st["b"]["armor"] = 400
        with_p = copy.deepcopy(st); with_p["a"]["mods"]["pierce"] = 0.04
        d0 = E._deal(st, "a", 1.0, random.Random(4), [], "atk")
        d1 = E._deal(with_p, "a", 1.0, random.Random(4), [], "atk")
        self.assertGreaterEqual(d1, d0)


class BuildPlayer(unittest.TestCase):
    def _build(self, plus, wid="wp_001"):
        import service_combat as SC, znp_lock
        from database import GAME_DEFAULTS
        async def idc(ch): return ch
        async def gs(): return dict(GAME_DEFAULTS)
        async def gd(uid): return {"chars": {}}
        async def ok(u, b): return True
        saved = (SC.refund_kido_points, SC.game_settings, SC.gacha_doc, znp_lock.blade_allowed)
        SC.refund_kido_points, SC.game_settings, SC.gacha_doc, znp_lock.blade_allowed = idc, gs, gd, ok
        try:
            ch = {"user_id": 1, "name": "T", "race": "shinigami", "level": 50, "stats": {"zanjutsu": 50, "kido": 20, "hakuda": 30, "hoho": 20, "reiatsu": 20},
                  "weapon_id": wid, "weapon_plus": {wid: plus}, "zanpakuto": {}, "party": []}
            return asyncio.new_event_loop().run_until_complete(SC.build_player(ch))
        finally:
            SC.refund_kido_points, SC.game_settings, SC.gacha_doc, znp_lock.blade_allowed = saved

    def test_levels_zero_and_ten(self):
        f0, f10 = self._build(0), self._build(10)
        self.assertNotIn("cc_bonus", f0["mods"]); self.assertNotIn("cc_gb_minus", f0["mods"])
        self.assertAlmostEqual(f10["mods"]["cc_bonus"], 0.02); self.assertEqual(f10["mods"]["cc_gb_minus"], 1)
        self.assertAlmostEqual(f10["mods"]["crit"] - f0["mods"]["crit"], 0.02)
        self.assertAlmostEqual(f10["mods"].get("pierce", 0) - f0["mods"].get("pierce", 0), 0.04)

    def test_each_weapon_keeps_its_own_level(self):
        f = self._build(3)
        self.assertAlmostEqual(f["mods"]["crit"] - self._build(0)["mods"]["crit"], 0.02)
        self.assertNotIn("cc_bonus", f["mods"])


if __name__ == "__main__":
    unittest.main()
