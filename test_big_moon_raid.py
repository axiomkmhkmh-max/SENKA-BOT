import _testenv  # noqa: F401  (stubs missing aiogram/motor/pymongo)
"""Moon Raid (رید ماه شکسته). Pure rules + the service on a tiny in-memory MongoDB (the same operators the raid uses)."""
import _isolate  # noqa: E402

setUpModule, tearDownModule = _isolate.set_up, _isolate.tear_down

import asyncio
import copy
import random
import time
import unittest
from types import SimpleNamespace

import data_moon_raid as M
from config import GAME_DEFAULTS


# ---- in-memory MongoDB ---------------------------------------------------------------------------------------------------------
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
        elif isinstance(have, list) and not isinstance(v, list):
            if v not in have:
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

    async def count_documents(self, q):
        return len([d for d in self.docs if _match(d, q)])

    async def insert_one(self, doc):
        self.docs.append(copy.deepcopy(doc))

    def _apply(self, d, upd):
        for k, v in (upd.get("$set") or {}).items():
            _setp(d, k, v)
        for k, v in (upd.get("$inc") or {}).items():
            _setp(d, k, (_get(d, k) or 0) + v)
        for k in (upd.get("$unset") or {}):
            _unset(d, k)
        for k, v in (upd.get("$push") or {}).items():
            cur = _get(d, k) or []
            cur.append(copy.deepcopy(v))
            _setp(d, k, cur)
        for k, v in (upd.get("$addToSet") or {}).items():
            cur = _get(d, k) or []
            for x in (v["$each"] if isinstance(v, dict) and "$each" in v else [v]):
                if x not in cur:
                    cur.append(x)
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


class World:
    """One fake world per test: collections, characters, a bag, a settings dict."""

    def __init__(self):
        self.cols = {}
        self.paid = []
        self.bag = {}
        self.settings = {"moon_on": True}
        self.inv_ok = True

    def col(self, name):
        return self.cols.setdefault(name, FakeCol())

    async def game_settings(self):
        d = dict(GAME_DEFAULTS)
        d.update(self.settings)
        return d

    async def get_char(self, uid):
        return await self.col("characters").find_one({"user_id": uid})

    async def add_xp(self, uid, amount, source="", apply_rate=True, ch=None):
        self.paid.append(("xp", uid, amount))

    async def add_coins(self, uid, n, reason=""):
        self.paid.append(("coins", uid, n))
        return True

    async def bump_counter(self, key, n, cap, ttl_hours=48):
        c = self.col("counters")
        d = c._find({"key": key})
        if d is None:
            if n > cap:
                return False
            await c.insert_one({"key": key, "n": n})
            return True
        if d["n"] > cap - n:
            return False
        d["n"] += n
        return True

    async def counter_get(self, key):
        d = self.col("counters")._find({"key": key})
        return int((d or {}).get("n", 0))

    async def inv_add(self, uid, iid, qty=1, force=False, keep=False):
        if not self.inv_ok:
            return False
        self.bag[(uid, iid)] = self.bag.get((uid, iid), 0) + qty
        return True

    def add_char(self, uid, level=300, **extra):
        ch = {"user_id": uid, "name": f"P{uid}", "level": level, "race": "shinigami"}
        ch.update(extra)
        self.col("characters").docs.append(ch)
        return ch


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


def patched(world, power=5500):
    """Point service_moon_raid (and the lazy imports it makes) at the fake world. Returns (module, undo function)."""
    import database
    import service_bleach_systems as SB
    import service_moon_raid as SM
    old = {n: getattr(SM, n) for n in ("col", "game_settings", "bump_counter", "inv_add", "add_coins", "add_xp", "get_char", "xp_to_next", "power", "ReturnDocument")}
    old_db, old_sb = getattr(database, "counter_get", None), getattr(SB, "stance_mult", None)
    SM.col, SM.game_settings, SM.bump_counter, SM.inv_add = world.col, world.game_settings, world.bump_counter, world.inv_add
    SM.add_coins, SM.add_xp, SM.get_char = world.add_coins, world.add_xp, world.get_char
    SM.xp_to_next, SM.power, SM.ReturnDocument = (lambda lv: 100000), (lambda ch: power), SimpleNamespace(AFTER=1, BEFORE=0)
    database.counter_get, SB.stance_mult = world.counter_get, (lambda ch: 1.0)

    def undo():
        for n, v in old.items():
            setattr(SM, n, v)
        if old_db is not None:
            database.counter_get = old_db
        if old_sb is not None:
            SB.stance_mult = old_sb
    return SM, undo


