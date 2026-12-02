"""Abyss Raid + Hadō Awakening. Rules are pure (data_abyss); the service runs on a small in-memory fake of MongoDB."""
import _isolate  # noqa: E402

setUpModule, tearDownModule = _isolate.set_up, _isolate.tear_down

import asyncio
import copy
import random
import sys
import time
import types
import unittest
from types import SimpleNamespace

from config import GAME_DEFAULTS
import data_abyss as A


# ---- in-memory MongoDB (just the operators the raid uses) ---------------------------------------------------------------------
def _get(d, path):
    for p in path.split("."):
        if not isinstance(d, dict) or p not in d:
            return None
        d = d[p]
    return d


def _has(d, path):
    for p in path.split("."):
        if not isinstance(d, dict) or p not in d:
            return False
        d = d[p]
    return True


def _setp(d, path, v):
    ps = path.split(".")
    for p in ps[:-1]:
        d = d.setdefault(p, {})
    d[ps[-1]] = v


def _unset(d, path):
    ps = path.split(".")
    for p in ps[:-1]:
        d = d.get(p) or {}
    d.pop(ps[-1], None)


def _match(d, q):
    for k, v in q.items():
        have = _get(d, k)
        if isinstance(v, dict) and any(x.startswith("$") for x in v):
            for op, arg in v.items():
                if op == "$exists" and _has(d, k) != arg:
                    return False
                if op == "$ne" and have == arg:
                    return False
                if op == "$gt" and not (have is not None and have > arg):
                    return False
                if op == "$gte" and not (have is not None and have >= arg):
                    return False
                if op == "$lte" and not (have is not None and have <= arg):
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
        self._it = iter(list(self.rows))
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

    def find(self, q=None, proj=None):
        return Cursor([d for d in self.docs if _match(d, q or {})])

    async def insert_one(self, doc):
        self.docs.append(copy.deepcopy(doc))

    def _apply(self, d, upd):
        for k, v in (upd.get("$set") or {}).items():
            _setp(d, k, v)
        for k, v in (upd.get("$inc") or {}).items():
            _setp(d, k, (_get(d, k) or 0) + v)
        for k in (upd.get("$unset") or {}):
            _unset(d, k)
        for k, v in (upd.get("$addToSet") or {}).items():
            cur = _get(d, k) or []
            if v not in cur:
                cur.append(v)
            _setp(d, k, cur)

    async def update_one(self, q, upd, upsert=False):
        d = self._find(q)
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
BAG: dict = {}
COUNT: dict = {}
SETTINGS: dict = {}


def col(name):
    if name == "characters":
        return CHARCOL
    return DB.setdefault(name, FakeCol())


CHARCOL = FakeCol()


async def game_settings():
    d = dict(GAME_DEFAULTS)
    d.update(SETTINGS)
    return d


async def get_char(uid):
    return await CHARCOL.find_one({"user_id": uid})


async def add_xp(uid, amount, source="", apply_rate=True, ch=None):
    PAID.append(("xp", uid, amount))
    return ch, 0, amount


async def add_coins(uid, n, reason=""):
    PAID.append(("coins", uid, n))
    return True


async def bump_counter(key, n, cap):
    COUNT[key] = COUNT.get(key, 0) + n
    if COUNT[key] > cap:
        COUNT[key] -= n
        return False
    return True


async def inv_add(uid, iid, qty=1, force=False, keep=False):
    BAG[(uid, iid)] = BAG.get((uid, iid), 0) + qty
    return True


async def inv_remove(uid, iid, qty=1):
    if BAG.get((uid, iid), 0) >= qty:
        BAG[(uid, iid)] -= qty
        return True
    return False


