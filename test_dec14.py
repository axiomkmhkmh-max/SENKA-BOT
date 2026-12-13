"""Dec 14: 22 dungeons, 34 events, 131 items, the admin sets and the one-time gift (pure checks, a fake database for the gift)."""
import _isolate  # noqa: E402  (this file installs the pack into the catalogue: keep that private to it)

_STATE = _isolate.begin()

import _testenv  # noqa: E402,F401  (lets the suite run without motor / aiogram)
import unittest  # noqa: E402
from unittest import mock  # noqa: E402

import data_crafting as C
import data_items as I
import data_races as R
import data_war as WR
import data_world as W
import dec14_content as D
import dec14_items as X
import dec14_patch as P
import service_crafting as SCR

_KEEP = _isolate.end(_STATE)


def setUpModule():
    _isolate.set_up(_KEEP)


tearDownModule = _isolate.tear_down


class Dec14Content(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(D.DUNGEONS14), 20)
        self.assertGreaterEqual(len(D.EVENTS14), 30)
        self.assertGreaterEqual(len(X.build_general()), 125)

    def test_dungeon_rows(self):
        for k, (fa, en, lvl, stages, boss, foes, price_k) in D.DUNGEONS14.items():
            self.assertTrue(fa and en and len(boss) == 2 and len(foes) == 3, k)
            self.assertGreaterEqual(stages, 4)
            self.assertGreaterEqual(price_k, 1)

    def test_event_rows(self):
        points = {"elite_win", "pve_win", "boss_hit", "pvp_win", "explore", "key", "dungeon_clear"}
        for k, row in D.EVENTS14.items():
            e = D.event_dict(row)
            self.assertTrue(set(e["pts"]) <= points, k)
            self.assertEqual(len(e["mods"]), 4)
            self.assertIn(e["like"], WR.WARS, k)

    def test_item_ids_unique_and_new(self):
        sets = [i for rows in X.build_toshiro().values() for i in rows] + X.build_rangiku() + X.build_urahara()
        ids = [i["_id"] for i in X.build_general() + sets]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_item_is_well_formed(self):
        sets = [i for rows in X.build_toshiro().values() for i in rows] + X.build_rangiku() + X.build_urahara()
        for it in X.build_general() + sets:
            for key in ("_id", "item_id", "category", "subtype", "name_en", "name_fa", "desc_en", "desc_fa", "rarity", "stats", "effect", "slot",
                        "level_req", "base_price", "sell_price", "tradeable", "stack_max"):
                self.assertIn(key, it)
            self.assertIn(it["rarity"], I.RARITIES)
            if it["category"] == "accessory":
                self.assertEqual(it["slot"], "accessory")
                self.assertIn(it["stats"]["stat"], I.STATS)
            if it["category"] in ("potion", "charm"):
                self.assertIn(it["effect"]["type"], ("buff", "konpaku"))
            if it["category"] == "relic":
                self.assertEqual(it["effect"]["type"], "relic")

    def test_sets_are_gifts_and_toshiro_is_stronger(self):
        sets = [i for rows in X.build_toshiro().values() for i in rows] + X.build_rangiku() + X.build_urahara()
        self.assertTrue(all(not i["tradeable"] and i["level_req"] == 1 for i in sets))

        def best(items):
            return max((i["stats"]["bonus"] + i["stats"].get("bonus2", 0)) for i in items if i["category"] == "accessory")
        toshiro = [i for rows in X.build_toshiro().values() for i in rows]
        self.assertGreater(best(toshiro), best(X.build_rangiku()))
        self.assertGreater(best(toshiro), best(X.build_urahara()))
        rar = {r: n for n, r in enumerate(I.RARITIES)}
        self.assertGreater(max(rar[i["rarity"]] for i in toshiro), max(rar[i["rarity"]] for i in X.build_rangiku() + X.build_urahara()))