# ---- pure rules --------------------------------------------------------------------------------------------------------------------
class Rules(unittest.TestCase):
    def test_nobody_can_win_alone(self):
        self.assertEqual(M.min_party(), 10)
        self.assertEqual(M.cap_for(M.RAID["hp"]), 300_000_000)
        self.assertGreaterEqual(M.RAID["hp"] / M.cap_for(M.RAID["hp"]), 10 - 1e-9)

    def test_party_fits_in_the_window(self):
        # a party of the minimum can only finish by everyone using their strikes: check the strike count a player gets in the raid's life
        strikes = M.HOURS * 3600 // M.STRIKE["sec"] + M.STRIKE["cap"]
        self.assertGreater(strikes, 100)
        self.assertGreaterEqual(M.MAX_PARTY, M.min_party() * 2)

    def test_phase_and_damage_multipliers(self):
        self.assertEqual([M.phase(f) for f in (1.0, 0.67, 0.5, 0.34, 0.2, 0.0)], [1, 1, 2, 2, 3, 3])
        rng = random.Random(1)
        a = M.hit_damage(1000, 100.0, 1.0, 1.0, 0, "hit", random.Random(1))
        b = M.hit_damage(1000, 100.0, 1.0, 0.2, 0, "hit", random.Random(1))
        c = M.hit_damage(1000, 100.0, 1.0, 0.2, 0, "spc", random.Random(1))
        self.assertLess(b, a)            # strikes weaken in the Eclipse
        self.assertGreater(c, 3 * a)     # a Special is 3x and stronger late
        self.assertGreater(M.hit_damage(1000, 100.0, 1.0, 1.0, 4, "hit", random.Random(1)), a)
        self.assertEqual(rng.random() >= 0, True)

    def test_rally_is_capped(self):
        self.assertAlmostEqual(M.rally_mult(0), 1.0)
        self.assertAlmostEqual(M.rally_mult(3), 1.12)
        self.assertAlmostEqual(M.rally_mult(99), 1.0 + M.RALLY_PER * M.RALLY_MAX)

    def test_charges(self):
        now = 1_000_000.0
        m = M.new_member(now)
        for kind, cap in (("hit", 6), ("spc", 3), ("rly", 2)):
            self.assertEqual(M.charges(m, now, kind), (cap, 0))
        m.update(M.after_use(m, now, "hit"))
        self.assertEqual(M.charges(m, now, "hit")[0], 5)
        self.assertEqual(M.charges(m, now + 600, "hit")[0], 6)
        m.update(M.after_use(m, now, "hit", extra=2))
        self.assertEqual(M.charges(m, now, "hit")[0], 2)        # Moon Pulse took more
        m = {"t": now, "c": 1}
        m.update(M.after_use(m, now, "hit", extra=5))
        self.assertEqual(m["c"], 0)                              # never below zero

    def test_paid_weight(self):
        self.assertEqual(M.paid_weight(0), 0.0)
        self.assertAlmostEqual(M.paid_weight(0.10), 1.0)
        self.assertLess(M.paid_weight(0.01), 0.5)
        self.assertGreater(M.paid_weight(0.01), 0.0)

    def test_reward(self):
        xp, coins, mc = M.reward(300, 100000, 1.0, 0)
        self.assertEqual(xp, 150000)
        self.assertEqual(mc, M.COINS_BASE + M.COINS_TOP[0])
        self.assertEqual(M.reward(300, 100000, 1.0, 5)[2], M.COINS_BASE)
        self.assertEqual(M.reward(300, 100000, 0.0, 9)[2], 0)

    def test_titles(self):
        self.assertEqual(M.titles_for(0.01, 5, False), [])
        self.assertEqual(M.titles_for(0.05, 5, False), ["moonbreaker"])
        self.assertEqual(M.titles_for(0.10, 0, True), ["moonbreaker", "sovereign_bane", "last_light"])
        ch = {"moon_titles": ["moonbreaker"], "moon_title": "moonbreaker"}
        self.assertEqual(M.title_bonus(ch), M.TITLES["moonbreaker"]["bonus"])
        self.assertEqual(M.title_bonus({"moon_titles": [], "moon_title": "moonbreaker"}), {})   # not owned: nothing
        self.assertEqual(M.title_bonus({}), {})


