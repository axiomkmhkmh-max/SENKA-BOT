"""Benihime kit: phase buttons, Bankai heal, shield cut and the once-only finisher."""
import random
import unittest

import kit_patch  # noqa: F401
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


def ready():
    a, b = fighter("A", "benihime"), fighter("B")
    K.init_fighter(a)
    st = E.new_state(a, b, random.Random(1), duel_rules=False)
    st["cur"] = "a"
    return a, b, st


class BenihimeKit(unittest.TestCase):
    def test_base_buttons(self):
        a, _, _ = ready()
        self.assertEqual([a[s]["en"] for s in ("bt", "b2", "b3", "b4")],
                         ["Nake, Benihime", "Crimson Blast", "Tactical Defense", "Hidden Counter"])
        self.assertIsNone(a["bu"])

    def test_shikai_and_bankai_swap_buttons(self):
        a, _, st = ready()
        K.on_shikai(st, "a", [])
        self.assertEqual(a["bt"]["en"], "Benihime no Taka")
        a["form"]["on"] = 2
        K.on_bankai(st, "a", [])
        self.assertEqual(a["bu"]["en"], "Absolute Reconstruction")
        self.assertEqual(a["form"]["left"], 4)

    def test_bankai_heal_shield_cut_and_finisher_once(self):
        a, b, st = ready()
        a["form"]["on"] = 2
        K.on_bankai(st, "a", [])
        a["hp"] = a["max_hp"] // 3
        hp = a["hp"]
        K.cast(st, "a", "b2", random.Random(2), [])
        self.assertGreater(a["hp"], hp)
        b["shield"] = 1000
        K.cast(st, "a", "b4", random.Random(2), [])
        self.assertEqual(b["shield"], 500)
        K.cast(st, "a", "bu", random.Random(2), [])
        self.assertIsNone(a["bu"])

    def test_panel_text(self):
        self.assertTrue(K.describe("benihime", True))
        self.assertTrue(K.describe("benihime", False))


if __name__ == "__main__":
    unittest.main()
