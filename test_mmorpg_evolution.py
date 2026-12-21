import unittest

from service_mmorpg_evolution import (
    boss_phase, contribution_share, dungeon_profile, equipment_synergy,
    exploration_pressure, guild_project_progress, market_pressure,
    party_composition, reward_multiplier,
)


class EvolutionRulesTests(unittest.TestCase):
    def test_party_roles_are_bounded(self):
        result = party_composition([
            {"role": "tank"}, {"role": "healer"}, {"role": "dps"},
            {"role": "controller"}, {"role": "dps"}, {"role": "tank"},
        ])
        self.assertEqual(result["size"], 5)
        self.assertGreater(result["synergy"], 1.0)
        self.assertLessEqual(result["synergy"], 1.10)

    def test_dungeon_profile_is_deterministic_and_bounded(self):
        dungeon = {"id": "test", "stage": 2, "total": 5, "diff": "abyss", "elite": True}
        self.assertEqual(dungeon_profile(dungeon), dungeon_profile(dungeon))
        self.assertLessEqual(dungeon_profile(dungeon)["enemy_mult"], 1.05)

    def test_final_stage_is_boss_objective(self):
        self.assertEqual(dungeon_profile({"stage": 3, "total": 3})["objective"], "boss")

    def test_boss_phase_thresholds(self):
        self.assertEqual(boss_phase(0.8), 1)
        self.assertEqual(boss_phase(0.5), 2)
        self.assertEqual(boss_phase(0.2), 3)

    def test_contribution_and_reward_caps(self):
        stats = {"1": {"damage": 100}, "2": {"healing": 100}}
        self.assertGreater(contribution_share(stats, 1), 0)
        self.assertLessEqual(reward_multiplier(1), 1.15)
        self.assertEqual(reward_multiplier(0.5, cleared=False), 0)

    def test_exploration_pressure_is_bounded(self):
        result = exploration_pressure(100, 0, 0)
        self.assertGreaterEqual(result["risk_mult"], 0.75)
        self.assertLessEqual(result["discovery_chance"], 0.18)

    def test_equipment_synergy_requires_complete_sets(self):
        self.assertEqual(equipment_synergy(["reishi"])["count"], 0)
        self.assertEqual(equipment_synergy(["reishi", "kido"])["count"], 1)
        self.assertEqual(equipment_synergy(["armor", "guard"])["bonuses"], {"def": 0.02})
        self.assertEqual(equipment_synergy(["zanpakuto", "speed"])["bonuses"], {"dmg": 0.02})
        self.assertEqual(party_composition([
            {"role": "attacker"}, {"role": "caster"}, {"role": "tank"}, {"role": "support"}
        ])["size"], 4)

    def test_market_pressure_is_bounded(self):
        self.assertEqual(market_pressure(0, 999), 1.10)
        self.assertAlmostEqual(market_pressure(999, 0), 0.9201, places=4)

    def test_guild_progress_is_bounded(self):
        result = guild_project_progress({"1": 5000, "2": 5000, "3": -5})
        self.assertEqual(result["contributors"], 2)
        self.assertEqual(result["progress"], 1.0)


if __name__ == "__main__":
    unittest.main()