class Items(unittest.TestCase):
    def test_items_are_registered_and_mythic(self):
        from data_items import ALL
        for iid in M.MOON_ITEM_IDS:
            self.assertIn(iid, ALL)
            self.assertEqual(ALL[iid]["rarity"], "Mythic")
            self.assertFalse(ALL[iid]["tradeable"])
            self.assertTrue(ALL[iid]["name_fa"] and ALL[iid]["name_en"] and ALL[iid]["desc_fa"] and ALL[iid]["desc_en"])

    def test_no_id_clash_with_old_items(self):
        from data_abyss import RAID_ITEM_IDS
        from data_mythic import MYTHIC_ITEM_IDS
        self.assertFalse(set(M.MOON_ITEM_IDS) & (set(RAID_ITEM_IDS) | set(MYTHIC_ITEM_IDS)))
        self.assertEqual(len(M.MOON_ITEM_IDS), len(set(M.MOON_ITEM_IDS)))

    def test_they_never_enter_a_random_pool(self):
        from data_items import BY_RARITY
        pooled = {i for ids in BY_RARITY.values() for i in ids}
        self.assertFalse(set(M.MOON_ITEM_IDS) & pooled)

    def test_weapon_has_what_combat_reads(self):
        w = M.MOON_WEAPON
        for k in ("attack", "crit", "element", "weapon_type", "skills", "level_req", "slot", "durability", "rarity"):
            self.assertIn(k, w)
        from data_weapons import ELEMENTS, SKILLS, TYPES, WEAPONS
        self.assertIn(w["element"], ELEMENTS)
        self.assertIn(w["weapon_type"], TYPES)
        for s in w["skills"]:
            self.assertIn(s["id"], SKILLS)
        self.assertGreater(w["attack"], max(x["attack"] for x in WEAPONS if x["rarity"] == "Mythic"))

    def test_relics_use_known_kinds(self):
        for it in M.MOON_ITEMS:
            if it["category"] == "relic":
                self.assertIn(it["effect"]["kind"], ("dmg", "def", "crit", "regen", "xp", "drop", "coin", "hunt", "calm", "stab"))
                self.assertGreaterEqual(it["level_req"], 250)

    def test_shop_is_consistent(self):
        from data_items import ALL
        seen = set()
        for iid, price, lim in M.shop_list():
            self.assertIn(iid, ALL)
            self.assertNotIn(iid, seen)
            seen.add(iid)
            self.assertGreater(price, 0)
            self.assertGreaterEqual(lim, 0)
        self.assertEqual(M.shop_price("wp_moon"), (3000, 1))
        self.assertIsNone(M.shop_price("nope"))
        rarities = {ALL[i]["rarity"] for i, _p, _l in M.shop_list()}
        self.assertTrue({"Legendary", "Mythic"} <= rarities)

    def test_every_drop_is_sold_too(self):
        sold = {i for i, _p, _l in M.shop_list()}
        self.assertTrue(set(M.DROPS) <= sold)

    def test_the_cub_is_exclusive(self):
        import service_economy as S
        self.assertEqual(S.PETS[S.MOON_SP], M.PET_NAME)
        self.assertEqual(S.MOON_SP, S.HATCH_POOL)            # the last species, outside the random pool
        self.assertEqual(S.EXCLUSIVE_SP["moon"], S.MOON_SP)
        from data_items import ALL
        self.assertEqual(ALL["it_mn04"]["effect"]["sp_key"], "moon")
        self.assertEqual(S.PETS[:S.HATCH_POOL][0][0], "Spirit Fox")   # old species did not move


