import _testenv  # noqa: F401
"""Crafting guidance: what a recipe makes, which materials fit, what is spent, what is missing, and the new screens."""
import _isolate  # noqa: E402

setUpModule, tearDownModule = _isolate.set_up, _isolate.tear_down

import asyncio
import unittest

import craftinfo as CI
from data_crafting import RARITIES, plan_inputs
from data_items import ALL
from service_crafting import RECIPE_BY_ID, RECIPES
from ui import Ctx


def mats(group, rarity="Common"):
    return [i for i, x in ALL.items() if x["category"] == "material" and (x.get("effect") or {}).get("group") == group and x["rarity"] == rarity
            and not x.get("retired")]


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


class Pure(unittest.TestCase):
    def test_readiness_matches_the_real_plan(self):
        r = RECIPE_BY_ID["key_trial_1"]                       # hard x3 (any colour) + any x2 (uncommon+)
        self.assertFalse(CI.is_ready(r, {}, ALL))
        hard = mats("hard")[0]
        items = {hard: 3}
        self.assertFalse(CI.is_ready(r, items, ALL))
        self.assertEqual(CI.is_ready(r, items, ALL), plan_inputs(r["in"], items, ALL) is not None)
        items = {hard: 3, mats("hard", "Uncommon")[0]: 2}
        self.assertTrue(CI.is_ready(r, items, ALL))
        self.assertEqual(CI.missing_lines(r, items, ALL, "en"), [])

    def test_missing_lines_say_how_many(self):
        r = RECIPE_BY_ID["key_trial_1"]
        lines = CI.missing_lines(r, {mats("hard")[0]: 1}, ALL, "en")
        self.assertTrue(any("2 more Hardened material" in x for x in lines))
        self.assertTrue(any("2 more Any material" in x for x in lines))
        fa = CI.missing_lines(r, {}, ALL, "fa")
        self.assertTrue(all(x.startswith("❗") for x in fa))

    def test_material_lines_list_what_the_bag_holds(self):
        r = RECIPE_BY_ID["key_trial_1"]
        hard = mats("hard")[0]
        text = "\n".join(CI.material_lines(r, {hard: 4}, ALL, "en", lambda i, L: ALL[i]["name_en"]))
        self.assertIn(ALL[hard]["name_en"] + " ×4", text)
        self.assertIn("you have: 4", text)
        self.assertIn("None in your bag", text)               # nothing fits the second requirement yet

    def test_spend_lines_use_the_cheapest(self):
        r = RECIPE_BY_ID["key_trial_1"]
        cheap, dear = mats("hard")[0], mats("hard", "Rare")[0]
        items = {cheap: 3, dear: 5}
        spent = plan_inputs(r["in"], items, ALL)
        self.assertEqual(spent.get(cheap), 3)
        line = CI.spend_lines(r, items, ALL, "en", lambda i, L: i)[0]
        self.assertIn(cheap, line)
        self.assertEqual(CI.spend_lines(r, {}, ALL, "en"), [])

    def test_what_it_is_for_keys_and_potions(self):
        key = "\n".join(CI.what_it_is(RECIPE_BY_ID["key_menos_forest_2"], ALL, "en"))
        self.assertIn("Menos Forest", key)
        self.assertIn("nightmare", key)
        self.assertIn("level 30", key)
        self.assertIn("×3", key)                                # nightmare rewards
        fa = "\n".join(CI.what_it_is(RECIPE_BY_ID["key_menos_forest_2"], ALL, "fa"))
        self.assertIn("جنگل منوس", fa)
        self.assertIn("کابوس", fa)
        pot = "\n".join(CI.what_it_is(RECIPE_BY_ID["pot_hp_0"], ALL, "en"))
        self.assertIn("+5% defence for 45 minutes", pot)
        rei = "\n".join(CI.what_it_is(RECIPE_BY_ID["pot_reiatsu_0"], ALL, "en"))
        self.assertIn("restores 15% reiatsu", rei)

    def test_every_recipe_has_a_summary_and_an_explanation(self):
        for r in RECIPES:
            for lang in ("fa", "en"):
                self.assertTrue(CI.summary_line(r, ALL, lang), (r["id"], lang))
                self.assertGreaterEqual(len(CI.what_it_is(r, ALL, lang)), 2, r["id"])

    def test_craftable_now_and_closest(self):
        self.assertEqual(CI.craftable_now(RECIPES, {}, ALL), [])
        items = {mats("spirit")[0]: 2, mats("reishi")[0]: 2, mats("hard")[0]: 3, mats("hard", "Uncommon")[0]: 2}
        ids = {r["id"] for r in CI.craftable_now(RECIPES, items, ALL)}
        self.assertIn("key_trial_1", ids)
        near = CI.closest(RECIPES, {mats("hard")[0]: 2}, ALL, 3)
        self.assertEqual(len(near), 3)
        self.assertTrue(all(not CI.is_ready(r, {mats("hard")[0]: 2}, ALL) for r in near))

    def test_guide_texts(self):
        for lang in ("fa", "en"):
            text = "\n".join(CI.guide(lang))
            for g in ("reishi", "spirit", "hard"):
                self.assertIn(CI.group_name(g, lang), text)


