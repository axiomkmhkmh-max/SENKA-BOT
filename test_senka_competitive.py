import unittest
from datetime import datetime, timezone

from service_competitive import CONTRACTS, contract_progress, utc_day, utc_month


class HunterContracts(unittest.TestCase):
    def test_contract_catalog_is_bounded_and_rewarded(self):
        self.assertEqual(CONTRACTS["first_claim"]["goal"], 1)
        self.assertEqual(CONTRACTS["triple_claim"]["goal"], 3)
        self.assertGreater(CONTRACTS["big_earner"]["reward"], 0)

    def test_progress_clamps_at_goal(self):
        self.assertEqual(contract_progress("triple_claim", 9, False)["progress"], 3)
        self.assertTrue(contract_progress("first_claim", 1, True)["complete"])
        self.assertFalse(contract_progress("first_claim", 0, False)["complete"])

    def test_unknown_contract_rejected(self):
        with self.assertRaises(ValueError):
            contract_progress("not-real", 1, False)


class OrganizationSeason(unittest.TestCase):
    def test_season_keys_are_utc(self):
        dt = datetime(2026, 12, 31, 23, 30, tzinfo=timezone.utc)
        self.assertEqual(utc_day(dt), "2026-12-31")
        self.assertEqual(utc_month(dt), "2026-12")


if __name__ == "__main__":
    unittest.main()