class Bonuses(unittest.TestCase):
    def _bonus(self, ch):
        import data_crafting as C
        from data_items import ALL
        st = {k: 1.0 for k in ("relic_k", "pet_k", "art_k")}
        st.update(GAME_DEFAULTS)
        return C.player_bonus(ch, ALL, st)

    def test_moon_cub_hits_harder_than_a_common_pet(self):
        import service_economy as S
        base = {"user_id": 1, "level": 300, "race": "shinigami"}
        cub = self._bonus(dict(base, pets=[{"sp": S.MOON_SP, "tier": 8, "role": "fang"}]))["dmg"]
        fox = self._bonus(dict(base, pets=[{"sp": 2, "tier": 8, "role": "fang"}]))["dmg"]   # Ember Wisp: the common damage pet
        self.assertGreater(cub, fox)
        self.assertAlmostEqual(cub, M.PET_ROLE[1] * 9 * GAME_DEFAULTS["pet_k"], places=6)

    def test_title_bonus_needs_ownership_and_equip(self):
        base = {"user_id": 1, "level": 300, "race": "shinigami"}
        none = self._bonus(base)["dmg"]
        owned = self._bonus(dict(base, moon_titles=["sovereign_bane"], moon_title="sovereign_bane"))["dmg"]
        notowned = self._bonus(dict(base, moon_title="sovereign_bane"))["dmg"]
        self.assertAlmostEqual(owned - none, M.TITLES["sovereign_bane"]["bonus"]["dmg"], places=6)
        self.assertAlmostEqual(notowned, none)


