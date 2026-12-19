"""Dec 15: Ichigo's Zangetsu / Tensa Zangetsu kit (design text): normal, Shikai, Bankai and Horn of Salvation powers.
python -m unittest test_zangetsu_kit"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import engine_kit as K  # noqa: E402
from test_kit_blades import mk, own_turn  # noqa: E402


def cast(st, a, slot, rng):
    """Cast one slot of fighter a with full reiatsu; returns nothing, the state is updated."""
    st["cur"] = "a"
    a["re"] = a["max_re"]
    E._do_action(st, slot, rng)


def release(st, a, rng):
    E._x(a)["gauge"] = 100
    st["cur"] = "a"
    E.do_action(st, "gx", rng)


class ZangetsuKit(unittest.TestCase):
    def test_zangetsu_is_a_kit_blade(self):
        self.assertIn("zangetsu", K.BLADES)

    def test_normal_powers_are_there_from_the_first_turn(self):
        st, a, b, rng = mk("zangetsu")
        E.add_bf(b, {"nododge": True, "t": 99}, "b")
        for s in ("bt", "b2", "b3", "b4"):
            self.assertTrue(E.can(a, s), s)
        for s in ("b5", "bu"):
            self.assertFalse(E.can(a, s), s)
        self.assertEqual(a["bt"]["en"], "Getsuga Tenshō")
        self.assertAlmostEqual(a["bt"]["mult"], 1.8 * K.ZG_POWER, places=2)
        self.assertAlmostEqual(E.bsum(a, "dmg"), 0.10)    # passive of the normal state
        self.assertAlmostEqual(E.bsum(a, "hoho"), 0.10)
        for s in ("bt", "b3"):                            # both blows really hurt
            hp = b["hp"]
            cast(st, a, s, rng)
            self.assertLess(b["hp"], hp, s)
        cast(st, a, "b2", rng)                            # Flash Step: +25% speed, +15% dodge
        self.assertAlmostEqual(E.bsum(a, "dodge"), 0.15)
        self.assertAlmostEqual(E.bsum(a, "hoho"), 0.35)
        cast(st, a, "b4", rng)                            # Spiritual Pressure: +20% attack, -15% foe defence
        self.assertAlmostEqual(E.bsum(a, "dmg"), 0.30)
        self.assertAlmostEqual(E.bsum(b, "def"), -0.15)

    def test_shikai_powers(self):
        st, a, b, rng = mk("zangetsu")
        E.add_bf(b, {"nododge": True, "t": 99}, "b")
        E.do_action(st, "sk", rng)
        self.assertEqual(K.phase(a), "shikai")
        self.assertEqual(a["b2"]["en"], "Enhanced Getsuga")
        self.assertAlmostEqual(E.bsum(a, "dmg"), 0.15)    # passive of the Shikai replaces the normal one
        self.assertAlmostEqual(E.bsum(a, "hoho"), 0.15)
        for s in ("bt", "b2", "b3", "b4"):
            self.assertTrue(E.can(a, s), s)
        for s in ("bt", "b2"):
            hp = b["hp"]
            cast(st, a, s, rng)
            self.assertLess(b["hp"], hp, s)
        cast(st, a, "b3", rng)                            # High-Speed Combat
        self.assertAlmostEqual(E.bsum(a, "hoho"), 0.50)
        cast(st, a, "b4", rng)                            # Getsuga Counter: -35% damage and the next blow is thrown back
        self.assertAlmostEqual(E.bred(a), 0.65, places=3)
        self.assertGreater(E._x(a).get("refl", 0), 0)

    def test_tensa_zangetsu_then_horn_of_salvation(self):
        st, a, b, rng = mk("zangetsu", foe_hp=3_000_000)
        E.add_bf(b, {"nododge": True, "t": 99}, "b")
        release(st, a, rng)
        self.assertEqual(a["form"]["on"], 2)
        self.assertEqual(a["form"]["left"], K.ZG_BANKAI_TURNS)
        self.assertEqual(K.phase(a), "bankai")
        a["re"] = a["max_re"]
        for s in ("bt", "b2", "b3", "b4", "b5", "bu"):
            self.assertTrue(E.can(a, s), s)
        self.assertEqual(a["bt"]["en"], "True Getsuga Tenshō")
        self.assertAlmostEqual(E.bsum(a, "dmg"), 0.25)
        self.assertAlmostEqual(E.bred(a), 0.85, places=3)
        for s in ("bt", "b2", "b4"):
            hp = b["hp"]
            cast(st, a, s, rng)
            self.assertLess(b["hp"], hp, s)
        cast(st, a, "b5", rng)                            # the Horn of Salvation opens from inside the Bankai
        self.assertEqual(K.phase(a), "horn")
        self.assertEqual(a["bt"]["en"], "Gran Rey Getsuga Tenshō")
        self.assertEqual(a["b2"]["en"], "Cero Getsuga")
        self.assertFalse(E.can(a, "b5"))
        self.assertAlmostEqual(E.bsum(a, "dmg"), 0.35)
        self.assertAlmostEqual(E.bsum(a, "hoho"), 0.30)
        self.assertAlmostEqual(E.bred(a), 0.80, places=3)
        for s in ("bt", "b2", "b4"):
            hp = b["hp"]
            cast(st, a, s, rng)
            self.assertLess(b["hp"], hp, s)

    def test_final_getsuga_once_per_fight(self):
        st, a, b, rng = mk("zangetsu", foe_hp=3_000_000)
        E.add_bf(b, {"nododge": True, "t": 99}, "b")
        self.assertFalse(E.can(a, "bu"))                  # not before the Bankai
        release(st, a, rng)
        a["re"] = a["max_re"]
        hp = b["hp"]
        cast(st, a, "bu", rng)
        self.assertLess(b["hp"], hp)
        self.assertAlmostEqual(E.bsum(b, "dmg"), -0.30)   # the foe's attack drops 30%
        a["re"] = a["max_re"]
        self.assertFalse(E.can(a, "bu"))
        cast(st, a, "b5", rng)                            # still gone inside the Horn form
        a["re"] = a["max_re"]
        self.assertFalse(E.can(a, "bu"))

    def test_bankai_is_three_actions_horn_two_and_no_seal(self):
        st, a, b, rng = mk("zangetsu", foe_hp=3_000_000)
        release(st, a, rng)
        seen = []
        for i in range(4):                                # 3 actions of Bankai, then the turn it ends
            a["re"] = a["max_re"]
            own_turn(st, rng, "b5" if i == 0 else ("bt" if i < 3 else "atk"))
            seen.append(K.phase(a) if a["form"]["on"] == 2 else "ended")
        self.assertEqual(seen, ["horn", "horn", "horn", "ended"])
        self.assertEqual(K.phase(a), "base")
        self.assertFalse(E.bhas(a, "seal"))
        self.assertTrue(E.can(a, "bt"), f"bt={a.get('bt')} re={a.get('re')}/{a.get('max_re')} x={E._x(a)} form={a.get('form')} kit={a.get('kit')}")
        self.assertAlmostEqual(E.bsum(a, "dmg"), 0.10)    # back to the normal passive, nothing left over from the Bankai
        E._x(a)["gauge"] = 100
        self.assertFalse(E.can(a, "gx"))                  # the Bankai is once per fight

    def test_panel_lists_every_phase(self):
        for fa in (True, False):
            txt = "\n".join(K.describe("zangetsu", fa))
            for name in ("Flash Step", "Enhanced Getsuga", "Getsuga Jūjishō", "Horn of Salvation", "True Zangetsu: Final Getsuga"):
                if not fa:
                    self.assertIn(name, txt)
            self.assertTrue(txt)


if __name__ == "__main__":
    unittest.main()
