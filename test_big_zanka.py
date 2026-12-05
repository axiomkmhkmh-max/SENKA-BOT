import _testenv  # noqa: F401
"""Ryūjin Jakka (zanka_no_tachi): Shikai and Bankai light a scorch on the foe that ticks every turn and cannot be cleansed."""
import _isolate  # noqa: E402

setUpModule, tearDownModule = _isolate.set_up, _isolate.tear_down

import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import data_zanka as ZK
import engine as E
from i18n import t


def _pair(blade="zanka_no_tachi", race="shinigami", foe_kind="pve", pvp=False, level=300):
    st = {"zanjutsu": 800, "kido": 300, "hakuda": 600, "hoho": 400, "reiatsu": 700}
    a = E.new_fighter("A", level, st, 200000, 5000, {"attack": 900, "crit": 0.0, "element": "fire", "skills": [], "weapon_type": "melee"}, race=race)
    a["blade"] = blade
    b = E.new_fighter("B", 300, st, 2_000_000, 1000, {"attack": 100, "crit": 0.0, "element": "water", "skills": [], "weapon_type": "melee"}, race="human")
    if foe_kind == "boss":
        b["foe"] = "boss"
    elif foe_kind == "pve":
        b["wild"] = True
    state = E.new_state(a, b, random.Random(3), pvp=pvp)
    state["cur"], state["awaiting"], state["dist"] = "a", True, 1
    return state, a, b


def _scorch(b, key="scorch"):
    return next((x for x in b["fx"] if x["k"] == key), None)


class Scorch(unittest.TestCase):
    def _bankai(self, **kw):
        state, a, b = _pair(**kw)
        a["form"].update(on=2, left=4)
        ev = []
        E._zanka_scorch(state, "a", 2, ev)
        return state, a, b, ev

    def test_bankai_lights_a_strong_scorch(self):
        state, a, b, ev = self._bankai()
        x = _scorch(b)
        self.assertIsNotNone(x)
        self.assertEqual(x["t"], 4)
        self.assertAlmostEqual(x["p"], ZK.SCORCH[2]["pve"])
        self.assertTrue(any(e["k"] == "fx" and e["fx"] == "scorch" for e in ev))

    def test_scorch_ticks_for_a_share_of_the_pool_each_foe_turn(self):
        state, a, b, _ = self._bankai()
        hp0, total, healed = b["hp"], 0, 0
        for turn in range(4):
            state["cur"] = "b"
            evs, _skipped = E.start_turn(state, random.Random(1))
            ticks = [e for e in evs if e["k"] == "dot" and e["fx"] == "scorch"]
            self.assertEqual(len(ticks), 1, turn)
            total += ticks[0]["n"]
            healed += sum(e["n"] for e in evs if e["k"] == "heal")  # the foe's own natural recovery between ticks
        self.assertEqual(hp0 - b["hp"], total - healed)
        self.assertGreater(total, 0.35 * hp0)          # four ticks take well over a third of an ordinary foe
        self.assertIsNone(_scorch(b))                   # and it is over when the form is

    def test_boss_and_pvp_take_less(self):
        _, _, b_pve, _ = self._bankai(foe_kind="pve")
        _, _, b_boss, _ = self._bankai(foe_kind="boss")
        st, a, b_pvp = _pair(foe_kind="player", pvp=True)
        a["form"].update(on=2, left=4)
        E._zanka_scorch(st, "a", 2, [])
        self.assertLess(_scorch(b_boss)["p"], _scorch(b_pve)["p"])
        self.assertLess(_scorch(b_pvp)["p"], _scorch(b_pve)["p"])
        self.assertAlmostEqual(_scorch(b_boss)["p"], ZK.SCORCH[2]["boss"])
        self.assertAlmostEqual(_scorch(b_pvp)["p"], ZK.SCORCH[2]["pvp"])

    def test_shikai_is_lighter_than_bankai(self):
        state, a, b = _pair()
        E._zanka_scorch(state, "a", 1, [], turns=ZK.SHIKAI_TURNS)
        x = _scorch(b, "scorch_s")
        self.assertAlmostEqual(x["p"], ZK.SCORCH[1]["pve"])
        self.assertEqual(x["t"], ZK.SHIKAI_TURNS)
        self.assertIsNone(_scorch(b))   # the Shikai flame is not the Bankai scorch
        self.assertLess(ZK.SCORCH[1]["pve"], ZK.SCORCH[2]["pve"])

    def test_other_blades_and_races_get_nothing(self):
        for blade, race in (("zangetsu", "shinigami"), ("zanka_no_tachi", "human"), (None, "shinigami")):
            state, a, b = _pair(blade=blade, race=race)
            a["form"].update(on=2, left=4)
            E._zanka_scorch(state, "a", 2, [])
            self.assertIsNone(_scorch(b), (blade, race))

    def test_cleanse_does_not_remove_it(self):
        state, a, b, _ = self._bankai()
        b["fx"] = [e for e in b["fx"] if e["k"] not in E.DOT and e["k"] not in ("fear", "weaken", "shock")]  # the engine's cleanse filter
        self.assertIsNotNone(_scorch(b))

    def test_relighting_keeps_the_stronger_share(self):
        state, a, b, _ = self._bankai()
        E._zanka_scorch(state, "a", 1, [], turns=ZK.SHIKAI_TURNS)   # Shikai after Bankai: a separate, light flame
        x = _scorch(b)
        self.assertAlmostEqual(x["p"], ZK.SCORCH[2]["pve"])
        self.assertEqual(x["t"], 4)                                # Bankai's burn is not stretched to the whole fight
        E._zanka_scorch(state, "a", 2, [])
        self.assertEqual(len([e for e in b["fx"] if e["k"] == "scorch"]), 1)

    def test_a_dead_foe_is_not_burned_and_no_form_no_scorch(self):
        state, a, b = _pair()
        a["form"].update(on=2, left=4)
        b["hp"] = 0
        E._zanka_scorch(state, "a", 2, [])
        self.assertIsNone(_scorch(b))
        state, a, b = _pair()
        a["form"].update(on=0, left=0)
        E._zanka_scorch(state, "a", 2, [])
        self.assertIsNone(_scorch(b))

    def test_release_button_applies_it(self):
        state, a, b = _pair()
        a["re"] = a["max_re"]
        a["x"] = a.get("x") or {}
        a["x"]["gauge"] = E.GAUGE["full"]
        self.assertTrue(E.can(a, "gx"))
        ev = E.do_action(state, "gx", random.Random(2))
        self.assertIsNotNone(_scorch(b))
        self.assertTrue(any(e.get("fx") == "scorch" for e in ev if e["k"] == "fx"))

    def test_shikai_button_applies_the_light_flame(self):
        state, a, b = _pair()
        a["re"] = a["max_re"]
        E.sk_run(state, "a", [])
        self.assertIsNotNone(_scorch(b, "scorch_s"))
        self.assertIsNone(_scorch(b))

    def test_texts_exist_in_both_languages(self):
        for lang in ("fa", "en"):
            for k in ("fx_scorch", "fx_scorch_s"):
                self.assertNotEqual(t(lang, k), k)


if __name__ == "__main__":
    unittest.main()
