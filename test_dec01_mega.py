"""Dec 1 mega update: XP boost, level-up rewards, happy hour and Soul Rush (the automatic race event).
No MongoDB / Telegram needed: the race service runs against a small in-memory fake of the collections it uses."""
import _isolate  # noqa: E402

setUpModule, tearDownModule = _isolate.set_up, _isolate.tear_down

import asyncio
import copy
import sys
import time
import types
import unittest
from types import SimpleNamespace

from config import GAME_DEFAULTS
import data_boost as B
import data_race as R


# ---- tiny in-memory MongoDB -----------------------------------------------------------------------------------------------
def _get(d, path):
    for p in path.split("."):
        if not isinstance(d, dict) or p not in d:
            return None
        d = d[p]
    return d


def _setp(d, path, v):
    ps = path.split(".")
    for p in ps[:-1]:
        d = d.setdefault(p, {})
    d[ps[-1]] = v


def _match(d, q):
    for k, v in q.items():
        have = _get(d, k)
        if isinstance(v, dict) and any(x.startswith("$") for x in v):
            for op, arg in v.items():
                if op == "$ne" and have == arg:
                    return False
                if op == "$lte" and not (have is not None and have <= arg):
                    return False
                if op == "$in" and have not in arg:
                    return False
        elif have != v:
            return False
    return True


class Res:
    def __init__(self, n):
        self.modified_count = n


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, key, direction=1):
        self.rows.sort(key=lambda d: d.get(key, 0), reverse=direction < 0)
        return self

    def limit(self, n):
        self.rows = self.rows[:n]
        return self

    def __aiter__(self):
        self._it = iter(self.rows)
        return self

    async def __anext__(self):
        try:
            return copy.deepcopy(next(self._it))
        except StopIteration:
            raise StopAsyncIteration


class FakeCol:
    def __init__(self):
        self.docs = []

    def _find(self, q):
        return next((d for d in self.docs if _match(d, q)), None)

    async def find_one(self, q, proj=None):
        d = self._find(q)
        return copy.deepcopy(d) if d else None

    def find(self, q=None):
        return Cursor([d for d in self.docs if _match(d, q or {})])

    async def insert_one(self, doc):
        if "_id" in doc and self._find({"_id": doc["_id"]}):
            raise sys.modules["pymongo.errors"].DuplicateKeyError("duplicate _id")
        self.docs.append(copy.deepcopy(doc))

    def _apply(self, d, upd):
        for k, v in (upd.get("$set") or {}).items():
            _setp(d, k, v)
        for k, v in (upd.get("$inc") or {}).items():
            _setp(d, k, (_get(d, k) or 0) + v)

    async def update_one(self, q, upd, upsert=False):
        d = self._find(q)
        if d is None and upsert:
            d = {k: v for k, v in q.items() if not isinstance(v, dict)}
            for k, v in (upd.get("$setOnInsert") or {}).items():
                _setp(d, k, v)
            self.docs.append(d)
            self._apply(d, upd)
            return Res(1)
        if d is None:
            return Res(0)
        self._apply(d, upd)
        return Res(1)

    async def find_one_and_update(self, q, upd, return_document=0, upsert=False):
        d = self._find(q)
        if d is None:
            return None
        before = copy.deepcopy(d)
        self._apply(d, upd)
        return copy.deepcopy(d) if return_document == 1 else before


DB: dict = {}
PAID: list = []
CHARS: dict = {}


def col(name):
    return DB.setdefault(name, FakeCol())


async def game_settings():
    return dict(GAME_DEFAULTS)


async def get_char(uid):
    return CHARS.get(uid)


async def add_xp(uid, amount, source="", apply_rate=True, ch=None):
    PAID.append(("xp", uid, amount, source))
    return ch, 0, amount


async def add_coins(uid, n, reason=""):
    PAID.append(("coins", uid, n, reason))
    return True