# ---- the service -----------------------------------------------------------------------------------------------------------------------
class Service(unittest.TestCase):
    def setUp(self):
        self.w = World()
        self.SM, self._undo = patched(self.w)
        self.addCleanup(self._undo)

    def raid(self):
        return self.w.col("moon_raids").docs[0]

    def test_off_by_default_and_gates(self):
        self.assertFalse(GAME_DEFAULTS["moon_on"])
        self.w.settings["moon_on"] = False
        self.w.add_char(1)
        self.assertEqual(run(self.SM.create(1))[0], "off")
        self.assertEqual(run(self.SM.act(1, "hit"))[0], "off")
        self.w.settings["moon_on"] = True
        self.assertEqual(run(self.SM.create(99))[0], "nochar")
        self.w.add_char(2, level=100)
        self.assertEqual(run(self.SM.create(2))[0], "level")

    def test_create_join_and_limits(self):
        for u in (1, 2, 3, 4):
            self.w.add_char(u)
        res, doc = run(self.SM.create(1))
        self.assertEqual(res, "ok")
        self.assertEqual(doc["hp"], M.RAID["hp"])
        self.assertEqual(run(self.SM.create(1))[0], "busy")
        self.assertEqual(run(self.SM.join(2, doc["_id"]))[0], "ok")
        self.assertEqual(run(self.SM.join(2, doc["_id"]))[0], "busy")
        self.assertEqual(run(self.SM.join(3, "nope"))[0], "gone")
        self.assertEqual(len(run(self.SM.open_raids())), 1)
        self.assertEqual(run(self.SM.create(3))[0], "ok")           # second raid
        self.assertEqual(run(self.SM.create(4))[0], "many")         # the active-raid cap (2)

    def test_daily_opening_limit(self):
        self.w.add_char(1)
        self.assertEqual(run(self.SM.create(1))[0], "ok")
        self.w.raid = None
        self.w.col("moon_raids").docs[0]["status"] = "expired"
        self.assertEqual(run(self.SM.create(1))[0], "daily")

    def test_party_is_capped(self):
        for u in range(1, M.MAX_PARTY + 3):
            self.w.add_char(u)
        res, doc = run(self.SM.create(1))
        got = [run(self.SM.join(u, doc["_id"]))[0] for u in range(2, M.MAX_PARTY + 3)]
        self.assertEqual(got.count("ok"), M.MAX_PARTY - 1)
        self.assertEqual(got[-1], "full")

    def test_strike_credits_damage_and_spends_a_charge(self):
        self.w.add_char(1)
        run(self.SM.create(1))
        res, doc, info = run(self.SM.act(1, "hit", random.Random(3)))
        self.assertEqual(res, "hit")
        self.assertGreater(info["dmg"], 0)
        d = self.raid()
        self.assertEqual(d["hits"]["1"], info["dmg"])
        self.assertEqual(d["hp"], d["max_hp"] - info["dmg"])
        self.assertLess(d["mem"]["1"]["c"], M.STRIKE["cap"])

    def test_no_charge_no_strike(self):
        self.w.add_char(1)
        run(self.SM.create(1))
        for _ in range(M.STRIKE["cap"]):
            self.assertEqual(run(self.SM.act(1, "hit", random.Random(0)))[0], "hit")
            self.raid()["mem"]["1"]["c"] = max(0, self.raid()["mem"]["1"]["c"])  # no refill
            self.raid()["mem"]["1"]["t"] = time.time()
        self.raid()["mem"]["1"]["c"] = 0
        res, _doc, info = run(self.SM.act(1, "hit"))
        self.assertEqual(res, "cd")
        self.assertGreater(info["wait"], 0)

    def test_one_fighter_can_never_pass_the_cap(self):
        """The heart of the raid: even someone who hits for billions with unlimited charges cannot take more than their share."""
        self.SM.power = lambda ch: 10 ** 9
        self.w.add_char(1, level=900)
        run(self.SM.create(1))
        cap = M.cap_for(M.RAID["hp"])
        results = []
        for _ in range(200):
            m = self.raid()["mem"]["1"]
            m.update({"c": 6, "t": time.time(), "sc": 3, "st": time.time()})     # refill every time
            results.append(run(self.SM.act(1, random.choice(["hit", "spc"]), random.Random(5)))[0])
            if results[-1] == "capped":
                break
        self.assertIn("capped", results)
        d = self.raid()
        self.assertEqual(d["hits"]["1"], cap)
        self.assertEqual(d["hp"], d["max_hp"] - cap)
        self.assertGreaterEqual(d["hp"], d["max_hp"] * (1 - M.CAP_SHARE) - 1)
        self.assertEqual(d["status"], "active")

    def test_a_party_of_ten_can_kill_it_and_everyone_is_paid(self):
        self.w.settings["moon_hp_k"] = 1e-6                               # a boss of 3,000 HP: the cap is 300 per fighter
        self.SM.power = lambda ch: 10 ** 6
        for u in range(1, 11):
            self.w.add_char(u, level=300)
        res, doc = run(self.SM.create(1))
        self.assertEqual(doc["hp"], 3000)
        for u in range(2, 11):
            self.assertEqual(run(self.SM.join(u, doc["_id"]))[0], "ok")
        last = None
        for u in range(1, 11):
            last = run(self.SM.act(u, "hit", random.Random(u)))
            self.assertIn(last[0], ("hit", "dead"))
            self.assertEqual(self.raid()["hits"][str(u)], 300)
            if u < 10:
                self.assertEqual(last[0], "hit")
        self.assertEqual(last[0], "dead")                                  # the tenth blow kills it, not before
        d = self.raid()
        self.assertEqual(d["status"], "dead")
        self.assertEqual(d["killer"], 10)
        rows = last[2]["settled"]
        self.assertEqual(len(rows), 10)
        for r in rows:
            self.assertGreater(r["mc"], 0)
            self.assertIn("moonbreaker", r["titles"])                      # everyone had 10%
        self.assertTrue(any("last_light" in r["titles"] for r in rows if r["uid"] == 10))
        self.assertEqual(sum(1 for r in rows if "sovereign_bane" in r["titles"]), 1)
        ch = run(self.w.get_char(10))
        self.assertIn("last_light", ch["moon_titles"])
        self.assertGreater(ch["moon_coins"], 0)
        paid = {(k, u) for k, u, _n in self.w.paid}
        for u in range(1, 11):
            self.assertIn(("xp", u), paid)
            self.assertIn(("coins", u), paid)

    def test_nine_cannot_kill_it(self):
        self.w.settings["moon_hp_k"] = 1e-6
        self.SM.power = lambda ch: 10 ** 6
        for u in range(1, 10):
            self.w.add_char(u)
        res, doc = run(self.SM.create(1))
        for u in range(2, 10):
            run(self.SM.join(u, doc["_id"]))
        for u in range(1, 10):
            for _ in range(5):
                self.raid()["mem"][str(u)].update({"c": 6, "t": time.time(), "sc": 3, "st": time.time()})
                run(self.SM.act(u, random.choice(["hit", "spc"]), random.Random(u)))
        d = self.raid()
        self.assertEqual(d["status"], "active")
        self.assertEqual(d["hp"], 3000 - 9 * 300)

    def test_rally(self):
        for u in (1, 2):
            self.w.add_char(u)
        res, doc = run(self.SM.create(1))
        run(self.SM.join(2, doc["_id"]))
        res, d, info = run(self.SM.act(1, "rly"))
        self.assertEqual(res, "rally")
        self.assertEqual(info["live"], 1)
        self.assertEqual(run(self.SM.act(1, "rly"))[0], "has")             # one live Rally each
        # a rally lifts the other fighter's next blow
        a = M.hit_damage(5500, 150.0, 1.0, 1.0, 0, "hit", random.Random(4))
        res, d, info = run(self.SM.act(2, "hit", random.Random(4)))
        self.assertEqual(info["live"], 1)
        self.assertGreater(info["dmg"], a)
        # the cap on live Rallies
        for i in range(10, 10 + M.RALLY_MAX):
            self.raid()["rl"][str(i)] = time.time() + 600
        self.assertEqual(run(self.SM.act(2, "rly"))[0], "maxed")

    def test_expired_rally_does_not_count(self):
        self.w.add_char(1)
        run(self.SM.create(1))
        self.raid()["rl"]["7"] = time.time() - 5
        self.assertEqual(self.SM.live_rallies(self.raid(), time.time()), 0)

    def test_moon_pulse_drains_a_stored_charge(self):
        class Always:
            def random(self):
                return 0.0

            def uniform(self, a, b):
                return 1.0
        self.w.add_char(1)
        run(self.SM.create(1))
        res, doc, info = run(self.SM.act(1, "hit", Always()))
        self.assertTrue(info["retal"])
        self.assertEqual(self.raid()["mem"]["1"]["c"], M.STRIKE["cap"] - 2)
        # with a single charge left there is nothing to drain
        self.raid()["mem"]["1"].update({"c": 1, "t": time.time()})
        res, doc, info = run(self.SM.act(1, "hit", Always()))
        self.assertFalse(info["retal"])
        self.assertEqual(self.raid()["mem"]["1"]["c"], 0)

    def test_tick_expires_and_announces_once(self):
        self.w.add_char(1)
        run(self.SM.create(1))
        self.raid()["end_at"] = time.time() - 1
        out = run(self.SM.tick())
        self.assertEqual(len(out["expired"]), 1)
        self.assertEqual(len(run(self.SM.tick())["expired"]), 0)
        self.assertEqual(self.raid()["status"], "expired")
        self.assertIsNone(run(self.SM.my_raid(1)))

    def test_drops_follow_chance_and_weight(self):
        class Zero:
            def random(self):
                return 0.0
        self.w.add_char(1)
        doc = {"_id": "x", "max_hp": 1000, "names": {"1": "P1"}}
        row = run(self.SM._pay(doc, 1, 100, 0, False, Zero()))
        self.assertEqual(set(row["items"]), set(M.DROPS))
        self.assertIn("1", [str(i) for i in (1,)])
        for iid in M.DROPS:
            self.assertEqual(self.w.bag[(1, iid)], 1)

        class One:
            def random(self):
                return 0.999
        self.w.add_char(2)
        row = run(self.SM._pay(doc, 2, 100, 3, False, One()))
        self.assertEqual(row["items"], [])

    def test_shop(self):
        self.w.add_char(1, moon_coins=800)
        self.assertEqual(run(self.SM.buy(1, "nope")), ("item", 0))
        self.assertEqual(run(self.SM.buy(9, "it_mn06")), ("none", 0))
        res, left = run(self.SM.buy(1, "it_mn06"))
        self.assertEqual((res, left), ("ok", 680))
        self.assertEqual(self.w.bag[(1, "it_mn06")], 1)
        for _ in range(2):
            self.assertEqual(run(self.SM.buy(1, "it_mn06"))[0], "ok")
        self.assertEqual(run(self.SM.buy(1, "it_mn06"))[0], "limit")       # 3 a week
        self.assertEqual(run(self.w.get_char(1))["moon_coins"], 800 - 3 * 120)
        self.assertEqual(run(self.SM.buy(1, "wp_moon"))[0], "poor")
        # a failed purchase gives nothing and costs nothing (and the weekly slot is given back)
        self.assertEqual(run(self.SM.buy(1, "it_m001"))[0], "ok")
        before = run(self.w.get_char(1))["moon_coins"]
        self.w.inv_ok = False
        self.assertEqual(run(self.SM.buy(1, "it_m002"))[0], "fail")
        self.assertEqual(run(self.w.get_char(1))["moon_coins"], before)
        self.w.inv_ok = True
        self.assertEqual(run(self.SM.buy(1, "it_m002"))[0], "ok")
        self.assertEqual(run(self.SM.shop_state(1))["it_m002"], 1)

    def test_poor_buy_does_not_burn_the_weekly_slot(self):
        self.w.add_char(1, moon_coins=10)
        self.assertEqual(run(self.SM.buy(1, "it_mn01"))[0], "poor")
        self.w.col("characters").docs[0]["moon_coins"] = 5000
        self.assertEqual(run(self.SM.buy(1, "it_mn01"))[0], "ok")           # limit is 1 a week: the slot was given back

    def test_titles(self):
        self.w.add_char(1, moon_titles=["moonbreaker"])
        self.assertEqual(run(self.SM.set_title(1, "sovereign_bane")), "locked")
        self.assertEqual(run(self.SM.set_title(1, "zzz")), "unknown")
        self.assertEqual(run(self.SM.set_title(1, "moonbreaker")), "ok")
        self.assertEqual(run(self.w.get_char(1))["moon_title"], "moonbreaker")
        self.assertEqual(run(self.SM.set_title(1, "")), "ok")
        self.assertNotIn("moon_title", run(self.w.get_char(1)))
        self.assertEqual(run(self.SM.set_title(5, "moonbreaker")), "none")