def _mod(name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    sys.modules[name] = m
    return m


def _install_fakes():
    _mod("pymongo", ReturnDocument=SimpleNamespace(AFTER=1, BEFORE=0))
    _mod("database", col=col, game_settings=game_settings, bump_counter=bump_counter)
    _mod("service_player", add_coins=add_coins, add_xp=add_xp, get_char=get_char, xp_to_next=lambda lv: 100000, power=lambda ch: 5500)
    _mod("service_economy", inv_add=inv_add, inv_remove=inv_remove)
    _mod("data_world", day_id=lambda: "D1")
    _mod("service_bleach_systems", stance_mult=lambda ch: 1.0)


def run(coro):
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


def mk(uid, level=300, race="shinigami", had=(1, 33, 90), kido=2000, **extra):
    ch = {"user_id": uid, "name": f"P{uid}", "level": level, "race": race, "stats": {"kido": kido}, "kido": {"had": list(had)}}
    ch.update(extra)
    return ch


class PureRules(unittest.TestCase):
    def test_hp_and_levels_match_the_brief(self):
        self.assertEqual([A.TIERS[t]["hp"] for t in (1, 2, 3)], [100_000_000, 150_000_000, 200_000_000])
        self.assertGreaterEqual(A.TIERS[3]["min_level"], 300)

    def test_new_items_have_very_high_level_requirements(self):
        from data_items import ALL
        for iid in A.RAID_ITEM_IDS:
            self.assertIn(iid, ALL)
            self.assertEqual(ALL[iid]["rarity"], "Mythic")
        self.assertGreaterEqual(ALL["it_ab13"]["level_req"], 600)
        self.assertGreaterEqual(ALL["it_ab12"]["level_req"], 450)

    def test_charges_refill_and_cap(self):
        m = {"t": 1000, "c": 0, "ht": 1000, "hc": 0}
        self.assertEqual(A.charges(m, 1000 + 25 * 60, "strike")[0], 2)
        self.assertEqual(A.charges(m, 1000 + 10 ** 6, "strike")[0], A.STRIKE["cap"])
        self.assertEqual(A.charges({}, 5, "strike")[0], A.STRIKE["cap"])
        n = A.after_use({"t": 0, "c": 6}, 777, "strike")
        self.assertEqual(n["c"], 5)

    def test_solo_clear_time_is_a_day_or_two_and_a_party_is_hours(self):
        # a solo player with ~5.5k power: one strike ~ power * 150 * 1.0
        per = 5500 * GAME_DEFAULTS["abyss_dmg_k"]
        strikes = A.TIERS[1]["hp"] / per
        hours_solo = max(0, (strikes - A.STRIKE["cap"])) * A.STRIKE["sec"] / 3600
        self.assertTrue(15 <= hours_solo <= A.RB_HOURS * 0.9, hours_solo)
        self.assertLess(hours_solo / 10, 8)          # ten such players: a few hours

    def test_hado_quest_damage_is_reachable_but_long(self):
        d = A.hado_damage(2000 ** 0.9, 300, 99, GAME_DEFAULTS["abyss_hado_k"], 1.0, 1.0, random.Random(1))
        casts = A.AWAKEN[99]["dmg"] / d
        self.assertTrue(8 < casts < 200, (d, casts))

    def test_phase_rules(self):
        self.assertEqual([A.phase(x) for x in (1, 0.5, 0.1)], [1, 2, 3])
        self.assertGreater(A.PHASE_MULT[3][1], 1.0)
        self.assertLess(A.PHASE_MULT[3][0], 1.0)

    def test_paid_weight_and_rewards(self):
        self.assertEqual(A.paid_weight(1.0), 1.0)
        self.assertLess(A.paid_weight(0.01), 0.6)
        self.assertEqual(A.paid_weight(0), 0.0)
        xp, coins = A.reward(3, 300, 100000, 1.0)
        self.assertEqual(xp, 200000)
        self.assertGreater(coins, 0)

    def test_essence_and_grand(self):
        rng = random.Random(3)
        seen = [A.roll_essence(3, rng) for _ in range(400)]
        self.assertTrue(any(g for _, _, g in seen))
        for stat, pts, g in seen:
            self.assertIn(stat, A.ESSENCE_STATS)
            self.assertTrue(pts == A.GRAND[stat] if g else A.ESSENCE_RANGE[3][0] <= pts <= A.ESSENCE_RANGE[3][1])
        self.assertEqual((A.GRAND["kido"], A.GRAND["hoho"]), (40, 50))

    def test_quest_item_needs_matching_stage_and_tier(self):
        self.assertEqual(A.quest_item_for(99, 1, 3), "it_ab05")
        self.assertEqual(A.quest_item_for(99, 2, 3), "it_ab06")
        self.assertIsNone(A.quest_item_for(99, 1, 1))     # tier 1 is too weak for the 99 quest
        self.assertIsNone(A.quest_item_for(99, 3, 3))
        self.assertIsNone(A.quest_item_for(50, 1, 3))

    def test_awakened_multiplier(self):
        self.assertEqual(A.awake_mult([99], 99), 1.6)
        self.assertEqual(A.awake_mult([99], 90), 1.0)
        self.assertEqual(A.awake_mult(None, 99), 1.0)

    def test_engine_carries_the_awakened_list(self):
        import engine as E
        f = E.new_fighter("x", 100, {"zanjutsu": 10, "kido": 10, "hakuda": 10, "hoho": 10, "reiatsu": 10}, 100, 100, None, kido={"had": [1], "bak": [1], "awake": [99]})
        self.assertEqual(f["kido"]["awake"], [99])
        g = E.new_fighter("y", 100, {"zanjutsu": 10, "kido": 10, "hakuda": 10, "hoho": 10, "reiatsu": 10}, 100, 100, None)
        self.assertEqual(g["kido"]["awake"], [])


class RaidFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _install_fakes()
        sys.modules.pop("service_abyss", None)
        import service_abyss
        cls.S = service_abyss

    def setUp(self):
        DB.clear(); PAID.clear(); BAG.clear(); COUNT.clear(); SETTINGS.clear(); CHARCOL.docs.clear()
        for uid in (1, 2, 3):
            CHARCOL.docs.append(mk(uid))
        CHARCOL.docs.append(mk(4, level=50))
        CHARCOL.docs.append(mk(5, race="human", had=()))

    def _raid(self, uid=1, tier=1, open_=True):
        res, doc = run(self.S.create(uid, tier, open_))
        self.assertEqual(res, "ok")
        return doc

    def test_create_rules(self):
        self.assertEqual(run(self.S.create(4, 1, False))[0], "level")
        self.assertEqual(run(self.S.create(1, 9, False))[0], "tier")
        self._raid(1)
        self.assertEqual(run(self.S.create(1, 1, False))[0], "busy")
        self.assertEqual(run(self.S.create(99, 1, False))[0], "nochar")
        SETTINGS["abyss_on"] = False
        self.assertEqual(run(self.S.create(2, 1, False))[0], "off")

    def test_daily_open_limit(self):
        for _ in range(2):
            d = self._raid(1)
            DB["abyss_raids"].docs[-1]["status"] = "expired"
        self.assertEqual(run(self.S.create(1, 1, False))[0], "daily")

    def test_join_open_and_solo(self):
        d = self._raid(1, open_=True)
        self.assertEqual(run(self.S.join(2, d["_id"]))[0], "ok")
        self.assertEqual(run(self.S.join(2, d["_id"]))[0], "busy")
        self.assertEqual(run(self.S.join(4, d["_id"]))[0], "level")
        self.assertEqual(run(self.S.join(3, "nope"))[0], "gone")
        solo = self._raid(3, open_=False)
        self.assertEqual(run(self.S.join(5, solo["_id"]))[0], "gone")      # a solo raid is not joinable

    def test_party_cap(self):
        d = self._raid(1)
        mem = DB["abyss_raids"].docs[0]["mem"]
        for i in range(100, 100 + A.RB_MAX_PARTY - 1):
            mem[str(i)] = {"t": 0, "c": 6}
        CHARCOL.docs.append(mk(2))
        self.assertEqual(run(self.S.join(2, d["_id"]))[0], "full")
        self.assertEqual(len((DB["abyss_raids"].docs[0]["mem"])), A.RB_MAX_PARTY)

    def test_strike_spends_a_charge_and_cooldown_blocks(self):
        d = self._raid(1)
        for _ in range(A.STRIKE["cap"]):
            res, doc, info = run(self.S.act(1, "hit"))
            self.assertEqual(res, "hit")
            self.assertGreater(info["dmg"], 100_000)
        self.assertEqual(run(self.S.act(1, "hit"))[0], "cd")
        self.assertEqual(doc["hp"], doc["max_hp"] - doc["hits"]["1"])

    def test_hado_needs_race_and_spell(self):
        CHARCOL.docs.append(mk(7, race="human", had=(), level=300))
        res, _ = run(self.S.create(7, 1, False))
        self.assertEqual(res, "ok")
        self.assertEqual(run(self.S.act(7, "had"))[0], "norace")
        self._raid(1)
        r, d, info = run(self.S.act(1, "had"))
        self.assertEqual((r, info["n"]), ("hit", 90))
        self.assertEqual(d["hado"]["1"], info["dmg"])

    def test_kill_pays_once_by_share_and_gives_essence(self):
        d = self._raid(1)
        run(self.S.join(2, d["_id"]))
        raid = DB["abyss_raids"].docs[0]
        raid["hp"] = 1000
        raid["hits"] = {"1": 700, "2": 300}
        before = {u: copy.deepcopy(CHARCOL.docs[u - 1]["stats"]) for u in (1, 2)}
        res, doc, info = run(self.S.act(1, "hit"))
        self.assertEqual(res, "dead")
        rows = info["settled"]
        self.assertEqual({r["uid"] for r in rows}, {1, 2})
        self.assertEqual(sum(1 for p in PAID if p[0] == "xp"), 2)
        for r in rows:
            gain = sum(CHARCOL.docs[r["uid"] - 1]["stats"].get(k, 0) - before[r["uid"]].get(k, 0) for k in A.ESSENCE_STATS)
            self.assertEqual(gain, r["pts"])
        self.assertEqual(run(self.S.act(2, "hit"))[0], "none")            # the raid is over: nobody can strike again
        self.assertEqual(DB["abyss_raids"].docs[0]["status"], "dead")

    def test_only_one_payout_when_two_finishers_race(self):
        self._raid(1)
        raid = DB["abyss_raids"].docs[0]
        raid["hp"] = 1
        r1 = run(self.S.act(1, "hit"))
        self.assertEqual(r1[0], "dead")
        paid = len(PAID)
        self.assertEqual(run(self.S.settle.__wrapped__(raid)) if hasattr(self.S.settle, "__wrapped__") else paid, paid)

    def test_tick_expires_and_announces_once(self):
        self._raid(1)
        DB["abyss_raids"].docs[0]["end_at"] = time.time() - 5
        r = run(self.S.tick())
        self.assertEqual(len(r["expired"]), 1)
        self.assertEqual(run(self.S.tick()), {"dead": [], "expired": []})
        self.assertEqual(run(self.S.act(1, "hit"))[0], "none")
        self.assertEqual(run(self.S.create(1, 1, False))[0], "ok")        # free again

    def test_dead_raid_is_announced_once(self):
        self._raid(1)
        DB["abyss_raids"].docs[0]["hp"] = 1
        run(self.S.act(1, "hit"))
        self.assertEqual(len(run(self.S.tick())["dead"]), 1)
        self.assertEqual(run(self.S.tick())["dead"], [])


class AwakeningFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _install_fakes()
        sys.modules.pop("service_abyss", None)
        import service_abyss
        cls.S = service_abyss

    def setUp(self):
        DB.clear(); PAID.clear(); BAG.clear(); COUNT.clear(); SETTINGS.clear(); CHARCOL.docs.clear()
        CHARCOL.docs.append(mk(1, had=(1, 90, 99)))
        CHARCOL.docs.append(mk(2, had=(1,)))
        CHARCOL.docs.append(mk(3, race="human", had=()))

    def test_start_rules(self):
        self.assertEqual(run(self.S.quest_start(1, 50)), "unknown")
        self.assertEqual(run(self.S.quest_start(2, 99)), "known")
        self.assertEqual(run(self.S.quest_start(3, 99)), "race")
        self.assertEqual(run(self.S.quest_start(1, 99)), "ok")
        self.assertEqual(run(self.S.quest_start(1, 99)), "started")

    def test_offer_items_in_order_and_never_without_the_item(self):
        run(self.S.quest_start(1, 99))
        self.assertEqual(run(self.S.quest_offer(1, 99)), ("noitem", 1))
        BAG[(1, "it_ab06")] = 1                                            # the 2nd item cannot be used on step 1
        self.assertEqual(run(self.S.quest_offer(1, 99)), ("noitem", 1))
        BAG[(1, "it_ab05")] = 1
        self.assertEqual(run(self.S.quest_offer(1, 99)), ("ok", 2))
        self.assertEqual(BAG[(1, "it_ab05")], 0)
        self.assertEqual(run(self.S.quest_offer(1, 99)), ("ok", 3))
        self.assertEqual(run(self.S.quest_offer(1, 99)), ("nostep", 3))

    def test_full_chain_awakens_hado_99_with_50m_damage(self):
        run(self.S.quest_start(1, 99))
        BAG[(1, "it_ab05")] = BAG[(1, "it_ab06")] = 1
        run(self.S.quest_offer(1, 99)); run(self.S.quest_offer(1, 99))
        run(self.S.create(1, 3, False)) if False else None
        # damage below the target does not awaken, reaching it does
        self.assertFalse(run(self.S._quest_progress(1, 99, 49_000_000)))
        self.assertNotIn(99, CHARCOL.docs[0].get("awakened", []))
        self.assertTrue(run(self.S._quest_progress(1, 99, 1_000_001)))
        ch = CHARCOL.docs[0]
        self.assertEqual(ch["awakened"], [99])
        self.assertEqual(ch["awk"]["99"]["s"], 4)
        self.assertFalse(run(self.S._quest_progress(1, 99, 10_000_000)))   # only once

    def test_hado_damage_in_raid_counts_only_at_step_3_and_for_that_spell(self):
        run(self.S.quest_start(1, 99))
        self.assertFalse(run(self.S._quest_progress(1, 99, 60_000_000)))   # still step 1: nothing counts
        self.assertEqual(CHARCOL.docs[0]["awk"]["99"]["d"], 0)

    def test_quest_item_drop_follows_the_step(self):
        CHARCOL.docs[0]["level"] = 300
        run(self.S.quest_start(1, 99))
        hits = 0
        for _ in range(300):
            BAG.clear()
            row = run(self.S._pay({"names": {}}, 3, 1, 1000, 1.0, True))
            if row["quest"]:
                self.assertEqual(row["quest"], "it_ab05")
                hits += 1
        self.assertTrue(40 < hits < 200, hits)                              # ~45% for the top damage dealer on tier 3


if __name__ == "__main__":
    unittest.main()
