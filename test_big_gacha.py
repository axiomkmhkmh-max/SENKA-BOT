import _testenv  # noqa: F401
"""Summons: the Mythic guarantee, the lifetime cap, legacy players, and the progress lines."""
import _isolate  # noqa: E402

setUpModule, tearDownModule = _isolate.set_up, _isolate.tear_down

import asyncio
import random
import unittest
from types import SimpleNamespace

from config import GAME_DEFAULTS


class Col:
    def __init__(self):
        self.d = {}

    async def find_one(self, q):
        import copy
        return copy.deepcopy(self.d.get(q["user_id"]))

    async def update_one(self, q, u, upsert=False):
        d = self.d.setdefault(q["user_id"], {"user_id": q["user_id"]})
        for k, v in (u.get("$set") or {}).items():
            d[k] = v
        for k, v in (u.get("$inc") or {}).items():
            if k.startswith("chars."):
                d.setdefault("chars", {})
                d["chars"][k[6:]] = d["chars"].get(k[6:], 0) + v
            else:
                d[k] = d.get(k, 0) + v


class AlwaysCommon(random.Random):
    """The rarity roll always says Common; everything else is real, so only pity can produce anything better."""
    def choices(self, population, weights=None, **kw):
        if len(population) == 6 and list(population) == list(range(6)):
            return [0]
        return super().choices(population, weights, **kw)


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


class World:
    def __init__(self, settings=None, rng=random.Random):
        import service_economy as S
        self.S = S
        self.settings = dict(GAME_DEFAULTS)
        self.settings.update(settings or {})
        self.col = Col()
        self.names = ("col", "game_settings", "try_cooldown", "add_coins", "bump_quest", "inv_add", "log_event", "random")
        self.old = {n: getattr(S, n) for n in self.names}

        async def gs():
            return dict(self.settings)

        async def no(*a, **k):
            return False

        async def yes(*a, **k):
            return True

        async def none(*a, **k):
            return None
        S.col = lambda n: self.col
        S.game_settings, S.try_cooldown, S.add_coins, S.bump_quest, S.inv_add, S.log_event = gs, no, yes, none, yes, lambda *a, **k: None
        S.random = SimpleNamespace(Random=rng, random=lambda: 0.5, choice=random.choice)   # no jackpot, the given rng for the rolls

    def undo(self):
        for n, v in self.old.items():
            setattr(self.S, n, v)

    def pull(self, uid, n=1):
        res, st = run(self.S.gacha_pull(uid, n))
        assert st == "ok", st
        return res

    def doc(self, uid):
        return self.col.d.get(uid)