class Dec14Install(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ok = P.install()

    def test_installed(self):
        self.assertTrue(self.ok)
        for d in D.DUNGEONS14:
            self.assertIn(d, R.DUNGEONS)
            self.assertIn(d, R.DUNGEON_ENEMIES)
            self.assertIn(d, C.DUNGEON_IDS)
            self.assertIn(d, C._KEY_COST_K)
            for i in range(5):
                self.assertIn(f"it_k14_{d}_{i}", I.ALL)
            self.assertIn(f"key_{d}_1", SCR.RECIPE_BY_ID)
        for k in D.EVENTS14:
            self.assertIn(k, W.EVENTS)
            self.assertIn(k, W.EVENT_KINDS)
            self.assertIn(k, WR.WARS)
            self.assertIn(k, WR.WAR_STORY)

    def test_install_twice_adds_nothing(self):
        n_items, n_recipes, n_events = len(I.ITEMS), len(SCR.RECIPES), len(W.EVENT_KINDS)
        P.install()
        self.assertEqual((len(I.ITEMS), len(SCR.RECIPES), len(W.EVENT_KINDS)), (n_items, n_recipes, n_events))

    def test_shared_items_enter_drops_and_gifts_do_not(self):
        for it in X.build_general():
            self.assertIn(it["_id"], I.ALL)
            if it["tradeable"]:
                self.assertIn(it["_id"], I.BY_RARITY[it["rarity"]])
        for rows in X.build_toshiro().values():
            for it in rows:
                self.assertIn(it["_id"], I.ALL)
                self.assertNotIn(it["_id"], I.BY_RARITY[it["rarity"]])

    def test_old_toshiro_pieces_are_found(self):
        old = P.toshiro_existing_ids()
        for iid in ("ac_160", "ac_225", "ac_226", "ac_475"):
            self.assertIn(iid, old)
        self.assertFalse([i for i in old if i.startswith(("it_t14_", "it_n14_", "it_g14_"))])

    def test_messages_list_everything_and_fit_telegram(self):
        plan = P.gift_plan()
        admin, owner = P.build_messages(plan, "ok", "<code>1</code>")
        for text in (admin, owner):
            for iid in plan["rangiku"] + plan["urahara"] + plan["old_toshiro"] + [i for _, ids in plan["toshiro"] for i in ids]:
                self.assertIn(I.ALL[iid]["name_fa"], text)
            for chunk in P._split(text):
                self.assertLessEqual(len(chunk), 4096)


class _FakeCol:
    def __init__(self, store):
        self.store = store

    async def find_one(self, q):
        return self.store.get(q["_id"])

    async def update_one(self, q, upd, upsert=False):
        new = q["_id"] not in self.store
        doc = self.store.setdefault(q["_id"], {"_id": q["_id"]}) if (upsert or not new) else None
        if new and upsert:
            doc.update(upd.get("$setOnInsert", {}))
        doc.update(upd.get("$set", {}))
        return mock.Mock(upserted_id=q["_id"] if new and upsert else None)

    async def delete_one(self, q):
        self.store.pop(q["_id"], None)


class Dec14Gift(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        P.install()
        self.store, self.bag, self.sent = {}, {}, []

        async def inv_add(uid, iid, qty=1, force=False, keep=False):
            self.bag[(uid, iid)] = self.bag.get((uid, iid), 0) + qty
            return True

        async def artifact_give(aid, uid, replace=True):
            return "ok", None

        self.bot = mock.Mock()

        async def send_message(uid, text):
            self.sent.append((uid, text))
        self.bot.send_message = send_message
        self.patches = [mock.patch("database.col", lambda name: _FakeCol(self.store)),
                        mock.patch("service_economy.inv_add", inv_add),
                        mock.patch("service_admin_tools.artifact_give", artifact_give)]
        for p in self.patches:
            p.start()
        self.char = {"user_id": P.ADMIN_GIFT_ID}
        self.patches.append(mock.patch("service_player.get_char", self._get_char))
        self.patches[-1].start()

    async def _get_char(self, uid):
        return self.char

    async def asyncTearDown(self):
        for p in self.patches:
            p.stop()

    async def test_gift_is_given_once_and_both_are_told(self):
        r = await P.grant_gifts(self.bot)
        self.assertTrue(r["done"])
        plan = P.gift_plan()
        want = [i for _, ids in plan["toshiro"] for i in ids] + plan["old_toshiro"] + plan["rangiku"] + plan["urahara"]
        self.assertEqual(r["items"], len(want))
        for iid in want:
            self.assertEqual(self.bag[(P.ADMIN_GIFT_ID, iid)], 1)
        self.assertEqual({u for u, _ in self.sent}, {P.ADMIN_GIFT_ID, P.OWNER_NOTIFY_ID})
        before = dict(self.bag)
        n_sent = len(self.sent)
        again = await P.grant_gifts(self.bot)
        self.assertTrue(again["skipped"])
        self.assertEqual(self.bag, before)
        self.assertEqual(len(self.sent), n_sent)

    async def test_unregistered_admin_waits_and_owner_is_told_once(self):
        self.char = None
        r = await P.grant_gifts(self.bot)
        self.assertEqual(r["reason"], "noreg")
        await P.grant_gifts(self.bot)
        self.assertEqual([u for u, _ in self.sent], [P.OWNER_NOTIFY_ID])
        self.assertFalse(self.bag)
        self.char = {"user_id": P.ADMIN_GIFT_ID}
        self.assertTrue((await P.grant_gifts(self.bot))["done"])


if __name__ == "__main__":
    unittest.main()