if __name__ == "__main__":
    unittest.main()


# ---- the exclusive companion: hatching ----------------------------------------------------------------------------------------------
class Eggs(unittest.TestCase):
    def setUp(self):
        import service_effects as SE
        self.SE = SE
        self.w = World()
        self.w.settings["egg_hatch_explores"] = 0
        self._old = {n: getattr(SE, n) for n in ("col", "get_char", "game_settings", "inv_remove", "inv_add", "ReturnDocument")}
        SE.col, SE.get_char, SE.game_settings, SE.inv_add = self.w.col, self.w.get_char, self.w.game_settings, self.w.inv_add
        SE.ReturnDocument = SimpleNamespace(AFTER=1, BEFORE=0)

        async def rm(uid, iid, qty=1):
            if self.w.bag.get((uid, iid), 0) >= qty:
                self.w.bag[(uid, iid)] -= qty
                return True
            return False
        SE.inv_remove = rm
        self.addCleanup(lambda: [setattr(SE, n, v) for n, v in self._old.items()])
        self.w.add_char(1, pets=[])

    def test_the_moon_egg_always_hatches_the_cub(self):
        import service_economy as S
        for _ in range(5):
            self.w.col("characters").docs[0]["pets"] = []
            self.w.bag[(1, "it_mn04")] = 1
            res, sp = run(self.SE.use_egg(1, "it_mn04"))
            self.assertEqual((res, sp), ("ok", S.MOON_SP))
            pet = self.w.col("characters").docs[0]["pets"][0]
            self.assertEqual((pet["sp"], pet["tier"]), (S.MOON_SP, 8))
        self.assertEqual(self.w.bag[(1, "it_mn04")], 0)

    def test_random_eggs_never_hatch_the_cub(self):
        import service_economy as S
        seen = set()
        for _ in range(400):
            self.w.col("characters").docs[0]["pets"] = []
            self.w.bag[(1, "it_m006")] = 1
            res, sp = run(self.SE.use_egg(1, "it_m006"))
            self.assertEqual(res, "ok")
            seen.add(sp)
        self.assertNotIn(S.MOON_SP, seen)
        self.assertTrue(seen <= set(range(S.HATCH_POOL)))
        self.assertGreater(len(seen), 8)

    def test_the_incubator_keeps_the_species(self):
        import service_economy as S
        self.w.settings["egg_hatch_explores"] = 2
        self.w.bag[(1, "it_mn04")] = 1
        res, n = run(self.SE.use_egg(1, "it_mn04"))
        self.assertEqual((res, n), ("incubate", 2))
        self.assertEqual(self.w.col("characters").docs[0]["incubator"]["sp"], S.MOON_SP)
        self.assertIsNone(run(self.SE.tick_incubator(1)))
        pet = run(self.SE.tick_incubator(1))
        self.assertEqual(pet["sp"], S.MOON_SP)
        self.assertNotIn("incubator", self.w.col("characters").docs[0])
        # an ordinary egg still hatches a random common species
        self.w.bag[(1, "it_m006")] = 1
        self.w.col("characters").docs[0]["pets"] = []
        run(self.SE.use_egg(1, "it_m006"))
        run(self.SE.tick_incubator(1))
        pet = run(self.SE.tick_incubator(1))
        self.assertLess(pet["sp"], S.HATCH_POOL)
