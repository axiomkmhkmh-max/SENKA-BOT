import unittest

from data_world import EVENTS, event_mods, event_pts


class SenkaimonEventTests(unittest.TestCase):
    def test_new_global_events_are_registered(self):
        self.assertTrue({"gate_convergence", "royal_guard", "hollow_break"}.issubset(EVENTS))

    def test_gate_convergence_is_location_limited(self):
        self.assertEqual(event_pts("gate_convergence", "dungeon_clear", "dangai"), 5)
        self.assertEqual(event_pts("gate_convergence", "dungeon_clear", "karakura"), 0)
        self.assertEqual(event_pts("gate_convergence", "key", "karakura"), 2)

    def test_royal_guard_rewards_royal_regions(self):
        self.assertEqual(event_pts("royal_guard", "boss_hit", "royal_palace"), 3)
        self.assertEqual(event_pts("royal_guard", "boss_hit", "rukongai"), 0)

    def test_hollow_breach_uses_existing_hollow_regions(self):
        self.assertEqual(event_pts("hollow_break", "elite_win", "hueco_mundo"), 4)
        self.assertEqual(event_pts("hollow_break", "elite_win", "seireitei"), 0)

    def test_modifiers_only_apply_during_active_event(self):
        active = {"kind": "gate_convergence", "status": "active"}
        self.assertGreater(event_mods(active, "dangai")["drop"], 1.0)
        self.assertEqual(event_mods({"kind": "gate_convergence", "status": "done"}, "dangai")["drop"], 1.0)


if __name__ == "__main__":
    unittest.main()
