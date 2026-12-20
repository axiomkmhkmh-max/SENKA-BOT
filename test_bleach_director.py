"""Pure tests for expanded realm routing and adaptive encounter profiles."""
import unittest

from data_bleach_frontier import REALMS, realm_for_dungeon, realm_for_location
from service_bleach_director import encounter_director, apply_enemy_profile


class ExpandedFrontierTests(unittest.TestCase):
    def test_frontier_has_twelve_new_subrealms(self):
        for key in ("seireitei_core", "rukongai_frontier", "academy_grounds",
                    "hueco_desert", "las_noches", "karakura", "xcution_hideout",
                    "silbern", "shadow_territory", "dangai_precipice", "muken", "hell"):
            self.assertIn(key, REALMS)

    def test_locations_and_dungeons_resolve_to_their_own_subrealms(self):
        self.assertEqual(realm_for_location("las_noches"), "las_noches")
        self.assertEqual(realm_for_location("zaraki_district"), "rukongai_frontier")
        self.assertEqual(realm_for_dungeon("muken"), "muken")
        self.assertEqual(realm_for_dungeon("jigoku"), "hell")

    def test_director_reduces_pressure_after_repeated_losses(self):
        tired = encounter_director({"location": "las_noches",
                                    "frontier_ai": {"loss_streak": 4}}, "las_noches")
        strong = encounter_director({"location": "las_noches",
                                     "frontier_ai": {"win_streak": 7}}, "las_noches")
        self.assertLess(tired["enemy_mult"], strong["enemy_mult"])
        self.assertGreaterEqual(tired["enemy_mult"], 0.90)
        self.assertLessEqual(strong["enemy_mult"], 1.10)

    def test_rifts_and_mastery_improve_loot_multiplier_with_a_cap(self):
        normal = encounter_director({"location": "las_noches"}, "las_noches")
        rift = encounter_director({"location": "las_noches", "frontier": {
            "las_noches": {"points": 280}}}, "las_noches", rift_affix="reishi_storm")
        self.assertGreater(rift["loot_mult"], normal["loot_mult"])
        self.assertLessEqual(rift["loot_mult"], 1.22)

    def test_realm_archetype_changes_actual_enemy_build(self):
        foe = {"mods": {"dmg": 1.0, "def": 1.0}, "stats": {"hoho": 100},
               "hp": 1000, "max_hp": 1000}
        apply_enemy_profile(foe, {"style": "guardian", "enemy_dmg": 1.0})
        self.assertEqual(foe["ai_style"], "guardian")
        self.assertGreater(foe["mods"]["def"], 1.0)


if __name__ == "__main__":
    unittest.main()
