import os
import unittest

for key, value in {"BOT_TOKEN": "1:test", "MONGODB_URI": "mongodb://localhost:1/test",
                   "OWNER_ID": "1", "HMAC_SECRET": "x" * 40}.items():
    os.environ.setdefault(key, value)


class HunterRanks(unittest.TestCase):
    def test_rank_thresholds(self):
        from service_hunters import hunter_rank
        self.assertEqual(hunter_rank(0)["en"], "Rookie")
        self.assertEqual(hunter_rank(3)["en"], "Tracker")
        self.assertEqual(hunter_rank(10)["en"], "Seeker")
        self.assertEqual(hunter_rank(25)["en"], "Reaper")
        self.assertEqual(hunter_rank(50)["en"], "Shadow")
        self.assertEqual(hunter_rank(100)["en"], "Warden")

    def test_next_rank_threshold(self):
        from service_hunters import hunter_rank
        self.assertEqual(hunter_rank(9)["next_claims"], 10)
        self.assertIsNone(hunter_rank(100)["next_claims"])


class OrganizationProgression(unittest.TestCase):
    def test_level_progression_and_cap(self):
        from service_organizations import ORG_LEVEL_CAP, org_level, org_next_xp
        self.assertEqual(org_level(0), 1)
        self.assertEqual(org_level(249), 1)
        self.assertEqual(org_level(250), 2)
        self.assertEqual(org_level(500), 3)
        self.assertEqual(org_level(100000), ORG_LEVEL_CAP)
        self.assertEqual(org_next_xp(ORG_LEVEL_CAP), 0)

    def test_next_level_threshold(self):
        from service_organizations import org_next_xp
        self.assertEqual(org_next_xp(1), 250)
        self.assertEqual(org_next_xp(5), 1250)


class Rivalry(unittest.TestCase):
    def test_pair_key_is_order_independent(self):
        from service_rivalry import pair_key
        self.assertEqual(pair_key(10, 20), pair_key(20, 10))

    def test_winner_is_assigned_to_the_correct_side(self):
        from service_rivalry import winner_field
        self.assertEqual(winner_field(10, 10, 20), "wins_low")
        self.assertEqual(winner_field(20, 10, 20), "wins_high")


class HallOfFame(unittest.TestCase):
    def test_record_ids_are_stable_and_category_scoped(self):
        from service_hall import record_id
        self.assertEqual(record_id("season", "12", 1), "season:12:1")
        self.assertNotEqual(record_id("season", "12", 1), record_id("pvp", "12", 1))
        self.assertEqual(record_id("rivalry", "10:20"), "rivalry:10:20:1")

    def test_unknown_category_is_rejected(self):
        from service_hall import record_id
        with self.assertRaises(ValueError):
            record_id("unknown", "x", 1)


if __name__ == "__main__":
    unittest.main()
