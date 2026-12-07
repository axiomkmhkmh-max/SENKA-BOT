"""SENKA 3.0 integration invariants that require no network or MongoDB."""
import _testenv  # noqa: F401
import unittest

import data_infinite_rules as R
import service_infinite_integration as S


class EnemyIntelligence(unittest.TestCase):
    def test_repeat_adaptation_is_bounded(self):
        p = R.ai_profile(["at"] * 40, "hunter")
        self.assertEqual(p["counter"], "at")
        self.assertLessEqual(p["resist"], R.AI_REPEAT_CAP)

    def test_telegraph_forces_fair_guard_window(self):
        self.assertEqual(R.ai_profile(["at"] * 12, "predator", telegraph=True)["action"], "guard")

    def test_history_is_bounded_to_twelve(self):
        # 20 "df" then 3 "at": only the last 12 count, so "df" still dominates 9 to 3.
        p = R.ai_profile(["df"] * 20 + ["at"] * 3)
        self.assertEqual(p["counter"], "df")

    def test_empty_history_never_adapts(self):
        p = R.ai_profile([])
        self.assertIsNone(p["counter"])
        self.assertEqual(p["resist"], 0.0)

    def test_guarding_player_is_answered_with_a_pierce(self):
        self.assertEqual(R.ai_profile(["df"] * 10)["action"], "pierce")


class EconomyRules(unittest.TestCase):
    def test_regional_price_is_bounded(self):
        self.assertGreaterEqual(R.regional_price_multiplier(0, 0, 0), .8)
        self.assertLessEqual(R.regional_price_multiplier(100, 100, 99_000_000), 1.5)

    def test_inflation_increases_price(self):
        low = R.regional_price_multiplier(50, 20, 100_000)
        high = R.regional_price_multiplier(50, 20, 5_000_000)
        self.assertGreater(high, low)

    def test_burned_coins_offset_minted_coins(self):
        minted_only = R.regional_price_multiplier(50, 20, 5_000_000, 0)
        balanced = R.regional_price_multiplier(50, 20, 5_000_000, 5_000_000)
        self.assertGreater(minted_only, balanced)


class RaidRules(unittest.TestCase):
    def test_roles_score_different_actions(self):
        strike = R.raid_contribution("strike", 100, "striker")
        guard = R.raid_contribution("guard", 100, "guardian")
        self.assertGreater(strike, 0)
        self.assertGreater(guard, 0)

    def test_matching_role_beats_mismatched_role(self):
        matched = R.raid_contribution("guard", 100, "guardian")
        mismatched = R.raid_contribution("strike", 100, "guardian")
        self.assertGreater(matched, mismatched)

    def test_reward_pool_has_hard_cap(self):
        self.assertLessEqual(R.raid_reward_pool(10**12, 99, 99), 2_000_000)

    def test_negative_contribution_cannot_mint_coins(self):
        self.assertGreaterEqual(R.raid_reward_pool(-10**9, 1, 1), 0)
        self.assertEqual(R.raid_contribution("strike", -500, "striker"), 0)


class ProgressionRules(unittest.TestCase):
    def test_endgame_tier_is_bounded(self):
        self.assertEqual(R.endgame_tier(1, 0, 0), 1)
        self.assertEqual(R.endgame_tier(9999, 999, 999), 10)

    def test_specialization_unknown_is_empty(self):
        self.assertEqual(R.specialization_bonus("forged"), {})

    def test_specialization_bonus_is_a_copy(self):
        out = R.specialization_bonus("vanguard")
        out["dmg"] = 99
        self.assertNotEqual(R.specialization_bonus("vanguard")["dmg"], 99)

    def test_combat_mods_are_additive(self):
        out = S.combat_mods({"facilities": {"training": 2}}, "vanguard")
        self.assertGreater(out.get("mastery", 0), 0)
        self.assertGreater(out.get("dmg", 0), 0)

    def test_combat_mods_without_domain_or_spec(self):
        self.assertEqual(S.combat_mods(None, None), {})

    def test_tracked_actions_are_server_codes(self):
        self.assertIn("at", S.TRACKED_ACTIONS)
        self.assertNotIn("999999_damage", S.TRACKED_ACTIONS)

    def test_guild_contract_goal_and_reward_scale_with_tier(self):
        self.assertGreater(R.guild_contract_goal("raid", 3), R.guild_contract_goal("raid", 1))
        self.assertGreater(R.guild_contract_reward("raid", 5)["gxp"],
                           R.guild_contract_reward("raid", 1)["gxp"])


if __name__ == "__main__":
    unittest.main()
