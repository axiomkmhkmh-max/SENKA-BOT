"""Regression tests for Living World location materials and passive traits."""
import re
import unittest
from pathlib import Path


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

    def test_living_world_locales_have_matching_keys_and_placeholders(self):
        root = Path(__file__).parent

        def read(path):
            source = (root / path).read_text(encoding="utf-8")
            return {
                key: value
                for key, value in re.findall(r'"(living_[a-z_]+)"\\s*:\\s*"([^"]*)"', source)
            }

        fa = read("locale_fa.py")
        en = read("locale_en.py")
        self.assertEqual(set(fa), set(en))
        for key in fa:
            fa_args = sorted(re.findall(r"\\{([a-zA-Z_][a-zA-Z0-9_]*)\\}", fa[key]))
            en_args = sorted(re.findall(r"\\{([a-zA-Z_][a-zA-Z0-9_]*)\\}", en[key]))
            self.assertEqual(fa_args, en_args, key)

        handler = (root / "handlers_living_world.py").read_text(encoding="utf-8")
        used = set(re.findall(r'ctx\\.t\\("(living_[a-z_]+)"', handler))
        self.assertTrue(used.issubset(set(fa)), sorted(used - set(fa)))


if __name__ == "__main__":
    unittest.main()
