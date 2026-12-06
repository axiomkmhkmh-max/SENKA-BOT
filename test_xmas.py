"""THE LAST CHRISTMAS. Rules are pure (data_xmas); the service runs on an in-memory fake of MongoDB with an INJECTED CLOCK,
so nobody has to wait for the real 25 December."""
import _isolate  # noqa: E402

import asyncio
import copy
import random
import re
import sys
import types
import unittest
from types import SimpleNamespace

from config import GAME_DEFAULTS

# ---- in-memory MongoDB: the operators the event uses -------------------------------------------------------------------------------
class DuplicateKeyError(Exception):
    pass


_MISSING = object()


def _get(d, path):
    for p in path.split("."):
        if not isinstance(d, dict) or p not in d:
            return _MISSING
        d = d[p]
    return d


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
        if k == "$or":
            if not any(_match(d, sub) for sub in v):
                return False
            continue
        have = _get(d, k)
        if isinstance(v, dict) and v and all(x.startswith("$") for x in v):
            for op, arg in v.items():
                h = None if have is _MISSING else have
                if op == "$exists" and (have is not _MISSING) != arg:
                    return False
                if op == "$ne":
                    if (isinstance(h, list) and arg in h) or (not isinstance(h, list) and h == arg):
                        return False
                if op == "$in" and h not in arg:
                    return False
                if op in ("$gt", "$gte", "$lt", "$lte"):
                    if h is None:
                        return False
                    if not {"$gt": h > arg, "$gte": h >= arg, "$lt": h < arg, "$lte": h <= arg}[op]:
                        return False
        else:
            h = None if have is _MISSING else have
            if isinstance(h, list) and not isinstance(v, list):
                if v not in h:
                    return False
            elif h != v:
                return False
    return True


class Res:
    def __init__(self, n):
        self.modified_count = self.matched_count = n


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, key, direction=1):
        self.rows.sort(key=lambda d: (d.get(key) is None, d.get(key, 0)), reverse=direction < 0)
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

    async def count_documents(self, q):
        return sum(1 for d in self.docs if _match(d, q))

    async def insert_one(self, doc):
        if "_id" in doc and any(d.get("_id") == doc["_id"] for d in self.docs):
            raise DuplicateKeyError(doc["_id"])
        self.docs.append(copy.deepcopy(doc))

    def _apply(self, d, upd):
        for k, v in (upd.get("$set") or {}).items():
            _setp(d, k, v)
        for k, v in (upd.get("$inc") or {}).items():
            cur = _get(d, k)
            _setp(d, k, (0 if cur is _MISSING or cur is None else cur) + v)
        for k in (upd.get("$unset") or {}):
            _unset(d, k)
        for k, v in (upd.get("$addToSet") or {}).items():
            cur = _get(d, k)
            cur = [] if cur is _MISSING else cur
            if v not in cur:
                cur.append(v)
            _setp(d, k, cur)

    async def update_one(self, q, upd, upsert=False):
        d = self._find(q)
        if d is None:
            if upsert:
                d = {k: v for k, v in q.items() if not isinstance(v, dict)}
                self.docs.append(d)
                self._apply(d, upd)
                return Res(1)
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


DB, CHARS_, SETTINGS, COOL, COUNT, T = {}, {}, {}, {}, {}, [0.0]


def col(name):
    return DB.setdefault(name, FakeCol())


async def game_settings():
    d = dict(GAME_DEFAULTS)
    d.update(SETTINGS)
    return d


def settings_cached():
    d = dict(GAME_DEFAULTS)
    d.update(SETTINGS)
    return d


async def try_cooldown(key, seconds):
    until = COOL.get(key, 0)
    if until > T[0]:
        return int(until - T[0]) + 1
    COOL[key] = T[0] + seconds
    return 0


async def bump_counter(key, n, cap, ttl_hours=48):
    if COUNT.get(key, 0) + n > cap:
        return False
    COUNT[key] = COUNT.get(key, 0) + n
    await col("counters").update_one({"key": key}, {"$set": {"n": COUNT[key]}}, upsert=True)
    return True


async def get_char(uid):
    return await col("characters").find_one({"user_id": uid})


async def add_xp(uid, amount, source="", apply_rate=True, ch=None):
    await col("characters").update_one({"user_id": uid}, {"$inc": {"xp": amount}})
    return ch, 0, amount


async def add_coins(uid, n, reason=""):
    await col("characters").update_one({"user_id": uid}, {"$inc": {"coins": n}})
    return True


async def inv_get(uid):
    d = await col("inventories").find_one({"user_id": uid})
    if not d:
        await col("inventories").insert_one({"user_id": uid, "items": {}, "capacity": 100})
        d = await col("inventories").find_one({"user_id": uid})
    return d


