"""Combo Chain and Guard-Break (engine_combo / data_combo). Pure engine tests, no database.
Run: python -m unittest test_combo_chain -v"""
import copy, json, os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
import engine_combo as CB
from data_combo import COMBO
from data_misc import DUEL

W = {"attack": 100, "crit": 0.0, "element": "light", "skills": [], "weapon_type": "melee"}


def fighter(name, level=60, zan=300, hakuda=100, hp=40000, re=3000, race="shinigami"):
    stats = {"zanjutsu": zan, "kido": 5, "hakuda": hakuda, "hoho": 20, "reiatsu": 20}
    return E.new_fighter(name, level, stats, hp, re, W, race=race)


def duel(seed=1):
    a, b = fighter("A"), fighter("B")
    st = E.new_state(a, b, random.Random(seed), pvp=True)
    st["cur"] = "a"
    st["dist"] = 0  # contact: blows land instead of the turn closing the gap
    return st


def act(st, side, action, seed=7, dodge=False):
    st["cur"] = side
    st["done"] = False
    return E.do_action(st, action, random.Random(seed))


class Chain(unittest.TestCase):
    def setUp(self):
        for s in ("a", "b"):  # make blows deterministic: no dodge, no crit
            pass

    def _no_luck(self, st):
        for f in (st["a"], st["b"]):
            f["mods"]["dodge"] = -5.0
            f["weapon"]["crit"] = -5.0
            f["mods"]["crit"] = -5.0
            f["hp"] = f["max_hp"] = 10 ** 9

    def test_variety_builds_repeat_does_not(self):
        st = duel(); self._no_luck(st)
        act(st, "a", "atk")
        self.assertEqual(CB.stacks(st["a"]), 1)
        act(st, "a", "atk")
        self.assertEqual(CB.stacks(st["a"]), 1)  # same action: no new stack
        act(st, "a", "hvy")
        self.assertEqual(CB.stacks(st["a"]), 2)

    def test_cap_at_max(self):
        st = duel(); self._no_luck(st)
        st["a"]["x"] = None
        E._x(st["a"])["cc_n"] = COMBO["max"]
        E._x(st["a"])["cc_last"] = "zz"
        act(st, "a", "atk")
        self.assertEqual(CB.stacks(st["a"]), COMBO["max"])

    def test_bonus_applies_once(self):
        st = duel(); self._no_luck(st)
        self.assertEqual(CB.mult(st, st["a"], "atk"), 1.0)
        E._x(st["a"])["cc_n"] = 2
        self.assertAlmostEqual(CB.mult(st, st["a"], "atk"), 1.0 + COMBO["bonus"][2])
        self.assertEqual(CB.mult(st, st["a"], "counter"), 1.0)  # counters / echoes / dots never use the chain
        self.assertEqual(CB.mult(st, st["a"], "dot"), 1.0)

    def test_chain_increases_damage_not_beyond_hit_cap(self):
        base = duel(); self._no_luck(base)
        hi = copy.deepcopy(base)
        E._x(hi["a"])["cc_n"] = 3
        for st in (base, hi):
            st["b"]["hp"] = st["b"]["max_hp"]
        e1, e2 = [], []
        d1 = E._deal(base, "a", 1.0, random.Random(3), e1)
        d2 = E._deal(hi, "a", 1.0, random.Random(3), e2)
        self.assertGreaterEqual(d2, d1)
        self.assertLessEqual(d2, int(E.duel_cap_hp(hi) * DUEL["hit_cap"] * 3.0))

    def test_whiff_breaks_chain(self):
        st = duel(); self._no_luck(st)
        E._x(st["a"])["cc_n"], E._x(st["a"])["cc_last"] = 2, "atk"
        st["b"]["mods"]["dodge"] = 5.0
        st["a"]["mods"]["dodge"] = -5.0
        ev = act(st, "a", "hvy")
        if any(e["k"] == "dodge" for e in ev):
            self.assertEqual(CB.stacks(st["a"]), 0)
            self.assertTrue(any(e["k"] == "cc_lost" for e in ev))

    def test_movement_does_not_break_chain(self):
        st = duel(); self._no_luck(st)
        E._x(st["a"])["cc_n"] = 2
        act(st, "a", "mvs")
        self.assertEqual(CB.stacks(st["a"]), 2)

    def test_crit_interrupt(self):
        f = fighter("X")
        E._x(f)["cc_n"] = 2
        ev = []
        CB.interrupt(f, ev)
        self.assertEqual(CB.stacks(f), 0)
        self.assertEqual(ev[0]["k"], "cc_lost")

    def test_pve_enemy_and_boss_do_not_chain(self):
        p, w = fighter("P"), fighter("W")
        w["foe"] = "pve"
        self.assertTrue(CB.active(p))
        self.assertFalse(CB.active(w))
        w["cc"] = True  # elite mode flag
        self.assertTrue(CB.active(w))
        boss = fighter("B"); boss["foe"] = "boss"; boss["cc"] = True
        self.assertFalse(CB.active(boss))

    def test_json_roundtrip_keeps_chain(self):
        st = duel(); self._no_luck(st)
        act(st, "a", "atk"); act(st, "a", "hvy")
        back = json.loads(json.dumps(st))
        self.assertEqual(CB.stacks(back["a"]), 2)

    def test_old_battle_without_keys(self):
        st = duel()
        st["a"]["x"] = {"flash": 0}  # a battle saved before the pack: lazy defaults
        self.assertEqual(CB.stacks(st["a"]), 0)
        self._no_luck(st)
        act(st, "a", "atk")
        self.assertEqual(CB.stacks(st["a"]), 1)

    def test_disabled_flag(self):
        COMBO["enabled"] = False
        try:
            st = duel(); self._no_luck(st)
            act(st, "a", "atk"); act(st, "a", "hvy")
            self.assertEqual(CB.stacks(st["a"]), 0)
            self.assertEqual(CB.mult(st, st["a"], "atk"), 1.0)
        finally:
            COMBO["enabled"] = True


