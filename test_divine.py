"""Tests for the Divine tier (data_divine.py, dec27_divine.py). Pure: no database, no Telegram."""
import random
import unittest

from data_divine import DIVINE_BY_KIND, DIVINE_ITEM_IDS, DIVINE_ITEMS

BAG_EFFECTS = {"hp", "reiatsu", "buff", "xp", "bond", "kido_book", "pet", "relic", "cosmetic", "mat"}


class DivineData(unittest.TestCase):
    def test_twenty_of_each_of_nine_kinds(self):
        self.assertEqual(len(DIVINE_BY_KIND), 9)
        for kind, items in DIVINE_BY_KIND.items():
            self.assertEqual(len(items), 20, kind)
        self.assertEqual(len(DIVINE_ITEMS), 180)

    def test_ids_and_names_unique(self):
        self.assertEqual(len(set(DIVINE_ITEM_IDS)), 180)
        self.assertEqual(len({x["name_en"] for x in DIVINE_ITEMS}), 180)
        self.assertEqual(len({x["name_fa"] for x in DIVINE_ITEMS}), 180)

    def test_flags_keep_them_out_of_pools_and_trade(self):
        for x in DIVINE_ITEMS:
            self.assertEqual(x["rarity"], "Divine")
            self.assertTrue(x["divine"] and x["special"])
            self.assertFalse(x["tradeable"])

    def test_only_effect_types_the_bag_handles(self):
        for x in DIVINE_ITEMS:
            if x["category"] == "accessory":
                self.assertEqual(x["slot"], "accessory")
                self.assertTrue(x["stats"]["bonus"] > 0 and x["stats"]["bonus2"] > 0)
            else:
                self.assertIn(x["effect"]["type"], BAG_EFFECTS, x["_id"])

    def test_stronger_than_legendary_accessories(self):
        # data_pack7 Legendary tops out at +115 / +46 and level 240
        for x in DIVINE_BY_KIND["ring"] + DIVINE_BY_KIND["necklace"]:
            self.assertGreater(x["stats"]["bonus"], 115)
            self.assertGreater(x["level_req"], 240)

    def test_roll_divine_odds(self):
        from dec27_divine import roll_divine
        rng = random.Random(1)
        hits = [roll_divine(0.02, rng) for _ in range(20000)]
        got = [h for h in hits if h]
        self.assertTrue(250 < len(got) < 550)  # ~2% of 20000 = 400
        self.assertTrue(all(h in DIVINE_ITEM_IDS for h in got))
        self.assertIsNone(roll_divine(0.0, rng))

    def test_extend_tables_is_safe_and_idempotent(self):
        import data_weapons as W
        from dec27_divine import extend_tables
        extend_tables()
        self.assertEqual(W.RARITIES[-1], "Divine")
        self.assertEqual(W.RARITIES.count("Divine"), 1)
        self.assertEqual(extend_tables(), [])  # second call changes nothing
        self.assertIn("Divine", W.RARITY_FA)
        self.assertIn("Divine", W.RARITY_ICON)


if __name__ == "__main__":
    unittest.main()