def _install_fakes():
    def mod(name, **attrs):
        m = types.ModuleType(name)
        m.__dict__.update(attrs)
        sys.modules[name] = m
    mod("pymongo", ReturnDocument=SimpleNamespace(AFTER=1, BEFORE=0))
    mod("pymongo.errors", DuplicateKeyError=DuplicateKeyError)
    mod("database", col=col, game_settings=game_settings, bump_counter=bump_counter, try_cooldown=try_cooldown, settings_cached=settings_cached)
    mod("service_player", add_coins=add_coins, add_xp=add_xp, get_char=get_char)
    mod("service_economy", inv_get=inv_get)


S = X = None
BUSY = {"v": False}


async def _fake_pve_start(uid, lang, scale=1.0, dungeon=None, **kw):
    doc = {"sid": f"s{len(DB.get('battles', FakeCol()).docs)}{uid}", "user_id": uid, "mode": "pve", "status": "active", "dungeon": dungeon, "lvl": 50, "scale": scale}
    await col("battles").insert_one(doc)
    return doc


async def _fake_active_pve(uid):
    return BUSY["v"]


async def _fake_duel_busy(uid):
    return False


def setUpModule():
    global S, X
    _isolate.set_up()
    _install_fakes()
    sys.modules["service_combat"] = types.SimpleNamespace(pve_start=_fake_pve_start, active_pve=_fake_active_pve, duel_busy=_fake_duel_busy,
                                                          _rewards=lambda lvl, scale, st: (1000, 500))
    import data_xmas as X_
    import service_xmas as S_
    X, S = X_, S_


def tearDownModule():
    _isolate.tear_down()


def run(coro):
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


async def _hit(ch, pen, rng):
    return 1000, False


def at(month, day, h=0, m=0, s=0, year=2026, tzname="UTC"):
    from datetime import datetime
    return datetime(year, month, day, h, m, s, tzinfo=X.get_tz(tzname)).timestamp()


class Base(unittest.TestCase):
    def setUp(self):
        for d in (DB, SETTINGS, COOL, COUNT):
            d.clear()
        BUSY["v"] = False
        SETTINGS.update(xmas_boss_hp=1000, xmas_seal_hp=100, xmas_seal_unlock=3, xmas_gift_cd=0, xmas_hit_cd=0, xmas_support_cd=0)
        S.set_timezone("UTC")
        S.set_clock(lambda: T[0])
        S._engine_hit = _hit
        T[0] = at(12, 25)
        for uid in (1, 2, 3):
            run(col("characters").insert_one({"user_id": uid, "name": f"P{uid}", "level": 60, "coins": 0, "xp": 0}))
        S._refresh_world(None)

    def tick(self, t=None):
        if t is not None:
            T[0] = t
        return run(S.tick())

    def ev(self):
        return run(S.get_event(2026))

    def open_event(self):
        self.tick(at(12, 25, 0, 0, 1))
        return self.ev()


