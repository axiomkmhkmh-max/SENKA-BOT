"""SENKA 3.0 integration invariants that require no network or MongoDB."""
import _testenv  # noqa: F401
import unittest

import data_infinite_rules as R
import data_infinite_world as W
import database
import service_infinite_integration as S


class EnemyIntelligence(unittest.TestCase):
    def test_repeat_adaptation_is_bounded(self):
        p = R.ai_profile(["at"] * 40, "hunter")
        self.assertEqual(p["counter"], "at")
        self.assertLessEqual(p["resist"], R.AI_REPEAT_CAP)

    def test_telegraph_forces_fair_guard_window(self):
        self.assertEqual(R.ai_profile(["at"] * 12, "predator", telegraph=True)["action"], "guard")

    def test_history_is_bounded_to_twelve(self):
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
        self.assertGreater(R.raid_contribution("strike", 100, "striker"), 0)
        self.assertGreater(R.raid_contribution("guard", 100, "guardian"), 0)

    def test_matching_role_beats_mismatched_role(self):
        matched = R.raid_contribution("guard", 100, "guardian")
        mismatched = R.raid_contribution("strike", 100, "guardian")
        self.assertGreater(matched, mismatched)

    def test_warden_is_the_same_weight_as_guardian(self):
        """data_infinite_world.RAID_ROLES calls the defensive role 'warden'; both names must score alike."""
        self.assertEqual(R.raid_contribution("guard", 100, "warden"),
                         R.raid_contribution("guard", 100, "guardian"))

    def test_reward_pool_has_hard_cap(self):
        self.assertLessEqual(R.raid_reward_pool(10**12, 99, 99), 2_000_000)

    def test_negative_contribution_cannot_mint_coins(self):
        self.assertGreaterEqual(R.raid_reward_pool(-10**9, 1, 1), 0)
        self.assertEqual(R.raid_contribution("strike", -500, "striker"), 0)

    def test_integration_member_score_rejects_negative_fields(self):
        self.assertEqual(S._member_score({"damage": -1, "support": -2, "guard": -3}), 0)
        self.assertEqual(S._member_score({"damage": 10, "support": 2, "guard": 3}), 15)


class OneSpecializationTable(unittest.TestCase):
    """The rules layer must not keep its own copy of the bonus table (no-duplicate rule)."""

    def test_rules_layer_delegates_to_the_owned_table(self):
        for key in W.SPECIALIZATIONS:
            self.assertEqual(R.specialization_bonus(key), W.specialization_mods(key))

    def test_rules_layer_defines_no_second_table(self):
        self.assertFalse(hasattr(R, "SPECIALIZATION_BONUS"))

    def test_specialization_unknown_is_empty(self):
        self.assertEqual(R.specialization_bonus("forged"), {})
        self.assertEqual(R.specialization_bonus(None), {})

    def test_specialization_bonus_is_a_copy(self):
        out = R.specialization_bonus("vanguard")
        out["damage"] = 99
        self.assertNotEqual(R.specialization_bonus("vanguard")["damage"], 99)

    def test_every_specialization_key_is_a_known_modifier(self):
        allowed = set(W.FACILITY_COMBAT_MODS.values()) | {"defense", "crit", "dodge", "reiatsu", "regen", "damage", "kido"}
        for key, bonus in W.SPECIALIZATIONS.items():
            for mod in bonus:
                self.assertIn(mod, allowed, f"{key} grants unknown modifier {mod}")


class ProgressionRules(unittest.TestCase):
    def test_endgame_tier_is_bounded(self):
        self.assertEqual(R.endgame_tier(1, 0, 0), 1)
        self.assertEqual(R.endgame_tier(9999, 999, 999), 10)

    def test_combat_mods_use_authoritative_facility_and_spec_tables(self):
        out = W.combat_mods({"training": 2}, "vanguard")
        self.assertGreater(out.get("damage", 0), 0)
        self.assertLessEqual(out["damage"], W.COMBAT_MOD_CAP)

    def test_combat_mods_do_not_leak_storage_into_damage(self):
        self.assertEqual(W.combat_mods({"storage": 10}, None), {})

    def test_combat_mods_without_domain_or_spec(self):
        self.assertEqual(W.combat_mods(None, None), {})

    def test_combat_mods_respect_the_cap_under_maximum_stacking(self):
        out = W.combat_mods({k: 10 for k in W.FACILITIES}, "vanguard")
        for key, value in out.items():
            self.assertLessEqual(value, W.COMBAT_MOD_CAP, key)

    def test_tracked_actions_are_server_codes(self):
        self.assertIn("at", S.TRACKED_ACTIONS)
        self.assertNotIn("999999_damage", S.TRACKED_ACTIONS)

    def test_guild_contract_goal_and_reward_scale_with_tier(self):
        self.assertGreater(R.guild_contract_goal("raid", 3), R.guild_contract_goal("raid", 1))
        self.assertGreater(R.guild_contract_reward("raid", 5)["gxp"],
                           R.guild_contract_reward("raid", 1)["gxp"])


class DatabaseCompatibility(unittest.TestCase):
    def test_required_collections_have_indexes(self):
        for name in (W.COL_EXPEDITIONS, W.COL_RAIDS, W.COL_CLAIMS, W.COL_CONTRACTS, W.COL_NEMESES):
            self.assertIn(name, database.INFINITE_WORLD_INDEXES)

    def test_reward_claim_id_is_exactly_once_key(self):
        self.assertEqual(W.COL_CLAIMS, "reward_claims")


if __name__ == "__main__":
    unittest.main()
