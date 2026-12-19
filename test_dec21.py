"""dec21_patch: duel Hadō, blade abilities follow Reiatsu, Katen, Benihime regen, Zangetsu Mythic, menu label.
The hook is installed for this class only and fully undone afterwards, so other test files keep seeing the old numbers."""
import copy
import random
import unittest

import engine as E
import data_zanpakuto as Z
import dec21_patch as P

W = {"attack": 100, "crit": 0.0, "element": "light", "skills": [], "weapon_type": "melee"}
_TABLES = ("BLADE_TIER", "BLADE_STAGES", "BLADE_STYLE", "BLADE_TECH_OVERRIDE", "BANKAI_TECH_OVERRIDE", "BLADE_ULT", "BLADE_EXTRA")


def fighter(name, blade=None, rei=100, kido=1, hp=10_000_000):
    f = E.new_fighter(name, 100, {"zanjutsu": 100, "reiatsu": rei, "hakuda": 1, "hoho": 1, "kido": kido},
                      hp, 100000, W, race="shinigami", bt=Z.blade_technique(blade) if blade else None)
    f["blade"] = blade
    return f


def total_bt_damage(att, trials=30):
    """Sum of blade-blow damage over several seeds against a fresh, very tough dummy each time."""
    tot = 0
    for s in range(trials):
        a = copy.deepcopy(att)
        d = fighter("D", hp=50_000_000)
        st = E.new_state(a, d, random.Random(s), duel_rules=False)
        st["cur"] = "a"
        E._deal(st, "a", 2.0, random.Random(s), [], "bt", allow_procs=False)
        tot += d["max_hp"] - d["hp"]
    return tot