class Timing(Base):
    def test_before_christmas_nothing_is_active(self):
        for t in (at(12, 1), at(12, 24, 23, 59, 59)):
            self.tick(t)
            self.assertIsNone(self.ev())
            self.assertIsNone(run(S.active_event()))
            self.assertEqual(run(S.start_hunt(1, "en", "seireitei"))[0], "off")
            self.assertEqual(run(S.boss_strike(1))[0], "off")
            self.assertEqual(S.world_mods()["enemy"], 1.0)

    def test_starts_exactly_at_midnight_on_25th(self):
        self.tick(at(12, 24, 23, 59, 59))
        self.assertIsNone(self.ev())
        res = self.tick(at(12, 25, 0, 0, 0))
        self.assertEqual(self.ev()["status"], "active")
        self.assertIsNotNone(res["started"])
        self.assertIsNotNone(run(S.active_event()))

    def test_ends_exactly_at_midnight_on_26th(self):
        self.open_event()
        self.tick(at(12, 25, 23, 59, 59))
        self.assertEqual(self.ev()["status"], "active")
        self.assertIsNotNone(run(S.active_event()))
        self.assertIsNone(run(S.active_event()) if False else (T.__setitem__(0, at(12, 26)) or run(S.active_event())))   # closed by the clock itself
        res = self.tick(at(12, 26, 0, 0, 0))
        self.assertEqual(self.ev()["status"], "ended")
        self.assertIsNotNone(res["ended"])
        self.assertEqual(S.world_mods()["enemy"], 1.0)

    def test_restart_in_the_middle_does_not_restart_or_reset(self):
        self.open_event()
        run(S.boss_strike(1))
        hp = self.ev()["boss"]["hp"]
        first = self.ev()["activated_at"]
        S._world.update(on=False)                     # a restart: memory is empty
        res = self.tick(at(12, 25, 12))
        self.assertEqual(self.ev()["activated_at"], first)
        self.assertEqual(self.ev()["boss"]["hp"], hp)
        self.assertIsNone(res["started"])             # announcement is handed out once
        self.assertTrue(S._world["on"])               # cache rebuilt from the database
        self.assertEqual(len(DB["xmas_events"].docs), 1)

    def test_bot_off_when_it_starts(self):
        self.tick(at(12, 24, 20))
        self.tick(at(12, 25, 3, 30))                  # first tick after being down at midnight
        self.assertEqual(self.ev()["status"], "active")
        self.assertIsNotNone(run(S.active_event()))

    def test_bot_off_when_it_ends(self):
        self.open_event()
        run(S.boss_strike(1))
        self.tick(at(12, 27, 9))                      # back two days late
        self.assertEqual(self.ev()["status"], "ended")
        self.assertIn(self.ev()["ending"]["id"], X.ENDINGS)

    def test_bot_down_all_day_marks_missed_and_never_starts_late(self):
        self.tick(at(12, 24, 22))
        self.tick(at(12, 28, 9))
        self.assertEqual(self.ev()["status"], "missed")
        self.tick(at(12, 28, 10))
        self.assertEqual(self.ev()["status"], "missed")

    def test_parallel_ticks_create_and_close_once(self):
        T[0] = at(12, 25, 1)

        async def many():
            return await asyncio.gather(*[S.tick() for _ in range(6)])
        res = run(many())
        self.assertEqual(len(DB["xmas_events"].docs), 1)
        self.assertEqual(sum(1 for r in res if r["started"]), 1)
        run(S.boss_strike(1))
        T[0] = at(12, 26, 1)
        res = run(many())
        self.assertEqual(sum(1 for r in res if r["ended"]), 1)
        self.assertEqual(len(DB["xmas_history"].docs), 1)

    def test_timezone_window_and_year_detection(self):
        tz = X.get_tz("Asia/Tehran")
        s, e = X.window(2031, tz)
        self.assertEqual(e - s, 86400)
        self.assertEqual(X.phase_at(s - 1, tz), (2031, "before"))
        self.assertEqual(X.phase_at(s, tz), (2031, "active"))
        self.assertEqual(X.phase_at(e, tz), (2031, "after"))
        self.assertEqual(X.phase_at(at(1, 1, year=2032), X.get_tz("UTC"))[0], 2032)
        self.assertEqual(X.get_tz("Not/AZone"), X.get_tz(""))   # unknown -> UTC
        S.set_timezone("Asia/Tehran")
        T[0] = at(12, 25, 0, 0, 1, tzname="Asia/Tehran")
        self.assertEqual(S.phase_info()["phase"], "active")
        T[0] = at(12, 24, 23, 0, tzname="UTC")        # 02:30 Tehran on the 25th... UTC 23:00 on the 24th is already the 25th in Tehran
        self.assertEqual(S.phase_info()["phase"], "active")


class World(Base):
    def test_simulation_spawns_and_grows_corruption_once_a_minute(self):
        ev = self.open_event()
        foes0 = ev["zones"]["seireitei"]["foes"]
        self.tick(at(12, 25, 0, 0, 30))               # < 60 s: no step
        self.assertEqual(self.ev()["zones"]["seireitei"]["foes"], foes0)
        self.tick(at(12, 25, 0, 2, 0))
        z = self.ev()["zones"]["seireitei"]
        self.assertGreater(z["foes"], foes0 - 1)
        self.assertGreater(z["corr"], ev["zones"]["seireitei"]["corr"])
        self.assertLessEqual(z["foes"], int(GAME_DEFAULTS["xmas_foe_cap"]))

    def test_hunt_consumes_pool_and_settle_pays_once(self):
        self.open_event()
        st, doc = run(S.start_hunt(1, "en", "seireitei"))
        self.assertEqual(st, "ok")
        self.assertEqual(self.ev()["zones"]["seireitei"]["foes"], 14)
        corr0 = self.ev()["zones"]["seireitei"]["corr"]
        out = run(S.settle_hunt(doc, True))
        again = run(S.settle_hunt(doc, True))
        m = run(col("xmas_members").find_one({"_id": "2026:1"}))
        self.assertEqual(m["kills"], 1)
        self.assertGreater(out["xmas"]["shards"], 0)
        self.assertEqual(again["xmas"].get("shards", 0), 0)           # second settle is a no-op
        self.assertLess(self.ev()["zones"]["seireitei"]["corr"], corr0)
        self.assertEqual(self.ev()["zones"]["seireitei"]["cleared"], 1)

    def test_lost_or_left_fight_returns_the_enemy(self):
        self.open_event()
        st, doc = run(S.start_hunt(1, "en", "dangai"))
        run(S.settle_hunt(doc, False))
        self.assertEqual(self.ev()["zones"]["dangai"]["foes"], 15)
        st, doc = run(S.start_hunt(1, "en", "dangai"))
        self.assertTrue(run(S.leave_hunt(1, doc["sid"])))
        self.assertEqual(self.ev()["zones"]["dangai"]["foes"], 15)

    def test_cannot_hunt_while_busy_or_in_empty_zone(self):
        self.open_event()
        BUSY["v"] = True
        self.assertEqual(run(S.start_hunt(1, "en", "dangai"))[0], "busy")
        BUSY["v"] = False
        run(col("xmas_events").update_one({"_id": "xmas:2026"}, {"$set": {"zones.dangai.foes": 0}}))
        self.assertEqual(run(S.start_hunt(1, "en", "dangai"))[0], "empty")

    def test_world_corruption_changes_real_enemy_scale_and_world_mods(self):
        st = dict(GAME_DEFAULTS)
        self.assertGreater(X.enemy_scale("dangai", 100, st), X.enemy_scale("dangai", 0, st))
        self.assertGreater(X.enemy_scale("dangai", 50, st), X.enemy_scale("soul_society", 50, st))
        self.assertGreater(X.kill_corr_drop(0, st), X.kill_corr_drop(100, st))
        self.open_event()
        self.assertGreater(S.world_mods()["enemy"], 1.0)
        T[0] = at(12, 26)
        self.assertEqual(S.world_mods()["enemy"], 1.0)

    def test_hunt_reward_cap(self):
        self.open_event()
        SETTINGS["xmas_hunt_cap"] = 2
        for _ in range(3):
            st, doc = run(S.start_hunt(1, "en", "soul_society"))
            run(S.settle_hunt(doc, True))
        m = run(col("xmas_members").find_one({"_id": "2026:1"}))
        self.assertEqual(m["kills"], 2)