def _mod(name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    sys.modules[name] = m
    return m


def _install_fakes():
    _mod("pymongo", ReturnDocument=SimpleNamespace(AFTER=1, BEFORE=0))
    _mod("pymongo.errors", DuplicateKeyError=type("DuplicateKeyError", (Exception,), {}))
    _mod("database", col=col, game_settings=game_settings)

    async def _no(*a, **k):
        return None

    _mod("service_player", add_coins=add_coins, add_xp=add_xp, get_char=get_char, xp_to_next=lambda lv: 100000)
    _mod("service_worldcore", is_new_account=lambda ch, st: bool(ch.get("new")), season_add=_no)

    async def roll_drop(*a, **k):
        return "item_x"

    async def inv_add(*a, **k):
        return True

    _mod("service_economy", roll_drop=roll_drop, inv_add=inv_add)
    _mod("service_skins", pick_skin=lambda *a, **k: None, grant_skin=_no)

    async def on_event_end(*a, **k):
        return False

    _mod("service_cores", on_event_end=on_event_end)


def run(coro):
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


def char(name, level=50, new=False):
    return {"name": name, "level": level, "new": new}


class PureRules(unittest.TestCase):
    def test_boost_defaults_make_levelling_worth_it(self):
        self.assertGreaterEqual(GAME_DEFAULTS["battle_xp_boost"], 2.0)
        self.assertGreaterEqual(GAME_DEFAULTS["dungeon_xp_boost"], 1.0)

    def test_happy_hour_window_is_tehran_time(self):
        st = {"happy_on": True, "happy_start_hour": 20, "happy_hours": 2, "happy_mult": 2.0, "happy_weekend_mult": 1.5}
        # Wed 2026-12-02 20:30 Tehran == 17:00 UTC
        wed = time.mktime(time.strptime("2026-12-02 17:00", "%Y-%m-%d %H:%M")) - time.timezone
        self.assertEqual(B.happy_mult(wed, st), 2.0)
        self.assertEqual(B.happy_mult(wed - 3 * 3600, st), 1.0)   # 17:30 Tehran
        self.assertEqual(B.happy_mult(wed + 2 * 3600, st), 1.0)   # 22:30 Tehran
        self.assertEqual(B.happy_mult(wed, {**st, "happy_on": False}), 1.0)

    def test_weekend_bonus_does_not_stack_with_happy_hour(self):
        st = {"happy_on": True, "happy_start_hour": 20, "happy_hours": 2, "happy_mult": 2.0, "happy_weekend_mult": 1.5}
        thu_noon = time.mktime(time.strptime("2026-12-03 08:30", "%Y-%m-%d %H:%M")) - time.timezone  # Thu 12:00 Tehran
        self.assertEqual(B.happy_mult(thu_noon, st), 1.5)
        thu_hh = time.mktime(time.strptime("2026-12-03 17:30", "%Y-%m-%d %H:%M")) - time.timezone  # Thu 21:00 Tehran
        self.assertEqual(B.happy_mult(thu_hh, st), 2.0)

    def test_next_happy_hour_countdown(self):
        st = {"happy_on": True, "happy_start_hour": 20, "happy_hours": 2}
        t0 = time.mktime(time.strptime("2026-12-02 14:30", "%Y-%m-%d %H:%M")) - time.timezone  # 18:00 Tehran
        self.assertEqual(B.happy_next_start(t0, st), 2 * 3600)
        self.assertEqual(B.happy_next_start(t0 + 2.5 * 3600, st), 0)

    def test_levelup_coins_and_milestones(self):
        st = {"levelup_coin_base": 100, "levelup_coin_per_level": 10, "levelup_milestone_every": 10, "levelup_milestone_mult": 5}
        coins, miles = B.levelup_coins(7, 9, st)
        self.assertEqual((coins, miles), ((100 + 80) + (100 + 90), []))
        coins, miles = B.levelup_coins(9, 10, st)
        self.assertEqual(miles, [10])
        self.assertEqual(coins, (100 + 100) * 5)
        self.assertEqual(B.levelup_coins(5, 5, st), (0, []))

    def test_ranking_winner_first_then_points(self):
        self.assertEqual(R.ranking({"5": 3, "2": 3, "9": 7}, 2), [(2, 3), (9, 7), (5, 3)])
        self.assertEqual(R.ranking({"5": 3, "2": 3, "9": 7}), [(9, 7), (2, 3), (5, 3)])
        self.assertEqual(R.ranking({"1": 0}), [])

    def test_prizes_scale_with_level_and_timeout_halves(self):
        xp, coins, pod = R.prize_for(0, 50, 100000, True, True)
        self.assertEqual(xp, 60000)
        self.assertEqual(coins, 3000 + 60 * 50)
        xp2, coins2, _ = R.prize_for(0, 50, 100000, False, True)
        self.assertEqual((xp2, coins2), (30000, (3000 + 60 * 50) // 2))
        self.assertEqual(R.prize_for(5, 50, 100000, True, False)[:2], (0, 0))     # off the podium, did too little: nothing
        self.assertGreater(R.prize_for(5, 50, 100000, True, True)[0], 0)           # off the podium but took part: a small prize
        self.assertLess(R.prize_for(5, 50, 100000, True, True)[0], R.prize_for(2, 50, 100000, True, True)[0])
        self.assertTrue(R.part_ok(6, 20, {}) and not R.part_ok(5, 20, {}))

    def test_every_kind_has_text_target_and_points(self):
        for k, d in R.RACE_KINDS.items():
            self.assertTrue(d["fa"] and d["en"] and d["desc_fa"] and d["desc_en"], k)
            self.assertGreater(d["target"], 0)
            self.assertTrue(d["pts"])
        self.assertNotEqual(R.pick_kind("hunt", __import__("random").Random(1)), "hunt")

    def test_race_kinds_only_score_actions_the_world_really_sends(self):
        sent = {"explore", "pve_win", "elite_win", "dungeon_clear", "pvp_win", "boss_hit", "craft", "pve_loss"}
        for d in R.RACE_KINDS.values():
            self.assertTrue(set(d["pts"]) <= sent)


class RaceFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _install_fakes()
        sys.modules.pop("service_race", None)
        import service_race
        cls.S = service_race

    def setUp(self):
        DB.clear()
        PAID.clear()
        CHARS.clear()
        CHARS.update({1: char("Ichigo"), 2: char("Rukia"), 3: char("Renji"), 4: char("Newbie", new=True), 5: char("Tiny", level=2)})
        self.S._bust()

    def _open(self, kind="hunt"):
        run(self.S._state(GAME_DEFAULTS))
        DB["race_state"].docs[0]["next_at"] = 0
        return run(self.S.race_start(kind))

    def test_race_opens_by_itself_when_due_and_only_once(self):
        run(self.S._state(GAME_DEFAULTS))
        self.assertIsNone(run(self.S.race_start()))                      # first race waits race_first_gap_minutes
        DB["race_state"].docs[0]["next_at"] = 0
        res = run(self.S.tick())
        self.assertIsNotNone(res["started"])                              # the tick opened it and hands it out for announcing
        self.assertEqual(len(DB["race_events"].docs), 1)
        self.assertIsNone(run(self.S.race_start()))                       # one at a time
        self.assertIsNone(run(self.S.tick())["started"])                  # announced exactly once

    def test_points_count_and_blocked_players_do_not(self):
        doc = self._open("hunt")
        for uid in (1, 1, 2, 4, 5):
            run(self.S.race_progress(uid, "pve_win"))
        prog = run(self.S.active_race(force=True))["prog"]
        self.assertEqual(prog, {"1": 2, "2": 1})                          # new account and too-low level add nothing
        self.assertIsNone(run(self.S.race_progress(1, "craft")))          # not a scoring action of this race
        self.assertEqual(run(self.S.active_race(force=True))["prog"]["1"], 2)
        self.assertEqual(doc["target"], 20)

    def test_first_to_target_wins_and_race_ends_immediately(self):
        self._open("dungeon")                                             # target 3
        run(self.S.race_progress(2, "dungeon_clear"))
        run(self.S.race_progress(1, "dungeon_clear"))
        run(self.S.race_progress(1, "dungeon_clear"))
        self.assertIsNotNone(run(self.S.active_race(force=True)))
        run(self.S.race_progress(2, "dungeon_clear"))
        res = run(self.S.race_progress(1, "dungeon_clear"))               # player 1 reaches 3 first
        self.assertIsNotNone(res)
        self.assertEqual(res["doc"]["winner"], 1)
        self.assertEqual(res["rows"][0]["uid"], 1)
        self.assertTrue(res["rows"][0]["podium"])
        self.assertIsNone(run(self.S.active_race(force=True)))            # over: no waiting for a timer
        again = run(self.S.race_progress(2, "dungeon_clear"))             # a late action must not pay or reopen anything
        self.assertIsNone(again)
        xp_paid = [p for p in PAID if p[0] == "xp"]
        self.assertEqual(len([p for p in xp_paid if p[1] == 1]), 1)       # the winner is paid exactly once
        state = DB["race_state"].docs[0]
        self.assertIsNone(state["active_id"])
        self.assertGreater(state["next_at"], time.time() + 3600)          # the next race waits for the gap

    def test_two_players_crossing_the_line_together_give_one_winner(self):
        self._open("dungeon")
        for uid in (1, 2):
            for _ in range(2):
                run(self.S.race_progress(uid, "dungeon_clear"))

        async def both():
            return await asyncio.gather(self.S.race_progress(1, "dungeon_clear"), self.S.race_progress(2, "dungeon_clear"))
        a, b = run(both())
        self.assertEqual(len([x for x in (a, b) if x]), 1)
        self.assertEqual(len([d for d in DB["race_events"].docs if d["status"] == "done"]), 1)

    def test_timeout_pays_leaders_half_and_skips_the_idle(self):
        doc = self._open("hunt")                                          # target 20, took part from 6 points
        for _ in range(8):
            run(self.S.race_progress(1, "pve_win"))
        for _ in range(7):
            run(self.S.race_progress(2, "pve_win"))
        run(self.S.race_progress(3, "pve_win"))                           # 1 point: below the participation line
        DB["race_events"].docs[0]["end_at"] = int(time.time()) - 1
        self.S._bust()
        res = run(self.S.tick())
        self.assertEqual(res["ended"][0]["reason"], "timeout")
        rows = {r["uid"]: r for r in res["ended"][0]["rows"]}
        self.assertEqual(set(rows), {1, 2})
        self.assertEqual(rows[1]["xp"], 30000)                            # 60% of a level x 0.5
        self.assertTrue(rows[1]["podium"] and rows[2]["podium"])
        self.assertIsNone(run(self.S.tick())["ended"] or None)            # announced once
        self.assertEqual(doc["target"], 20)

    def test_nobody_played_means_no_payout_and_no_crash(self):
        self._open("mixed")
        DB["race_events"].docs[0]["end_at"] = int(time.time()) - 1
        self.S._bust()
        res = run(self.S.tick())
        self.assertEqual(res["ended"][0]["rows"], [])
        self.assertEqual(PAID, [])

    def test_admin_cancel_pays_nothing_and_end_pays(self):
        self._open("hunt")
        for _ in range(7):
            run(self.S.race_progress(1, "pve_win"))
        res = run(self.S.race_admin_end(cancel=True))
        self.assertEqual(res["rows"], [])
        self.assertEqual(PAID, [])
        DB["race_state"].docs[0]["next_at"] = 0
        self._open("hunt")
        for _ in range(7):
            run(self.S.race_progress(1, "pve_win"))
        res = run(self.S.race_admin_end())
        self.assertEqual(len(res["rows"]), 1)

    def test_panel_view_and_home_line(self):
        self._open("hunt")
        run(self.S.race_progress(1, "pve_win"))
        v = run(self.S.race_view(1))
        self.assertEqual(v["mine"], 1)
        self.assertEqual(v["top"], [(1, 1)])
        line = self.S.race_line_text(v["race"], "fa")
        self.assertIn("🏁", line)
        self.assertIn("1/20", line)
        self.assertEqual(self.S.race_line_text(None, "fa"), "")

    def test_stuck_pointer_is_freed(self):
        run(self.S._state(GAME_DEFAULTS))
        s = DB["race_state"].docs[0]
        s.update(active_id="ghost", claim_at=int(time.time()) - 500, next_at=0)
        run(self.S.tick())
        self.assertIsNone(DB["race_state"].docs[0]["active_id"])
        run(self.S.tick())                                                # and the next tick can open a race again
        DB["race_state"].docs[0]["next_at"] = 0
        run(self.S.tick())
        self.assertEqual(len(DB["race_events"].docs), 1)


if __name__ == "__main__":
    unittest.main()