class Dec21(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = {
            "cap": E.HADO_DUEL_CAP_K, "duel": dict(E.DUEL), "deal": E._deal, "apply": E._apply, "st": E.start_turn, "inst": P._installed,
            "tables": {n: copy.deepcopy(getattr(Z, n)) for n in _TABLES},
        }
        P._installed = False
        P.install()

    @classmethod
    def tearDownClass(cls):
        s = cls.snap
        P._rebind(E._deal, s["deal"]); P._rebind(E._apply, s["apply"]); P._rebind(E.start_turn, s["st"])
        E._deal, E._apply, E.start_turn = s["deal"], s["apply"], s["st"]
        E.HADO_DUEL_CAP_K = s["cap"]
        E.DUEL.clear(); E.DUEL.update(s["duel"])
        for n, v in s["tables"].items():
            t = getattr(Z, n)
            t.clear(); t.update(v)
        P._installed = s["inst"]

    # ---- duel Hadō
    def test_duel_hado_knobs(self):
        self.assertEqual(E.HADO_DUEL_CAP_K, 1.0)
        self.assertLess(E.DUEL["hado_hi"], 3.2)
        self.assertLess(E.DUEL["hado_lo"], 1.4)
        self.assertGreaterEqual(E.DUEL["bankai_hit_cap"], 0.65)

    def test_hado_blow_capped_at_share_of_target_hp_in_duels_only(self):
        seen = []
        import engine as E
        old_share = getattr(E, "HADO_DUEL_HP_SHARE", None)
        E.HADO_DUEL_HP_SHARE = 0.08  # exercise the Dec 21 baseline independently of the later runtime override
        w = P._wrap_apply(lambda state, side, dmg, crit, rng, ev, kind, procs: seen.append(dmg))
        duel = {"duel": True, "a": {"max_hp": 1}, "b": {"max_hp": 1_000_000}}
        w(duel, "a", 900_000, False, None, [], "hado", False)
        w(duel, "a", 10_000, False, None, [], "hado", False)      # below the cap: untouched
        w(duel, "a", 900_000, False, None, [], "bt", False)       # not a Hadō: untouched
        w({"duel": False, "a": {"max_hp": 1}, "b": {"max_hp": 1_000_000}}, "a", 900_000, False, None, [], "hado", False)  # not a duel
        self.assertEqual(seen, [int(1_000_000 * P.HADO_DUEL_HP_SHARE), 10_000, 900_000, 900_000])
        self.assertEqual(P.HADO_DUEL_HP_SHARE, 0.08)
        if old_share is None:
            delattr(E, "HADO_DUEL_HP_SHARE")
        else:
            E.HADO_DUEL_HP_SHARE = old_share

    # ---- blade abilities follow Reiatsu
    def test_blade_blow_grows_with_reiatsu(self):
        low = total_bt_damage(fighter("A", "zangetsu", rei=100, kido=400))
        high = total_bt_damage(fighter("A", "zangetsu", rei=400, kido=100))
        self.assertGreater(high, low * 1.5)

    def test_kido_no_longer_drives_a_blade_blow(self):
        a = total_bt_damage(fighter("A", "zangetsu", rei=100, kido=100))
        b = total_bt_damage(fighter("A", "zangetsu", rei=100, kido=2000))
        self.assertEqual(a, b)

    def test_explicit_src_is_kept(self):
        self.assertIsNone(P.blade_src({"blade": "zangetsu"}, {"src": {"mix": {}}}, ()))
        self.assertIsNone(P.blade_src({"blade": "zangetsu"}, {}, ("tech", True, 0.0, {"mix": {}})))
        self.assertIsNone(P.blade_src({"blade": None}, {}, ()))
        self.assertIsNone(P.blade_src({"blade": "zangetsu", "wild": True}, {}, ()))
        self.assertIsNotNone(P.blade_src({"blade": "zangetsu"}, {}, ()))

    def test_wrapper_scales_katen_only(self):
        seen = []
        w = P._wrap_deal(lambda state, side, power, rng, ev, kind="atk", *a, **kw: seen.append((power, kind, kw.get("src"))))
        w({"a": {"blade": "katen_kyokotsu"}}, "a", 1.0, None, [], "bt")
        w({"a": {"blade": "katen_kyokotsu"}}, "a", 1.0, None, [], "atk")
        w({"a": {"blade": "zangetsu"}}, "a", 1.0, None, [], "bt")
        self.assertAlmostEqual(seen[0][0], P.KATEN_DAMAGE_K)
        self.assertGreaterEqual(P.KATEN_DAMAGE_K, 5.5)
        self.assertEqual(seen[1][0], 1.0)
        self.assertEqual(seen[2][0], 1.0)
        self.assertIsNotNone(seen[2][2])
        self.assertIsNone(seen[1][2])

    # ---- Benihime
    def _regen(self, bankai):
        a, b = fighter("A", "benihime"), fighter("B")
        st = E.new_state(a, b, random.Random(1), duel_rules=False)
        st["cur"] = "a"
        if bankai:
            a["form"]["on"], a["form"]["left"] = 2, 3
        a["hp"] = a["max_hp"] // 2
        hp0 = a["hp"]
        ev, _ = E.start_turn(st, random.Random(1))
        return a["hp"] - hp0, ev

    def test_benihime_bankai_heals_extra_each_turn(self):
        base, _ = self._regen(False)          # natural recovery only (the engine already heals a little every turn)
        bk, ev = self._regen(True)
        self.assertGreater(bk, base)
        self.assertGreaterEqual(bk - base, 1)
        self.assertTrue(any(e.get("k") == "heal" for e in ev))

    def test_benihime_bankai_regen_never_overheals(self):
        a, b = fighter("A", "benihime"), fighter("B")
        st = E.new_state(a, b, random.Random(1), duel_rules=False)
        st["cur"] = "a"
        a["form"]["on"], a["form"]["left"] = 2, 3
        a["hp"] = a["max_hp"] - 1
        E.start_turn(st, random.Random(1))
        self.assertLessEqual(a["hp"], a["max_hp"])

    def test_benihime_stronger(self):
        t = Z.blade_technique("benihime")
        self.assertGreaterEqual(t["mult"], 4.2)
        self.assertGreaterEqual(Z.blade_ultimate("benihime")["bk"]["heal"], 0.35)

    # ---- Zangetsu
    def test_zangetsu_is_mythic_with_a_bankai_technique(self):
        self.assertEqual(Z.blade_tier("zangetsu"), 5)
        t = Z.blade_technique("zangetsu")
        self.assertEqual(t["kind"], "twin")
        self.assertGreaterEqual(t["bk"]["mult"], 3.0)
        self.assertGreaterEqual(Z.blade_ultimate("zangetsu")["bk"]["mult"], 12.0)
        self.assertGreaterEqual(Z.BLADE_STAGES["zangetsu"]["bankai_bonus"], 0.28)

    # ---- menu label
    def test_label_fixed_in_locale_tables(self):
        fake = {"m_prof": P._OLD_LABELS[0]}
        fake_en = {"m_prof": P._OLD_LABELS[1]}
        import types, sys
        m = types.ModuleType("_dec21_fake_locale")
        m.FA, m.EN = fake, fake_en
        sys.modules[m.__name__] = m
        try:
            self.assertEqual(P._fix_label(), 2)
        finally:
            del sys.modules[m.__name__]
        self.assertEqual(fake["m_prof"], P.LABEL_FA)
        self.assertEqual(fake_en["m_prof"], P.LABEL_EN)

    def test_label_fixed_in_the_merged_i18n_tables(self):
        import i18n
        for lang in ("fa", "en"):
            self.assertNotIn(i18n.LOCALES[lang]["m_prof"], P._OLD_LABELS)
        i18n.LOCALES["fa"]["m_prof"] = P._OLD_LABELS[0]     # simulate a table that was merged before install()
        P._fix_label()
        self.assertEqual(i18n.LOCALES["fa"]["m_prof"], P.LABEL_FA)

    def test_install_is_idempotent(self):
        self.assertFalse(P.install())


if __name__ == "__main__":
    unittest.main()