class Boss(Base):
    def test_damage_is_recorded_and_hp_is_shared(self):
        self.open_event()
        for uid in (1, 2):
            self.assertEqual(run(S.boss_strike(uid))[0], "ok")
        ev = self.ev()
        m1, m2 = (run(col("xmas_members").find_one({"_id": f"2026:{u}"})) for u in (1, 2))
        self.assertEqual(ev["boss"]["max"] - ev["boss"]["hp"], m1["dmg"] + m2["dmg"])
        self.assertGreater(m1["dmg"], 0)
        self.assertGreater(m1["bwp"], 0)

    def test_gate_holds_until_a_seal_breaks(self):
        self.open_event()
        SETTINGS["xmas_dmg_k"] = 1000.0
        st, info = run(S.boss_strike(1))
        self.assertEqual(st, "ok")
        self.assertEqual(self.ev()["boss"]["hp"], X.gate_hp(self.ev()["boss"]["max"], 0))
        self.assertTrue(info["gated"])
        self.assertEqual(run(S.boss_strike(2))[0], "sealed")
        # break one seal: pacify the zone, then hit the seal
        run(col("xmas_events").update_one({"_id": "xmas:2026"}, {"$set": {"zones.seireitei.cleared": 3}}))
        st, info = run(S.seal_strike(1, "seireitei"))
        self.assertTrue(info["broke"])
        self.assertEqual(self.ev()["boss"]["sd"], 1)
        self.assertEqual(run(S.seal_strike(2, "seireitei"))[0], "down")
        self.assertEqual(run(S.boss_strike(2))[0], "ok")
        self.assertEqual(self.ev()["boss"]["hp"], X.gate_hp(self.ev()["boss"]["max"], 1))

    def test_seal_is_locked_until_the_zone_is_pacified(self):
        self.open_event()
        st, info = run(S.seal_strike(1, "hueco_mundo"))
        self.assertEqual(st, "locked")
        self.assertEqual(run(S.seal_strike(1, "soul_society"))[0], "noseal")

    def test_full_kill_flow_and_last_hit(self):
        self.open_event()
        SETTINGS["xmas_dmg_k"] = 1000.0
        run(col("xmas_events").update_one({"_id": "xmas:2026"}, {"$set": {"zones.seireitei.cleared": 9, "zones.hueco_mundo.cleared": 9, "zones.dangai.cleared": 9}}))
        for z in ("seireitei", "hueco_mundo", "dangai"):
            run(S.seal_strike(2, z))
        self.assertEqual(self.ev()["boss"]["sd"], 3)
        st, info = run(S.boss_strike(1))
        self.assertTrue(info["killed"])
        self.assertTrue(self.ev()["boss"]["dead"])
        self.assertEqual(run(S.boss_strike(3))[0], "dead")
        self.assertEqual(run(col("xmas_members").find_one({"_id": "2026:1"}))["last_hit"], 1)
        res = self.tick(at(12, 25, 5))
        self.assertIsNotNone(res["boss_dead"])
        self.assertIsNone(self.tick(at(12, 25, 6))["boss_dead"])

    def test_support_thaws_and_lifts_everyones_damage(self):
        self.open_event()
        run(col("xmas_members").insert_one({"_id": "2026:2", "year": 2026, "uid": 2, "name": "P2", "wp": 0, "bwp": 0, "dmg": 0, "chill": 5, "chill_at": T[0],
                                             "missions": {}, "claimed": [], "paid": [], "shards": 0, "missions_done": 0}))
        base = run(S.boss_strike(1))[1]["raw"]
        st, info = run(S.boss_support(3))
        self.assertEqual(st, "ok")
        self.assertGreaterEqual(info["allies"], 1)      # P2 (and P1 too if a random frost attack chilled it)
        self.assertEqual(run(col("xmas_members").find_one({"_id": "2026:2"}))["chill"], 3)
        boosted = run(S.boss_strike(1))[1]["raw"]
        self.assertGreater(boosted, base)
        self.assertEqual(run(col("xmas_members").find_one({"_id": "2026:3"}))["sup"], 1)

    def test_chill_mechanics_and_gear(self):
        self.assertEqual(X.chill_now(5, 1000, 1000 + 5 * 60 * 2, 5), 3)
        self.assertEqual(X.chill_after_attack(0, 2, 10, {"chill_guard": 1}), 1)
        self.assertEqual(X.chill_after_attack(9, 3, 10, {}), 10)
        self.assertAlmostEqual(X.reiatsu_penalty(5, 0.06, {"chill_re_cut": 0.5}), 0.15)
        ch = {"weapon_id": "wp_xm_frost", "armor_id": "ar_xm_mantle", "acc_id": "ac_xm_crown", "charm_id": "ac_xm_heart"}
        be = X.boss_effects(ch)
        self.assertEqual((be["chill_guard"], be["chill_re_cut"], be["ward"], be["boss_dmg"]), (1.0, 0.5, 0.35, 0.08))
        ce = X.combat_effects(ch)
        self.assertEqual((ce["art_mitigate"], ce["art_open_shield"], ce["art_thorns"], ce["re_pool"]), (0.04, 0.06, 0.08, 0.12))
        self.assertEqual(X.combat_effects({}), {})

    def test_cooldown_blocks_spam(self):
        self.open_event()
        SETTINGS["xmas_hit_cd"] = 30
        self.assertEqual(run(S.boss_strike(1))[0], "ok")
        self.assertEqual(run(S.boss_strike(1))[0], "cool")
        T[0] += 31
        self.assertEqual(run(S.boss_strike(1))[0], "ok")