class GuardBreak(unittest.TestCase):
    def _setup(self):
        st = duel()
        for f in (st["a"], st["b"]):
            f["mods"]["dodge"] = -5.0
            f["weapon"]["crit"] = -5.0
            f["mods"]["crit"] = -5.0
        st["a"]["x"] = None; E._x(st["a"])
        st["a"]["shield"] = st["b"]["shield"] = 0  # the duel's opening barrier would soak the whole blow
        st["b"]["guard"] = True
        return st

    def test_heavy_breaks_guard_and_locks(self):
        st = self._setup()
        ev = []
        E._deal(st, "a", 1.0, random.Random(5), ev, "hvy")
        self.assertFalse(st["b"]["guard"])
        self.assertTrue(any(e["k"] == "cc_break" for e in ev))
        self.assertFalse(E.can(st["b"], "df"))
        self.assertTrue(E.can(st["b"], "atk"))

    def test_plain_blow_does_not_break(self):
        st = self._setup()
        ev = []
        E._deal(st, "a", 1.0, random.Random(5), ev, "atk")
        self.assertTrue(st["b"]["guard"])
        self.assertFalse(any(e["k"] == "cc_break" for e in ev))

    def test_full_chain_breaks_guard(self):
        st = self._setup()
        E._x(st["a"])["cc_n"] = COMBO["max"]
        ev = []
        E._deal(st, "a", 1.0, random.Random(5), ev, "atk")
        self.assertTrue(any(e["k"] == "cc_break" for e in ev))

    def test_break_blow_ignores_guard_halving(self):
        guarded, broken = self._setup(), self._setup()
        guarded["b"]["guard"] = True
        d_plain = E._deal(guarded, "a", 1.0, random.Random(9), [], "atk")
        d_break = E._deal(broken, "a", 1.0, random.Random(9), [], "hvy")
        self.assertGreater(d_break, d_plain)

    def test_lock_expires_after_one_own_action(self):
        st = self._setup()
        E._deal(st, "a", 1.0, random.Random(5), [], "hvy")
        self.assertFalse(E.can(st["b"], "df"))
        act(st, "b", "atk")  # b acts (cannot Guard); the lock ticks down
        self.assertTrue(E.can(st["b"], "df"))

    def test_locked_guard_press_becomes_attack(self):
        st = self._setup()
        E._deal(st, "a", 1.0, random.Random(5), [], "hvy")
        ev = act(st, "b", "df")
        self.assertFalse(st["b"]["guard"])
        self.assertFalse(any(e["k"] == "guard" for e in ev))

    def test_no_guard_break_vs_boss(self):
        st = self._setup()
        st["b"]["foe"] = "boss"
        E._deal(st, "a", 1.0, random.Random(5), [], "hvy")
        self.assertTrue(st["b"]["guard"])

    def test_barrier_soaked_heavy_still_breaks_guard(self):
        st = self._setup()
        st["b"]["shield"] = 10 ** 8
        ev = []
        E._deal(st, "a", 1.0, random.Random(5), ev, "hvy")
        self.assertFalse(st["b"]["guard"])
        self.assertTrue(any(e["k"] == "cc_break" for e in ev))

    def test_multihit_break_only_once(self):
        st = self._setup()
        ev = []
        for _ in range(3):
            E._deal(st, "a", 0.5, random.Random(5), ev, "hvy")
        self.assertEqual(sum(1 for e in ev if e["k"] == "cc_break"), 1)


class Texts(unittest.TestCase):
    def test_locale_parity_and_placeholders(self):
        import re
        import locale_expansion as L
        self.assertEqual(set(L.FA), set(L.EN))
        ph = lambda s: set(re.findall(r"\{(\w+)\}", s))
        for k in L.FA:
            self.assertEqual(ph(L.FA[k]), ph(L.EN[k]), k)

    def test_render_events(self):
        import render
        for lang in ("fa", "en"):
            txt = render.events_text(lang, [{"k": "cc_chain", "a": "A", "n": 2}, {"k": "cc_break", "a": "A", "d": "B", "n": 1}, {"k": "cc_lost", "a": "A"}])
            self.assertEqual(len(txt.split("\n")), 3)
            self.assertNotIn("lg_cc", txt)


if __name__ == "__main__":
    unittest.main()
