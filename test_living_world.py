"""Regression tests for Living World location materials and passive traits."""
import unittest


class LivingWorldStaticTests(unittest.TestCase):
    def test_every_existing_location_has_a_regional_resource(self):
        from data_races import LOCATIONS
        from service_living_world import RESOURCE_BY_REALM

        self.assertEqual(set(LOCATIONS), set(RESOURCE_BY_REALM))

    def test_passive_traits_apply_their_expected_combat_bonus(self):
        from config import GAME_DEFAULTS
        from data_crafting import player_bonus
        from data_items import ALL

        base = player_bonus({"level": 1}, ALL, dict(GAME_DEFAULTS))
        duelist = player_bonus({"level": 1, "living_trait": "duelist"}, ALL, dict(GAME_DEFAULTS))
        guardian = player_bonus({"level": 1, "living_trait": "guardian"}, ALL, dict(GAME_DEFAULTS))
        focus = player_bonus({"level": 1, "living_trait": "focus"}, ALL, dict(GAME_DEFAULTS))

        self.assertAlmostEqual(duelist["dmg"] - base["dmg"], 0.02, places=6)
        self.assertAlmostEqual(guardian["def"] - base["def"], 0.02, places=6)
        self.assertAlmostEqual(focus["crit"] - base["crit"], 0.015, places=6)


if __name__ == "__main__":
    unittest.main()