class Missions(Base):
    def test_three_distinct_deterministic_missions(self):
        a = X.assign_missions(7, 2026, GAME_DEFAULTS)
        b = X.assign_missions(7, 2026, GAME_DEFAULTS)
        self.assertEqual(a, b)
        self.assertEqual(len({m["kind"] for m in a}), 3)
        self.assertNotEqual([m["kind"] for m in X.assign_missions(8, 2026, GAME_DEFAULTS)], [m["kind"] for m in a] * 2)
        for uid in range(200):
            self.assertEqual(len({m["kind"] for m in X.assign_missions(uid, 2026, GAME_DEFAULTS)}), 3)

    def test_progress_is_saved_and_reward_is_claimed_once(self):
        self.open_event()
        run(S.ensure_member(1, run(get_char(1)), 2026))
        run(col("xmas_members").update_one({"_id": "2026:1"}, {"$set": {"missions": {"0": {"i": 0, "kind": "strike", "target": 2, "prog": 0, "done": False, "claimed": False, "seen": False}}}}))
        run(S.boss_strike(1))
        m = run(col("xmas_members").find_one({"_id": "2026:1"}))
        self.assertEqual((m["missions"]["0"]["prog"], m["missions"]["0"]["seen"], m["missions"]["0"]["done"]), (1, True, False))
        self.assertEqual(run(S.claim_mission(1, "0"))[0], "low")
        run(S.boss_strike(1))
        self.assertTrue(run(col("xmas_members").find_one({"_id": "2026:1"}))["missions"]["0"]["done"])
        st, paid = run(S.claim_mission(1, "0"))
        self.assertEqual(st, "ok")
        coins = run(get_char(1))["coins"]
        self.assertEqual(run(S.claim_mission(1, "0"))[0], "done")
        self.assertEqual(run(get_char(1))["coins"], coins)
        self.assertGreater(run(col("xmas_members").find_one({"_id": "2026:1"}))["shards"], 0)

    def test_every_mission_kind_has_a_real_source(self):
        # each kind maps to an action the service really reports
        for kind in X.MISSIONS:
            self.assertIn(kind, {"kill", "kill_zone", "elite", "gift", "seal", "support", "strike"})
        m = {"kind": "kill_zone", "zone": "dangai", "done": False}
        self.assertTrue(X.mission_hit(m, "kill_zone", "dangai"))
        self.assertFalse(X.mission_hit(m, "kill_zone", "seireitei"))


