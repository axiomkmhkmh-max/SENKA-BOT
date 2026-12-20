"""Dec 20 targeted combat regressions: Benihime regeneration and Katen's Shikai strike."""
import random
import unittest

import engine as E
import engine_kit as K
from data_zanpakuto import blade_ultimate


WEAPON = {"attack": 100, "crit": 0.0, "element": "light", "skills": [], "weapon_type": "melee"}
STATS = {"zanjutsu": 100, "reiatsu": 100, "hakuda": 20, "hoho": 20, "kido": 20}


def fighter(name, blade):
    f = E.new_fighter(name, 100, STATS, 100_000, 100_000, WEAPON, race="shinigami")
    f["blade"] = blade
    f["bu"] = blade_ultimate(blade)
    f["x"]["sk"] = 1
    return f


class BenihimeRegeneration(unittest.TestCase):
    def _cast(self, bankai=False):
        a, b = fighter("A", "benihime"), fighter("B", None)
        if bankai:
            a["form"].update(on=2, mult=1.0, left=3)
        st = E.new_state(a, b, random.Random(7), duel_rules=False)
        st["cur"] = "a"
        E._do_action(st, "bu", random.Random(11))
        return a

    def test_shikai_finisher_applies_three_turn_regeneration(self):
        a = self._cast()
        hot = [b for b in E._bfl(a) if b.get("hot")]
        self.assertEqual(len(hot), 1)
        self.assertAlmostEqual(hot[0]["hot"], 0.05)
        self.assertEqual(hot[0]["t"], 3)

    def test_bankai_finisher_applies_stronger_four_turn_regeneration(self):
        a = self._cast(bankai=True)
        hot = [b for b in E._bfl(a) if b.get("hot")]
        self.assertEqual(len(hot), 1)
        self.assertAlmostEqual(hot[0]["hot"], 0.08)
        self.assertEqual(hot[0]["t"], 4)


class KatenShikaiPower(unittest.TestCase):
    def test_kageoni_shikai_strike_is_exactly_2_2x_after_kit_scaling(self):
        spec = K.specs_for("katen_kyokotsu", "shikai")["bt"]
        self.assertAlmostEqual(spec["mult"], 2.2, places=3)


if __name__ == "__main__":
    unittest.main()
