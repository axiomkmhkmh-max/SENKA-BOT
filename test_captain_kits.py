"""Every captain kit: buttons per phase, casting, and the special passives."""
import random
import unittest

import kit_patch  # noqa: F401
import kit_captains as C
import engine as E
import engine_kit as K
import data_zanpakuto as Z

W = {"attack": 100, "crit": 0.0, "element": "light", "skills": [], "weapon_type": "melee"}


def fighter(name, blade=None):
    f = E.new_fighter(name, 100, {"zanjutsu": 100, "reiatsu": 100, "hakuda": 1, "hoho": 1, "kido": 1},
                      100000, 100000, W, race="shinigami", bt=Z.blade_technique(blade) if blade else None)
    f["blade"] = blade
    f["bu"] = Z.blade_ultimate(blade) if blade else None
    return f


def ready(blade):
    a, b = fighter("A", blade), fighter("B")
    K.init_fighter(a)
    st = E.new_state(a, b, random.Random(1), duel_rules=False)
    st["cur"] = "a"
    return a, b, st


class Captains(unittest.TestCase):
    def test_every_button_casts(self):
        for blade in C.IDS:
            for phase in C.KITS[blade]:
                for slot in C.KITS[blade][phase]:
                    with self.subTest(blade=blade, phase=phase, slot=slot):
                        a, _, st = ready(blade)
                        if phase == "shikai":
                            K.on_shikai(st, "a", [])
                        if phase == "bankai":
                            a["form"]["on"] = 2
                            K.on_bankai(st, "a", [])
                        K.cast(st, "a", slot, random.Random(2), [])

    def test_battle_addiction(self):
        a, _, _ = ready("nozarashi")
        for share, bonus in ((0.9, 0.0), (0.5, 0.10), (0.3, 0.20), (0.1, 0.30)):
            a["hp"] = int(a["max_hp"] * share)
            self.assertEqual(C.addiction(a), bonus)

    def test_panels(self):
        for blade in C.IDS:
            self.assertTrue(K.describe(blade, True))


if __name__ == "__main__":
    unittest.main()
