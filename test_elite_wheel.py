"""Dec 9: elite (strong-player) wheel, free spins 10/day, and the six elite items."""
import unittest

from data_elite import ELITE_ITEMS, ELITE_ITEM_IDS
from data_wheels import ELITE_COIN_MULT, ELITE_WHEELS, WHEELS, min_level, wheel_by_id

KNOWN_EFFECTS = {"hp", "reiatsu", "buff", "relic", "kido_book", "pet", "cosmetic", "mat"}


class EliteWheel(unittest.TestCase):
    def test_free_spins_are_ten_a_day(self):
        with open("config.py", encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn('"wheel_free_daily": 10,', src)

    def test_elite_wheel_exists_and_needs_level_150(self):
        w = wheel_by_id("w_elite")
        self.assertIsNotNone(w)
        self.assertEqual(w["cat"], "elite")
        self.assertEqual(min_level("w_elite"), 150)
        self.assertEqual(min_level("w_yamamoto"), 0)
        self.assertIn("w_elite", ELITE_WHEELS)

    def test_elite_pays_more_coins(self):
        self.assertGreater(ELITE_COIN_MULT, 1)

    def test_elite_is_not_the_most_expensive_wheel(self):
        top = max(WHEELS.values(), key=lambda w: w["base_cost"])
        self.assertEqual(top["id"], "w_yamamoto")


class EliteItems(unittest.TestCase):
    def test_six_unique_mythic_bound_items(self):
        self.assertEqual(len(ELITE_ITEMS), 6)
        self.assertEqual(len(set(ELITE_ITEM_IDS)), 6)
        self.assertEqual(len({x["name_en"] for x in ELITE_ITEMS}), 6)
        for x in ELITE_ITEMS:
            self.assertEqual(x["rarity"], "Mythic", x["_id"])
            self.assertFalse(x["tradeable"], x["_id"])
            self.assertTrue(x["special"], x["_id"])
            self.assertIn(x["effect"]["type"], KNOWN_EFFECTS, x["_id"])
            self.assertGreater(x["base_price"], 0)

    def test_relics_use_known_kinds(self):
        for x in ELITE_ITEMS:
            if x["category"] == "relic":
                self.assertIn(x["effect"]["kind"], ("dmg", "xp"), x["_id"])
                self.assertGreater(x["effect"]["v"], 0)

    def test_ids_do_not_collide_with_existing_items(self):
        # Dec 9 bug: it_e001..it_e003 were already the Legendary eggs and got overwritten. Ids must be unique in ITEMS.
        from data_items import ITEMS
        ids = [x["_id"] for x in ITEMS]
        for iid in ELITE_ITEM_IDS:
            self.assertEqual(ids.count(iid), 1, iid)

    def test_registered_in_the_item_table(self):
        from data_items import ALL
        for iid in ELITE_ITEM_IDS:
            self.assertIn(iid, ALL)


if __name__ == "__main__":
    unittest.main()
