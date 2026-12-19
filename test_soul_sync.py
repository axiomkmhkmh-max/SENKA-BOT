import unittest

from service_soul_sync import SYNC_THRESHOLDS, apply_to_fighter, combat_bonus, sync_state, tier_for_xp


class SoulSyncTests(unittest.TestCase):
    def test_tier_boundaries(self):
        self.assertEqual([tier_for_xp(x) for x in (0, 99, 100, 299, 300, 700, 1400, 2400)], [0, 0, 1, 1, 2, 3, 4, 5])

    def test_progress_is_per_blade(self):
        ch = {"zanpakuto": {"blade_id": "zangetsu", "sync": {
            "zangetsu": {"xp": 720}, "senbonzakura": {"xp": 1500}}}}
        state = sync_state(ch)
        self.assertEqual(state["xp"], 720)
        self.assertEqual(state["tier"], 3)
        self.assertEqual(state["blade_id"], "zangetsu")

    def test_hidden_resonance_unlocks_at_tier_three(self):
        self.assertFalse(combat_bonus(2)["hidden_unlocked"])
        self.assertTrue(combat_bonus(3)["hidden_unlocked"])

    def test_combat_passive_is_bounded(self):
        self.assertEqual(combat_bonus(5), {"dmg": 0.05, "def": 0.03, "crit": 0.02, "pierce": 0.01, "hidden_unlocked": True})
        fighter = {"mods": {"dmg": 1.0, "crit": 0.0, "pierce": 0.0}}
        ch = {"race": "shinigami", "zanpakuto": {"blade_id": "zangetsu", "shikai": True, "sync": {"zangetsu": {"xp": SYNC_THRESHOLDS[5]}}}}
        got = apply_to_fighter(fighter, ch)
        self.assertAlmostEqual(got["mods"]["dmg"], 1.05)
        self.assertAlmostEqual(got["mods"]["def"], 1.03)
        self.assertTrue(got["soul_sync"]["hidden_unlocked"])


if __import__("__main__").__name__ == "__main__":
    unittest.main()
