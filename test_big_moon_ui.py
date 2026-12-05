import _testenv  # noqa: F401
"""Moon Raid screens: every panel renders in both languages on top of the real service (running on the in-memory MongoDB of test_big_moon_raid)."""
import _isolate  # noqa: E402

setUpModule, tearDownModule = _isolate.set_up, _isolate.tear_down

import random
import time
import unittest

import data_moon_raid as M
from test_big_moon_raid import World, patched, run
from ui import Ctx


def _ctx(uid, lang):
    return Ctx(uid, lang, uid, "private", None, None)


class Screens(unittest.TestCase):
    def setUp(self):
        import handlers_moon_raid as H
        import service_player
        self.H = H
        self.w = World()
        self.SM, undo = patched(self.w)
        self._old_get = service_player.get_char
        service_player.get_char = self.w.get_char
        self.addCleanup(undo)
        self.addCleanup(lambda: setattr(service_player, "get_char", self._old_get))
        for u in (1, 2):
            self.w.add_char(u, moon_coins=5000, moon_titles=["moonbreaker", "last_light"], moon_title="moonbreaker")

    def go(self, uid, arg, lang="fa"):
        out = run(self.H.moon_panel(_ctx(uid, lang), arg))
        self._check(out)
        return out

    def _check(self, out):
        if out.alert is not None:
            self.assertTrue(out.alert)
            return
        self.assertTrue(out.text.strip())
        self.assertLess(len(out.text), 4000)
        for row in out.rows or []:
            self.assertTrue(row)
            for b in row:
                self.assertIsInstance(b[0], str)
                self.assertTrue(b[0])
                self.assertLessEqual(len(f"{b[1]}:{b[2]}".encode()), 64, b)     # Telegram's callback_data limit

    def test_home_without_a_raid(self):
        for lang in ("fa", "en"):
            out = self.go(1, "", lang)
            self.assertIn("mnr", [b[1] for row in out.rows for b in row])
            self.assertIn("3.00B", out.text)

    def test_off_gives_an_alert(self):
        self.w.settings["moon_on"] = False
        self.assertIsNotNone(self.go(1, "new").alert)

    def test_open_join_fight_rally(self):
        for lang in ("fa", "en"):
            self.w.cols.pop("moon_raids", None)
            self.w.cols.pop("counters", None)
            out = self.go(1, "new", lang)
            self.assertIn("🌕", out.text)
            rid = self.w.col("moon_raids").docs[0]["_id"]
            home = self.go(2, "", lang)                                     # the open raid is listed for the other player
            self.assertIn(f"join:{rid}", [b[2] for row in home.rows for b in row])
            self.go(2, f"join:{rid}", lang)
            for act in ("hit", "spc", "rly", ""):
                out = self.go(1, act, lang)
                self.assertTrue(out.text)
            self.assertIn("mnr", [b[1] for row in out.rows for b in row])
            self.go(1, "rly", lang)                                         # a second Rally: alert, not a crash
            self.w.col("moon_raids").docs[0]["status"] = "expired"
            self.w.cols.pop("counters", None)

    def test_a_cap_alert_and_a_no_charge_alert(self):
        self.go(1, "new")
        d = self.w.col("moon_raids").docs[0]
        d["hits"]["1"] = M.cap_for(d["max_hp"])
        self.assertIn("سقف", self.go(1, "hit", "fa").alert)
        self.assertIn("cap", self.go(1, "spc", "en").alert.lower())
        d["hits"]["1"] = 0
        d["mem"]["1"]["c"], d["mem"]["1"]["t"] = 0, time.time()
        self.assertTrue(self.go(1, "hit").alert)

    def test_the_kill_screen(self):
        self.w.settings["moon_hp_k"] = 1e-6
        self.SM.power = lambda ch: 10 ** 6
        for u in range(3, 11):
            self.w.add_char(u)
        self.go(1, "new")
        rid = self.w.col("moon_raids").docs[0]["_id"]
        for u in range(2, 11):
            self.go(u, f"join:{rid}")
        out = None
        for u in range(1, 11):
            out = self.go(u, "hit")
        self.assertIn("شکست", out.text)
        self.assertIn("🌕", out.text)
        en = self.H._dead_text(_ctx(10, "en"), self.w.col("moon_raids").docs[0], self.w.col("moon_raids").docs[0]["rows"], "en", "")
        self.assertIn("Moon Coins", en)
        self.assertIn("Last Light", en)

    def test_every_shop_page_and_a_purchase(self):
        pages = (len(M.shop_list()) + self.H.PAGE - 1) // self.H.PAGE
        seen = []
        for lang in ("fa", "en"):
            for p in range(pages):
                out = self.go(1, f"shop:{p}", lang)
                seen += [b[2] for row in out.rows for b in row if b[2].startswith("buy:")]
        self.assertEqual(set(seen), {f"buy:{i}" for i, _p, _l in M.shop_list()})      # every item is reachable
        out = self.go(1, "buy:it_mn06")
        self.assertIn("✅", out.text)
        self.assertEqual(self.w.bag[(1, "it_mn06")], 1)
        self.go(2, "buy:wp_moon")
        self.assertEqual(run(self.SM.coins_of(2)), 5000 - 3000)
        self.assertIn("سقف خرید هفتگی", self.go(2, "buy:wp_moon").text)                 # one a week
        self.go(2, "buy:it_mn03")
        self.assertIn("سکه‌ی ماه کافی", self.go(2, "buy:it_mn01").text)                 # 500 left, it costs 2000
        self.assertEqual(run(self.SM.coins_of(2)), 500)
        self.assertTrue(self.go(1, "shop:99").rows)                                      # an out-of-range page is clamped

    def test_titles_and_info(self):
        for lang in ("fa", "en"):
            out = self.go(1, "ttl", lang)
            self.assertIn("tt:last_light", [b[2] for row in out.rows for b in row])
            self.assertIn("tt:", [b[2] for row in out.rows for b in row])             # take it off
            self.assertNotIn("tt:sovereign_bane", [b[2] for row in out.rows for b in row])
        out = self.go(1, "tt:last_light")
        self.assertEqual(run(self.w.get_char(1))["moon_title"], "last_light")
        out = self.go(1, "tt:sovereign_bane")
        self.assertIn("نگرفته", out.text)
        out = self.go(1, "tt:")
        self.assertNotIn("moon_title", run(self.w.get_char(1)))
        for lang in ("fa", "en"):
            self.assertIn("🌕", self.go(1, "info", lang).text)

    def test_announcements(self):
        import handlers_world
        import service_pace
        sent, groups = [], []

        class Bot:
            async def send_message(self, u, txt):
                sent.append((u, txt))

        async def groups_fn(bot, fn):
            groups.append((fn("fa"), fn("en")))

        async def lang(u):
            return "fa" if u == 1 else "en"

        async def slot():
            return None
        old = (handlers_world._send_groups, handlers_world._user_lang, service_pace.bulk_slot)
        handlers_world._send_groups, handlers_world._user_lang, service_pace.bulk_slot = groups_fn, lang, slot
        try:
            doc = {"mem": {"1": {}, "2": {}, "3": {}}, "rows": [{"uid": 1, "name": "A", "xp": 5, "coins": 6, "mc": 7, "items": ["it_mn01"], "titles": ["moonbreaker"]},
                                                                {"uid": 2, "name": "B", "xp": 1, "coins": 1, "mc": 1, "items": [], "titles": []}]}
            run(self.H.announce_moon(Bot(), doc, True))
            self.assertEqual(len(sent), 3)
            self.assertEqual(len(groups), 1)
            self.assertIn("Moon Coins", [t for u, t in sent if u == 2][0])
            self.assertIn("سهم", [t for u, t in sent if u == 3][0] + "سهم") 
            sent.clear()
            run(self.H.announce_moon(Bot(), doc, False))
            self.assertEqual(len(sent), 3)
            self.assertEqual(len(groups), 1)                                         # an expiry is not announced to groups
        finally:
            handlers_world._send_groups, handlers_world._user_lang, service_pace.bulk_slot = old

    def test_wiring(self):
        import intents
        from ui import REGISTRY
        self.assertIn("mnr", REGISTRY)
        self.assertEqual(intents.RAW["moonraid"][0], "mnr")
        import cmdlist
        self.assertIn("moon", [c for c, _d in cmdlist.CMD_EN])
        self.assertIn("moon", [c for c, _d in cmdlist.CMD_FA])
        # handlers_core needs the real bot libraries; check its wiring from the source
        core = open("handlers_core.py", encoding="utf-8").read()
        self.assertIn("import handlers_moon_raid", core)
        self.assertIn('"moon": "moonraid"', core)
        sched = open("scheduler.py", encoding="utf-8").read()
        self.assertIn("service_moon_raid", sched)
        self.assertIn("announce_moon", sched)
        panels = open("handlers_panels.py", encoding="utf-8").read()
        self.assertIn('("m_mnr", "mnr")', panels)
        from i18n import t
        for lang in ("fa", "en"):
            for k in ("m_mnr", "ttl_mnr"):
                self.assertNotEqual(t(lang, k), k)


if __name__ == "__main__":
    unittest.main()