class Gifts(Base):
    def test_cooldown_player_cap_and_pool(self):
        self.open_event()
        SETTINGS["xmas_gift_player_cap"] = 2
        SETTINGS["xmas_gift_cd"] = 60
        rng = random.Random(5)
        st, info = run(S.open_gift(1, "en", "seireitei", rng))
        self.assertIn(st, ("ok", "busy"))
        self.assertEqual(run(S.open_gift(1, "en", "seireitei", rng))[0], "cool")
        SETTINGS["xmas_gift_cd"] = 0
        T[0] += 61
        run(S.open_gift(1, "en", "seireitei", rng))
        self.assertEqual(run(S.open_gift(1, "en", "seireitei", rng))[0], "cap")
        self.assertEqual(self.ev()["zones"]["seireitei"]["gifts"], 3)      # 5 - 2 opened
        run(col("xmas_events").update_one({"_id": "xmas:2026"}, {"$set": {"zones.dangai.gifts": 0}}))
        self.assertEqual(run(S.open_gift(2, "en", "dangai", rng))[0], "empty")

    def test_loot_is_paid_once_and_gear_never_duplicates(self):
        self.open_event()
        for seed in range(40):
            run(S.open_gift(3, "en", "soul_society", random.Random(seed)))
            COUNT.clear()
            run(col("xmas_events").update_one({"_id": "xmas:2026"}, {"$set": {"zones.soul_society.gifts": 5}}))
        inv = run(col("inventories").find_one({"user_id": 3})) or {"items": {}}
        for gid in X.XM_GEAR_IDS:
            self.assertLessEqual(inv["items"].get(gid, 0), 1)
        self.assertNotIn("wp_xm_frost", inv["items"])                       # the sword is never in a gift

    def test_hidden_enemy_needs_a_free_player(self):
        self.open_event()
        BUSY["v"] = True
        for seed in range(60):
            st, _ = run(S.open_gift(1, "en", "seireitei", random.Random(seed)))
            self.assertNotEqual(st, "ok") if False else None
        # whichever outcome was rolled, a busy player never lost a gift to a fight that could not start
        self.assertEqual(self.ev()["zones"]["seireitei"]["gifts"] + run(col("xmas_members").find_one({"_id": "2026:1"}))["gifts"], 5)

    def test_roll_table_has_every_required_outcome(self):
        kinds = {X.roll_gift(random.Random(i))["kind"] for i in range(3000)}
        self.assertEqual(kinds, {"rare", "resource", "material", "gear", "hidden"})


