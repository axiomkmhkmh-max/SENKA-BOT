"""Dec 26 batch 2: pure checks of the daily modifier, the daily element, eligibility and the boss phase block (no MongoDB / Telegram)."""
import unittest

import dec26_pack2 as P


def foe():
    return {"max_hp": 1000, "hp": 1000, "mods": {"dmg": 1.0}, "name": "Hollow"}


class Modifier(unittest.TestCase):
    def test_same_for_everybody_and_valid(self):
        for d in range(0, 400):
            self.assertEqual(P.modifier_for_day(d), P.modifier_for_day(d))
            self.assertIn(P.modifier_for_day(d), P.MODS)

    def test_never_twice_in_a_row(self):
        for d in range(1, 800):
            self.assertNotEqual(P.modifier_for_day(d), P.modifier_for_day(d - 1))

    def test_every_modifier_shows_up(self):
        seen = {P.modifier_for_day(d) for d in range(0, 400)}
        self.assertEqual(seen, set(P.MODS))

    def test_harder_days_pay_more(self):
        for key, m in P.MODS.items():
            if m["dmg"] > 1.0 and m["hp"] >= 1.0:
                self.assertGreater(m["pay"], 1.0, key)

    def test_apply_mod(self):
        f = P.apply_mod(foe(), "iron")
        self.assertEqual(f["max_hp"], 1450)
        self.assertEqual(f["hp"], f["max_hp"])
        self.assertAlmostEqual(f["mods"]["dmg"], 0.85)
        g = P.apply_mod(foe(), "hunter")
        self.assertAlmostEqual(g["mods"]["crit"], 0.15)

    def test_reward_extra(self):
        self.assertEqual(P.reward_extra(1000, "brutal"), 250)
        self.assertEqual(P.reward_extra(1000, "calm"), 0)
        self.assertEqual(P.reward_extra(1000, None), 0)
        self.assertEqual(P.reward_extra(0, "brutal"), 0)


class Element(unittest.TestCase):
    ELS = ["fire", "water", "earth", "wind"]

    def test_stable_per_day_and_scope(self):
        self.assertEqual(P.element_for(5, "tower", self.ELS), P.element_for(5, "tower", reversed(self.ELS)))
        self.assertIn(P.element_for(5, "x", self.ELS), self.ELS)

    def test_varies_between_scopes_and_days(self):
        self.assertGreater(len({P.element_for(d, "tower", self.ELS) for d in range(50)}), 1)
        self.assertGreater(len({P.element_for(7, s, self.ELS) for s in ("a", "b", "c", "d", "e", "f")}), 1)


class Eligibility(unittest.TestCase):
    KNOWN = {"academy_exam", "ember_forge"}

    def test_tower_and_known_dungeon(self):
        self.assertEqual(P.eligible({"tower": True, "stage": 3}, None, self.KNOWN), "tower")
        self.assertEqual(P.eligible({"id": "ember_forge", "stage": 1, "total": 8}, None, self.KNOWN), "dungeon")

    def test_everything_else_is_left_alone(self):
        self.assertEqual(P.eligible(None, None, self.KNOWN), "")
        self.assertEqual(P.eligible({"id": "unknown"}, None, self.KNOWN), "")
        self.assertEqual(P.eligible({"id": "ember_forge"}, {"stage": 1}, self.KNOWN), "")
        for key in P.SKIP_KEYS:
            self.assertEqual(P.eligible({"id": "ember_forge", key: True}, None, self.KNOWN), "", key)
            self.assertEqual(P.eligible({"tower": True, key: True}, None, self.KNOWN), "", key)


class Labels(unittest.TestCase):
    def test_label(self):
        self.assertEqual(P.label(None, None, "en"), "")
        self.assertIn("Brutal Day", P.label("brutal", "fire", "en"))
        self.assertIn("🔥", P.label("brutal", "fire", "en"))
        self.assertIn("روز بی‌رحم", P.label("brutal", None, "fa"))
        self.assertIn("mystic", P.label(None, "mystic", "en"))  # an element without an icon prints its own name

    def test_phase_block(self):
        b = P.phase_block(3)
        self.assertEqual((b["stage"], b["phases"], b["phase"]), (0, 3, 1))


if __name__ == "__main__":
    unittest.main()