class Pity(unittest.TestCase):
    def world(self, settings=None, rng=AlwaysCommon):
        w = World(settings, rng)
        self.addCleanup(w.undo)
        return w

    def test_default_is_on(self):
        self.assertEqual(GAME_DEFAULTS["gacha_pity_mythic"], 150)

    def test_a_mythic_every_150_pulls_when_luck_gives_nothing(self):
        w = self.world({"gacha_mythic_cap": 0})
        got = []
        for i in range(1, 451):
            r = w.pull(1)[0]
            if r["rar"] == "Mythic":
                got.append((i, r["pity"]))
        self.assertEqual(got, [(150, True), (300, True), (450, True)])
        self.assertEqual(w.doc(1)["since_myth"], 0)

    def test_the_counter_survives_between_pulls(self):
        w = self.world({"gacha_mythic_cap": 0})
        for _ in range(14):
            w.pull(1, 10)          # 140 pulls
        self.assertEqual(w.doc(1)["since_myth"], 140)
        self.assertEqual([r["rar"] for r in w.pull(1, 10)].count("Mythic"), 1)   # the 150th lands inside this ten

    def test_off_means_off(self):
        w = self.world({"gacha_pity_mythic": 0})
        self.assertEqual(sum(r["rar"] == "Mythic" for _ in range(60) for r in w.pull(1, 10)), 0)

    def test_the_lifetime_cap_still_holds_and_does_not_flood_legendaries(self):
        w = self.world({"gacha_mythic_cap": 2})
        rars = []
        for _ in range(60):
            rars += [r["rar"] for r in w.pull(1, 10)]               # 600 pulls
        self.assertEqual(rars.count("Mythic"), 2)
        after_cap = rars[300:]                                       # the second Mythic came at pull 300
        self.assertLessEqual(after_cap.count("Legendary"), 300 // 50 + 1)   # only the ordinary Legendary guarantee, not one per pull
        self.assertEqual(w.doc(1)["mythic"], 2)

    def test_legacy_player_who_never_got_one_is_at_the_edge(self):
        w = self.world({"gacha_mythic_cap": 0})
        w.col.d[7] = {"user_id": 7, "total": 1333, "since_rare": 0, "since_leg": 0, "chars": {}}
        first = w.pull(7)[0]
        self.assertEqual(first["rar"], "Mythic")                       # 2 million coins of pulls and nothing: this one pays out
        self.assertTrue(first["pity"])
        r = w.pull(7)[0]
        self.assertNotEqual(r["rar"], "Mythic")

    def test_legacy_player_with_a_mythic_is_not_pushed_to_the_edge(self):
        w = self.world({"gacha_mythic_cap": 0})
        w.col.d[8] = {"user_id": 8, "total": 1333, "mythic": 1, "since_rare": 0, "since_leg": 0, "chars": {}}
        self.assertNotEqual(w.pull(8)[0]["rar"], "Mythic")
        self.assertEqual(w.doc(8)["since_myth"], 1)

    def test_legacy_small_total_is_seeded_by_the_total(self):
        w = self.world({"gacha_mythic_cap": 0})
        w.col.d[9] = {"user_id": 9, "total": 40, "since_rare": 0, "since_leg": 0, "chars": {}}
        w.pull(9)
        self.assertEqual(w.doc(9)["since_myth"], 41)

    def test_with_real_luck_nobody_waits_longer_than_the_guarantee(self):
        w = self.world({"gacha_mythic_cap": 0}, rng=random.Random)
        worst = 0
        for uid in range(1, 41):
            gap = 0
            for _ in range(40):
                for r in w.pull(uid, 10):                              # 400 pulls each
                    gap += 1
                    if r["rar"] == "Mythic":
                        worst, gap = max(worst, gap), 0
            worst = max(worst, gap)
        self.assertLessEqual(worst, 150)

    def test_rates_of_the_lower_tiers_are_untouched(self):
        w = self.world({"gacha_mythic_cap": 0}, rng=random.Random)
        rars = [r["rar"] for uid in range(1, 31) for _ in range(20) for r in w.pull(uid, 10)]    # 6000 pulls
        n = len(rars)
        self.assertAlmostEqual(rars.count("Common") / n, 0.49, delta=0.03)
        self.assertGreater(rars.count("Mythic") / n, 0.004)             # at least the base 0.5%
        self.assertLess(rars.count("Mythic") / n, 0.012)


class Panel(unittest.TestCase):
    def test_progress_lines(self):
        from handlers_items import summon_progress
        st = {"gacha_pity_mythic": 150, "gacha_mythic_cap": 10}
        fa = summon_progress("fa", st, {"since_myth": 100, "mythic": 3})
        self.assertIn("۵۰", fa)
        self.assertIn("۳/۱۰", fa)
        en = summon_progress("en", st, {"since_myth": 100, "mythic": 3})
        self.assertIn("at most 50 more pulls", en)
        self.assertIn("3/10", en)
        capped = summon_progress("en", st, {"since_myth": 3, "mythic": 10})
        self.assertIn("reached the summon Mythic limit", capped)
        self.assertNotIn("guarantee", capped)                           # no guarantee line once it cannot fire
        self.assertEqual(summon_progress("en", {"gacha_pity_mythic": 0, "gacha_mythic_cap": 0}, {}), "")
        self.assertIn("⚠️", summon_progress("fa", st, {"mythic": 10}))


if __name__ == "__main__":
    unittest.main()