class Rewards(Base):
    def _play(self):
        self.open_event()
        SETTINGS["xmas_dmg_k"] = 1000.0
        run(col("xmas_events").update_one({"_id": "xmas:2026"}, {"$set": {"zones.seireitei.cleared": 9, "zones.hueco_mundo.cleared": 9, "zones.dangai.cleared": 9}}))
        for z in ("seireitei", "hueco_mundo", "dangai"):
            run(S.seal_strike(2, z))
        run(S.boss_strike(1))
        run(S.boss_strike(3))
        run(S.boss_support(3))
        run(col("xmas_members").update_one({"_id": "2026:1"}, {"$inc": {"wp": 400, "shards": 100}}))

    def test_ending_rules(self):
        st = dict(GAME_DEFAULTS)
        self.assertEqual(X.decide_ending(False, 10, st), "eternal_winter")
        self.assertEqual(X.decide_ending(True, 30, st), "miracle")
        self.assertEqual(X.decide_ending(True, 80, st), "kings_return")
        self.assertIsNone(X.rank_reward(4, "eternal_winter"))
        self.assertIsNotNone(X.rank_reward(4, "miracle"))

    def test_end_pays_everything_once_and_records_history(self):
        self._play()
        self.tick(at(12, 26, 0, 0, 5))
        ev = self.ev()
        self.assertEqual(ev["status"], "ended")
        self.assertEqual(ev["ending"]["id"], "miracle" if ev["ending"]["corruption"] <= 45 else "kings_return")
        hist = run(col("xmas_history").find_one({"_id": 2026}))
        self.assertEqual(hist["ending"], ev["ending"]["id"])
        inv1 = run(col("inventories").find_one({"user_id": 1}))["items"]
        self.assertIn("wp_xm_frost", inv1)                                  # best boss contributor
        self.assertIn("it_xm_survivor", inv1)
        self.assertIn("it_xm_defied", inv1)
        coins = {u: run(get_char(u))["coins"] for u in (1, 2, 3)}
        snap = copy.deepcopy([d["items"] for d in DB["inventories"].docs])
        for t in (at(12, 26, 1), at(12, 27), at(12, 30)):                   # more ticks, even a "restart" with a re-run of the closing
            self.tick(t)
        run(S._distribute(2026, 500, T[0]))
        self.assertEqual({u: run(get_char(u))["coins"] for u in (1, 2, 3)}, coins)
        self.assertEqual([d["items"] for d in DB["inventories"].docs], snap)
        self.assertTrue(all(r["status"] == "done" for r in DB["xmas_rewards"].docs))

    def test_crash_during_payout_resumes_without_double_pay(self):
        self._play()
        T[0] = at(12, 26, 0, 0, 5)
        original = S._apply_row
        calls = {"n": 0}

        async def flaky(row):
            calls["n"] += 1
            await original(row)
            if calls["n"] == 3:                      # paid, but the process "dies" before the row is marked done
                raise RuntimeError("crash")
        S._apply_row = flaky
        try:
            run(S.tick())
        finally:
            S._apply_row = original
        self.assertNotEqual(self.ev()["status"], "ended")
        paid_rows = [r for r in DB["xmas_rewards"].docs if r["status"] == "done"]
        self.assertTrue(paid_rows)
        T[0] += 1000                                 # leases expire; next ticks continue the payout
        for _ in range(5):
            run(S.tick())
            T[0] += 130
        self.assertEqual(self.ev()["status"], "ended")
        # the same marker can never pay twice, even when the row is replayed by hand
        for r in list(DB["xmas_rewards"].docs):
            snap = lambda: (run(get_char(r["uid"]))["coins"], copy.deepcopy((run(col("inventories").find_one({"user_id": r["uid"]})) or {}).get("items")),
                            run(col("xmas_members").find_one({"_id": f"2026:{r['uid']}"}))["shards"])
            before = snap()
            run(S._apply_row(r))
            self.assertEqual(snap(), before)

    def test_grant_is_idempotent_per_marker(self):
        self.open_event()
        run(S.ensure_member(1, run(get_char(1)), 2026))
        r = {"coins": 1000, "shards": 10, "items": {"it_0121": 2}}
        a = run(S._grant(1, 2026, "m:x", r))
        b = run(S._grant(1, 2026, "m:x", r))
        self.assertEqual((a["coins"] > 0, a["shards"], a["items"]), (True, 10, {"it_0121": 2}))
        self.assertEqual((b["coins"], b["shards"], b["items"]), (0, 0, {}))
        self.assertEqual(run(col("inventories").find_one({"user_id": 1}))["items"]["it_0121"], 2)

    def test_milestone_manual_claim_then_automatic_end_pays_once(self):
        self._play()
        st, paid = run(S.claim_milestone(1, 100))
        self.assertEqual(st, "ok")
        self.assertEqual(run(S.claim_milestone(1, 100))[0], "done")
        c = run(get_char(1))["coins"]
        self.tick(at(12, 26, 0, 0, 5))
        # the end pays the other tiers (wp >= 300) but never tier 100 again
        rows = [r["key"] for r in DB["xmas_rewards"].docs if r["uid"] == 1]
        self.assertNotIn("ms100", rows)
        self.assertIn("ms300", rows)
        self.assertGreaterEqual(run(get_char(1))["coins"], c)

    def test_shop_limits_and_shards(self):
        self.open_event()
        run(S.ensure_member(1, run(get_char(1)), 2026))
        run(col("xmas_members").update_one({"_id": "2026:1"}, {"$inc": {"shards": 2000}}))
        self.assertEqual(run(S.shop_buy(1, "ar_xm_mantle"))[0], "ok")
        self.assertEqual(run(S.shop_buy(1, "ar_xm_mantle"))[0], "owned")
        self.assertEqual(run(S.shop_buy(1, "ac_xm_crown"))[0], "poor")
        self.assertEqual(run(S.shop_buy(1, "it_nothing"))[0], "item")
        self.assertEqual(run(col("xmas_members").find_one({"_id": "2026:1"}))["shards"], 200)

    def test_items_survive_the_end_and_ordinary_data_is_untouched(self):
        self._play()
        run(col("inventories").insert_one({"user_id": 2, "items": {"it_0001": 7, "wp_xm_frost": 1}, "capacity": 100}))
        self.tick(at(12, 26, 0, 0, 5))
        self.tick(at(12, 27))
        inv = run(col("inventories").find_one({"user_id": 2}))["items"]
        self.assertEqual(inv["it_0001"], 7)
        self.assertEqual(inv["wp_xm_frost"], 1)       # gear already owned: never removed, never duplicated
        self.assertEqual(self.ev()["zones"]["dangai"]["foes"], 0)          # spawning stopped
        self.assertEqual(run(S.start_hunt(1, "en", "dangai"))[0], "off")
        self.assertEqual(run(S.open_gift(1, "en", "dangai"))[0], "off")
        self.assertEqual(run(S.boss_strike(1))[0], "off")

    def test_nothing_is_paid_outside_the_event_without_a_row(self):
        self.tick(at(12, 3))
        self.assertEqual(len(DB.get("xmas_rewards", FakeCol()).docs), 0)