class Screens(unittest.TestCase):
    def setUp(self):
        import handlers_world as HW
        self.HW = HW
        self.items = {}
        self._old = (HW.inv_get, HW.get_char, HW.game_settings)

        async def inv_get(uid):
            return {"items": dict(self.items)}

        async def get_char(uid):
            return {"user_id": uid, "level": 300, "race": "shinigami", "name": "P", "coins": 10 ** 9}

        async def settings():
            from config import GAME_DEFAULTS
            return dict(GAME_DEFAULTS)
        HW.inv_get, HW.get_char, HW.game_settings = inv_get, get_char, settings
        self.addCleanup(lambda: setattr(HW, "inv_get", self._old[0]) or setattr(HW, "get_char", self._old[1]) or setattr(HW, "game_settings", self._old[2]))

    def ctx(self, lang):
        return Ctx(1, lang, 1, "private", None, None)

    def check(self, out):
        self.assertTrue(out.text.strip())
        self.assertLess(len(out.text), 4000)
        for row in out.rows or []:
            for b in row:
                self.assertLessEqual(len(f"{b[1]}:{b[2]}".encode()), 64, b)

    def test_hub_and_lists(self):
        for lang in ("fa", "en"):
            out = run(self.HW.craft_hub(self.ctx(lang), ""))
            self.check(out)
            codes = [b[1] for row in out.rows for b in row]
            self.assertIn("crn", codes)
            self.assertIn("crg", codes)
            for fn, arg in ((self.HW.craft_potions, ""), (self.HW.craft_keys, "0"), (self.HW.craft_keys, "3")):
                out = run(fn(self.ctx(lang), arg))
                self.check(out)
                self.assertIn("▫️", out.text)                    # a line per recipe, not only buttons

    async def _poor_char(self, uid):
        return {"user_id": uid, "level": 300, "race": "shinigami", "name": "P", "coins": 0}

    def test_recipe_view_explains_and_shows_the_gap(self):
        self.items = {mats("hard")[0]: 1}
        out = run(self.HW.craft_view(self.ctx("en"), "key_trial_1"))
        self.check(out)
        self.assertIn("Dungeon key", out.text)
        self.assertIn("Soul Society Trial", out.text)
        self.assertIn("more Hardened material", out.text)       # what is still missing
        self.assertNotIn("crd", [b[1] for row in out.rows for b in row])   # nothing to craft yet
        self.items = {mats("hard")[0]: 3, mats("hard", "Uncommon")[0]: 2}
        out = run(self.HW.craft_view(self.ctx("fa"), "key_trial_1"))
        self.check(out)
        self.assertIn("🧾", out.text)                           # what will be used up
        self.assertIn("crd", [b[1] for row in out.rows for b in row])
        self.HW.get_char = self._poor_char                       # same materials, not enough coins: no craft button
        out = run(self.HW.craft_view(self.ctx("en"), "key_trial_1"))
        self.assertNotIn("crd", [b[1] for row in out.rows for b in row])
        self.assertIn("❗", out.text)

    def test_craftable_now_screen(self):
        out = run(self.HW.craft_now(self.ctx("en"), ""))
        self.check(out)
        self.assertIn("Closest to ready", out.text)
        self.assertTrue(any(b[1] == "crw" for row in out.rows for b in row))
        self.items = {mats("hard")[0]: 3, mats("hard", "Uncommon")[0]: 2, mats("spirit")[0]: 2, mats("reishi")[0]: 2}
        out = run(self.HW.craft_now(self.ctx("fa"), ""))
        self.check(out)
        self.assertIn("همین الان", out.text)
        self.assertIn("crw", [b[1] for row in out.rows for b in row])
        hub = run(self.HW.craft_hub(self.ctx("en"), ""))
        self.assertIn("Craftable now (", hub.text + str(hub.rows))

    def test_guide_screen(self):
        for lang in ("fa", "en"):
            self.check(run(self.HW.craft_guide(self.ctx(lang), "")))


if __name__ == "__main__":
    unittest.main()
