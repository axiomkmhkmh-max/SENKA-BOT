"""dec25_special: the two special dungeons. Data shapes, the scarce key recipes and that the catalog can actually supply them (no database)."""
import unittest

import data_crafting as C
import data_items as I
import dec25_special as S
from data_weapons import RARITIES


def keys_for(d):
    return {i: f"it_k13_{d}_{i}" for i in range(5)}


class Dec25Special(unittest.TestCase):
    def test_dungeon_table_is_complete(self):
        self.assertEqual(set(S.SPECIAL), {"ember_forge", "moonless_hollow"})
        for d, (fa, en, lvl, stages, boss, foes, k) in S.SPECIAL.items():
            self.assertTrue(fa and en and len(boss) == 2 and all(boss) and len(foes) >= 3, d)
            self.assertTrue(all(len(f) == 2 and all(f) for f in foes), d)
            self.assertGreater(lvl, 100)
            self.assertTrue(5 <= stages <= 12, d)
            self.assertGreater(k, 0)
            self.assertNotIn(d, I.DUNGEON_IDS)       # not installed by importing the module: only install() adds them

    def test_five_recipes_per_dungeon_with_unique_ids(self):
        seen = set()
        for d, row in S.SPECIAL.items():
            rs = S.key_recipes(d, keys_for(d), row[6])
            self.assertEqual([r["diff"] for r in rs], S.DIFFS)
            for r in rs:
                self.assertEqual(r["type"], "key")
                self.assertEqual(r["dungeon"], d)
                self.assertNotIn(r["id"], seen)
                seen.add(r["id"])
                self.assertTrue(r["in"] and r["coins"] > 0)

    def test_inputs_are_well_formed(self):
        for idx, needs in S.KEY_NEEDS.items():
            self.assertIn(idx, range(5))
            for req in needs:
                self.assertGreaterEqual(req["n"], 1)
                self.assertIn(req.get("g", "any"), C.GROUPS)
                self.assertTrue(0 <= req.get("t", 0) < len(RARITIES))
                self.assertIn(req.get("cat", "material"), {"material", "relic", "egg"})
        self.assertEqual(sorted(S.KEY_NEEDS), [0, 1, 2, 3, 4])

    def test_each_step_is_scarcer_than_the_one_before(self):
        def score(idx):
            return sum(r["n"] * (r.get("t", 0) + 1) ** 2 for r in S.KEY_NEEDS[idx])
        scores = [score(i) for i in range(5)]
        self.assertEqual(scores, sorted(scores))
        self.assertEqual(len(set(scores)), 5)

    def test_special_keys_cost_more_coins_than_normal_keys(self):
        for d, row in S.SPECIAL.items():
            for idx in range(1, 5):
                normal = 300 * idx * row[6]
                special = S.KEY_COIN_BASE * (idx + 1) * row[6]
                self.assertGreater(special, normal)

    def test_catalog_can_supply_every_requirement(self):
        for idx, needs in S.KEY_NEEDS.items():
            for req in needs:
                pool = [x for x in I.ALL.values() if C._fits(x, req) and not x.get("retired")]
                self.assertTrue(pool, (idx, req))

    def test_plan_inputs_needs_the_scarce_items(self):
        req = S.KEY_NEEDS[4]
        relics = [i for i, x in I.ALL.items() if x.get("category") == "relic" and x["rarity"] == "Mythic"]
        eggs = [i for i, x in I.ALL.items() if x.get("category") == "egg" and x["rarity"] == "Mythic"]
        mats5 = [i for i, x in I.ALL.items() if x.get("category") == "material" and x["rarity"] == "Mythic"]
        mats4 = [i for i, x in I.ALL.items() if x.get("category") == "material" and x["rarity"] == "Legendary" and not x.get("retired")]
        self.assertTrue(relics and eggs and mats4)
        bag = {relics[0]: 2, eggs[0]: 1, mats4[0]: 8}
        for m in mats5[:1]:
            bag[m] = 3
        if mats5:
            self.assertIsNotNone(C.plan_inputs(req, bag, I.ALL))
        self.assertIsNone(C.plan_inputs(req, {mats4[0]: 99}, I.ALL))        # common materials alone never open it
        self.assertIsNone(C.plan_inputs(req, {relics[0]: 2, mats4[0]: 99}, I.ALL))   # no Mythic egg

    def test_install_is_idempotent_flag(self):
        self.assertFalse(S._installed)


if __name__ == "__main__":
    unittest.main()