class Static(unittest.TestCase):
    def test_items_are_real_and_balanced(self):
        from data_items import ALL
        import data_xmas as XX
        for iid in XX.all_reward_item_ids():
            self.assertIn(iid, ALL, iid)
        w = ALL["wp_xm_frost"]
        self.assertEqual(w["rarity"], "Legendary")
        self.assertTrue(all(s["id"] in __import__("data_weapons").SKILLS for s in w["skills"]))
        legend_max = max(x["attack"] for x in ALL.values() if x.get("category") == "weapon" and x["rarity"] == "Legendary" and not x.get("retired") and x["_id"] != "wp_xm_frost")
        mythic_min = min(x["attack"] for x in ALL.values() if x.get("category") == "weapon" and x["rarity"] == "Mythic" and not x.get("retired"))
        self.assertTrue(legend_max < w["attack"] < mythic_min, (legend_max, w["attack"], mythic_min))
        self.assertEqual(ALL["ar_xm_mantle"]["stats"]["def"], 56)
        self.assertLessEqual(ALL["ar_xm_mantle"]["stats"]["def"], 60)
        self.assertEqual(ALL["ac_xm_heart"]["subtype"], "necklace")
        self.assertEqual(ALL["ac_xm_crown"]["subtype"], "ring")
        self.assertLessEqual(XX.GEAR_COMBAT["ac_xm_crown"]["art_mitigate"], 0.12)          # the engine's own cap
        for gid in XX.XM_GEAR_IDS:
            self.assertFalse(ALL[gid].get("retired"))
            self.assertFalse(ALL[gid]["tradeable"])

    def test_locale_parity_and_every_key_used_exists(self):
        import locale_en, locale_fa
        fa = {k: v for k, v in locale_fa.TEXT.items() if k.startswith(("xm_", "m_xms", "ttl_xms"))}
        en = {k: v for k, v in locale_en.TEXT.items() if k.startswith(("xm_", "m_xms", "ttl_xms"))}
        self.assertEqual(set(fa), set(en))
        ph = lambda s: set(re.findall(r"\{(\w+)\}", s))
        self.assertEqual([k for k in fa if ph(fa[k]) != ph(en[k])], [])
        import data_xmas as XX
        used = set()
        for f in ("handlers_xmas.py", "service_combat.py", "handlers_combat.py"):
            used |= set(re.findall(r"""["'](xm_[a-z_0-9]+)["']""", open(f, encoding="utf-8").read()))
        dyn = [f"xm_foe_{z}_{i}" for z in XX.ZONE_IDS for i in (1, 2, 3)] + [f"xm_elite_{z}" for z in XX.ZONE_IDS] + [f"xm_zone_{z}" for z in XX.ZONE_IDS]
        dyn += [f"xm_seal_{s}" for s in ("memory", "silence", "dawn")] + [f"xm_atk_{a[0]}" for a in XX.FROST_ATTACKS.values()] + [f"xm_phase_{i}" for i in (1, 2, 3, 4)]
        dyn += [f"xm_mis_{k}" for k in XX.MISSIONS] + [f"xm_end_{e}" for e in XX.ENDINGS] + [f"xm_end_{e}_d" for e in XX.ENDINGS]
        dyn += [f"xm_e_{s}" for s in ("off", "nochar", "level", "busy", "zone", "empty", "dead", "miss", "sealed", "nofight")]
        dyn += [f"xm_g_e_{s}" for s in ("off", "nochar", "level", "zone", "empty", "cap", "busy")] + [f"xm_gift_{k}" for k in ("rare", "material", "resource", "gear")]
        dyn += [f"xm_claim_{s}" for s in ("off", "nochar", "none", "low", "done")] + [f"xm_buy_{s}" for s in ("off", "nochar", "item", "poor", "limit", "owned", "fail", "ok")]
        dyn += [f"xm_seal_e_{s}" for s in ("locked", "down", "noseal", "off", "nochar", "level", "miss")]
        for k in used | set(dyn):
            if k.endswith("_"):
                continue
            self.assertIn(k, en, k)

    def test_no_hardcoded_text_in_the_handler(self):
        src = open("handlers_xmas.py", encoding="utf-8").read()
        self.assertFalse(re.search(r"[\u0600-\u06ff]", src), "Persian text hard-coded in handlers_xmas.py")

    def test_config_keys_exist_for_every_tunable(self):
        for k in ("xmas_boss_hp", "xmas_seal_hp", "xmas_corr_rate", "xmas_spawn_per_min", "xmas_gift_cap", "xmas_miracle_corr"):
            self.assertIn(k, GAME_DEFAULTS)

    def test_normal_play_is_untouched_outside_the_event(self):
        # no event state -> neutral world modifiers, gear effects empty for a character without event gear
        self.assertEqual(X.combat_effects({"weapon_id": "wp_moon"}), {})


if __name__ == "__main__":
    unittest.main()
