"""SENKA 3.0 integration invariants that require no network or MongoDB."""
import _testenv  # noqa: F401
import unittest

import data_infinite_rules as R
import service_infinite_integration as S


class EnemyIntelligence(unittest.TestCase):
    def test_repeat_adaptation_is_bounded(self):
        p = R.ai_profile(["at"] * 40, "hunter")
        self.assertEqual(p["common"], "at")
        self.assertLessEqual(p["resist"], R.AI_REPEAT_CAP)

    def test_telegraph_forces_fair_guard_window(self):
        self.assertEqual(R.ai_profile(["at"] * 12, "predator", telegraph=True)["action"], "guard")

    def test_history_is_bounded_to_twelve(self):
        p = R.ai_profile(["df"] * 20 + ["at"] * 3)
        self.assertEqual(p["common"], "df")


class EconomyRules(unittest.TestCase):
    def test_regional_price_is_bounded(self):
        self.assertGreaterEqual(R.regional_price_multiplier(0, 0, 0), .8)
        self.assertLessEqual(R.regional_price_multiplier(100, 100, 99_000_000), 1.5)

    def test_inflation_increases_price(self):
        low = R.regional_price_multiplier(50, 20, 100_000)
        high = R.regional_price_multiplier(50, 20, 5_000_000)
        self.assertGreater(high, low)


class RaidRules(unittest.TestCase):
    def test_roles_score_different_actions(self):
        strike = R.raid_contribution("strike", 100, "striker")
        guard = R.raid_contribution("guard", 100, "guardian")
        self.assertGreater(strike, 0)
        self.assertGreater(guard, 0)

    def test_reward_pool_has_hard_cap(self):
        self.assertLessEqual(R.raid_reward_pool(10**12, 99, 99), 2_000_000)


class ProgressionRules(unittest.TestCase):
    def test_endgame_tier_is_bounded(self):
        self.assertEqual(R.endgame_tier(1, 0, 0), 1)
        self.assertEqual(R.endgame_tier(9999, 999, 999), 10)

    def test_specialization_unknown_is_empty(self):
        self.assertEqual(R.specialization_bonus("forged"), {})

    def test_combat_mods_are_additive(self):
        out = S.combat_mods({"facilities": {"training": 2}}, "vanguard")
        self.assertGreater(out.get("mastery", 0), 0)
        self.assertGreater(out.get("dmg", 0), 0)

    def test_tracked_actions_are_server_codes(self):
        self.assertIn("at", S.TRACKED_ACTIONS)
        self.assertNotIn("999999_damage", S.TRACKED_ACTIONS)


if __name__ == "__main__":
    unittest.main()
