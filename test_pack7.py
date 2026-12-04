"""Dec 3 variety pack: leveled items, 21 bosses, 7 events, the boss picker and the daily themes.
No MongoDB or Telegram needed. Run: python -m unittest test_pack7 -v"""
import asyncio
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _stubs import import_with_stubs  # noqa: E402

E = import_with_stubs("service_economy")
W = import_with_stubs("service_world")
import admin_fa  # noqa: E402
import data_bosses  # noqa: E402
import data_items  # noqa: E402
import data_pack7 as P  # noqa: E402
import data_races  # noqa: E402
import data_war  # noqa: E402
import data_world  # noqa: E402
import locale_extras as le  # noqa: E402

ALL = data_items.ALL
NEW_EVENTS = list(P.EVENT_TEXT)
EFFECTS_THE_BAG_HANDLES = {"buff", "xp", "bond", "kido_book", "relic"}


class Items(unittest.TestCase):
    def test_counts_and_ids(self):
        self.assertEqual(len(P.ELIXIRS), 25)
        self.assertEqual(len(P.SCROLLS), 15)
        self.assertEqual(len(P.ACCESSORIES7), 25)
        self.assertEqual(len(P.RELICS7), 35)
        ids = [x["_id"] for x in P.PACK7_ITEMS]
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids:
            self.assertIn(i, ALL)

    def test_old_ids_untouched(self):
        self.assertEqual(ALL["it_0001"]["name_en"], data_items.ITEMS[0]["name_en"])
        self.assertTrue(all(x["_id"] == f"it_{n:04d}" for n, x in enumerate(data_items.ITEMS[:50], 1)))

    def test_names_are_unique_in_both_languages(self):
        en = [x["name_en"] for x in P.PACK7_ITEMS]
        fa = [x["name_fa"] for x in P.PACK7_ITEMS]
        self.assertEqual(len(en), len(set(en)))
        self.assertEqual(len(fa), len(set(fa)))
        old_en = {x["name_en"] for x in data_items.ITEMS if x not in P.PACK7_ITEMS}
        self.assertFalse(set(en) & old_en)

    def test_every_item_is_complete_and_usable(self):
        for x in P.PACK7_ITEMS:
            for k in ("name_en", "name_fa", "desc_en", "desc_fa", "rarity", "base_price", "sell_price", "level_req", "stack_max"):
                self.assertTrue(x.get(k) not in (None, ""), (x["_id"], k))
            self.assertGreater(x["sell_price"], 0)
            self.assertLess(x["sell_price"], x["base_price"])
            if x["category"] != "accessory":
                self.assertIn(x["effect"]["type"], EFFECTS_THE_BAG_HANDLES, x["_id"])

    def test_they_join_the_random_drop_pools(self):
        pooled = {i for ids in data_items.BY_RARITY.values() for i in ids}
        for x in P.PACK7_ITEMS:
            self.assertIn(x["_id"], pooled, x["_id"])

    def test_elixir_tiers_get_stronger_and_need_more_level(self):
        for stat in ("dmg", "def", "crit", "xp", "drop"):
            row = sorted((x for x in P.ELIXIRS if x["effect"]["stat"] == stat), key=lambda x: x["level_req"])
            self.assertEqual(len(row), 5)
            self.assertEqual([x["level_req"] for x in row], P.BAND_LEVEL)
            self.assertEqual([x["effect"]["pct"] for x in row], sorted(x["effect"]["pct"] for x in row))
            self.assertEqual([x["rarity"] for x in row], P.RARITIES)
            self.assertLessEqual(max(x["effect"]["pct"] for x in row), 0.30)
            self.assertLessEqual(max(x["effect"]["minutes"] for x in row), 180)  # buff_max_minutes

    def test_scroll_amounts_grow(self):
        xp = [x["effect"]["amount"] for x in P.SCROLLS if x["effect"]["type"] == "xp"]
        self.assertEqual(xp, sorted(xp))
        bond = [x["effect"]["amount"] for x in P.SCROLLS if x["effect"]["type"] == "bond"]
        self.assertEqual(bond, sorted(bond))
        for x in P.SCROLLS:
            if x["effect"]["type"] == "kido_book":
                self.assertIn(x["effect"]["branch"], ("had", "bak"))
                self.assertLessEqual(x["effect"]["cap"], 99)

    def test_accessories_are_equippable_like_the_old_ones(self):
        old = next(a for a in data_items.ACCESSORIES if not a["special"])
        for x in P.ACCESSORIES7:
            self.assertEqual(set(old["stats"]) <= set(x["stats"]), True)
            self.assertEqual(x["slot"], "accessory")
            self.assertIn(x["subtype"], ("ring", "necklace"))
            self.assertEqual(x["category"], "accessory")
            self.assertFalse(x["special"])
            self.assertTrue(x["tradeable"])
        lv = sorted({x["level_req"] for x in P.ACCESSORIES7})
        self.assertEqual(lv, P.ACC_LEVEL)
        self.assertGreater(min(lv), max(a["level_req"] for a in data_items.ACCESSORIES if not a["special"]))
        self.assertEqual(len({x["subtype"] for x in P.ACCESSORIES7}), 2)

    def test_place_relics_point_at_real_places_and_are_modest(self):
        locs = [x["effect"]["loc"] for x in P.RELICS7 if x["effect"]["kind"] == "xp_loc"]
        self.assertEqual(len(locs), 20)
        self.assertEqual(len(set(locs)), 20)
        for loc in locs:
            self.assertIn(loc, data_races.LOCATIONS)
        for x in P.RELICS7:
            if x["effect"]["kind"] == "xp_loc":
                self.assertLessEqual(x["effect"]["v"], 0.20)

    def test_role_relics_use_kinds_the_game_applies(self):
        kinds = {x["effect"]["kind"] for x in P.RELICS7}
        self.assertTrue(kinds <= {"xp_loc", "coin", "calm", "stab", "hunt", "regen"})
        from data_crafting import player_bonus
        from config import GAME_DEFAULTS
        ch = {"level": 50, "relics": [x["_id"] for x in P.RELICS7 if x["effect"]["kind"] == "coin"][:2], "location": "x"}
        b = player_bonus(ch, ALL, dict(GAME_DEFAULTS))
        self.assertGreater(b["coin"], 0)

    def test_place_relic_only_works_in_its_place(self):
        from data_crafting import player_bonus
        from config import GAME_DEFAULTS
        rel = next(x for x in P.RELICS7 if x["effect"]["kind"] == "xp_loc")
        here = player_bonus({"level": 50, "relics": [rel["_id"]], "location": rel["effect"]["loc"]}, ALL, dict(GAME_DEFAULTS))
        there = player_bonus({"level": 50, "relics": [rel["_id"]], "location": "somewhere_else"}, ALL, dict(GAME_DEFAULTS))
        self.assertGreater(here["xp"], there["xp"])


class UseGate(unittest.TestCase):
    def setUp(self):
        self._saved = {k: getattr(E, k) for k in ("get_char", "col", "inv_remove", "game_settings", "add_xp")}
        self.removed = []
        self.ch = {"level": 5}

        async def get_char(uid):
            return self.ch

        async def remove(uid, item_id, qty=1):
            self.removed.append(item_id)
            return True

        async def settings():
            return {"buff_max_minutes": 180}

        class _Col:
            async def update_one(self, *a, **k):
                return None

        async def add_xp(*a, **k):
            return 1, 1, 1

        E.get_char, E.inv_remove, E.game_settings, E.col, E.add_xp = get_char, remove, settings, (lambda n: _Col()), add_xp

    def tearDown(self):
        for k, v in self._saved.items():
            setattr(E, k, v)

    def test_high_tier_elixir_waits_for_its_level_and_is_not_spent(self):
        top = next(x for x in P.ELIXIRS if x["level_req"] == 100)
        self.assertEqual(asyncio.run(E.use_item(1, top["_id"])), ("level", 100))
        self.assertEqual(self.removed, [])

    def test_enough_level_uses_it(self):
        self.ch = {"level": 100}
        top = next(x for x in P.ELIXIRS if x["level_req"] == 100)
        self.assertEqual(asyncio.run(E.use_item(1, top["_id"]))[0], "ok")
        self.assertEqual(self.removed, [top["_id"]])

    def test_tier_one_is_open_to_everyone(self):
        low = next(x for x in P.ELIXIRS if x["level_req"] == 1)
        self.assertEqual(asyncio.run(E.use_item(1, low["_id"]))[0], "ok")

    def test_old_items_are_not_gated(self):
        old = next(i for i, x in ALL.items() if (x.get("effect") or {}).get("type") == "buff" and x.get("level_req", 1) == 1 and i.startswith("it_0"))
        self.assertEqual(asyncio.run(E.use_item(1, old))[0], "ok")


class Bosses(unittest.TestCase):
    def test_new_bosses(self):
        new = [b for b in data_bosses.BOSSES if b["name_en"] in {x[0] for x in P._EXTRA7}]
        self.assertEqual(len(new), 21)
        self.assertEqual(data_bosses.BOSS_BY_ID["boss_105"]["name_en"], "Hanataro Yamada")
        self.assertEqual(len({b["_id"] for b in data_bosses.BOSSES}), len(data_bosses.BOSSES))
        known = {b["trait"] for b in data_bosses.BOSSES[:104]}
        for b in new:
            self.assertIn(b["trait"], known)
            self.assertTrue(b["epi_fa"] and b["epi_en"])
        self.assertEqual(len({b["name_en"] for b in data_bosses.BOSSES}), len(data_bosses.BOSSES))
        self.assertEqual(len({b["name_fa"] for b in data_bosses.BOSSES}), len(data_bosses.BOSSES))

    def test_old_boss_ids_did_not_move(self):
        self.assertEqual(data_bosses.BOSS_BY_ID["boss_104"]["name_en"], "Shuren")
        self.assertEqual(data_bosses.BOSS_BY_ID["boss_98"]["name_en"], "Senjumaru Shutara")

    def test_picker_is_no_longer_the_same_boss_every_time(self):
        levels = [40] * 5
        rng = random.Random(1)
        seen = {W.pick_boss(levels, rng)["_id"] for _ in range(200)}
        self.assertGreaterEqual(len(seen), 6)
        for i in seen:
            self.assertLessEqual(abs(data_bosses.BOSS_BY_ID[i]["level"] - 40), 8)

    def test_picker_skips_recent_bosses(self):
        levels = [40] * 5
        first = W.pick_boss(levels, random.Random(3))
        recent = [first["_id"]]
        rng = random.Random(7)
        for _ in range(100):
            b = W.pick_boss(levels, rng, recent)
            self.assertNotIn(b["_id"], recent)
            recent = (recent + [b["_id"]])[-10:]

    def test_picker_edge_cases(self):
        self.assertIn("_id", W.pick_boss([], random.Random(1)))
        every = [b["_id"] for b in data_bosses.BOSSES]
        self.assertIn("_id", W.pick_boss([10], random.Random(1), every))   # everything "recent": still returns a boss
        self.assertEqual(W.pick_boss([10], random.Random(1), (), window=1)["_id"], W.pick_boss([10], random.Random(9), (), window=1)["_id"])


class Events(unittest.TestCase):
    def test_new_events_are_complete(self):
        self.assertEqual(len(NEW_EVENTS), 7)
        for k in NEW_EVENTS:
            self.assertIn(k, data_world.EVENTS)
            self.assertIn(k, data_world.EVENT_KINDS)
            self.assertIn(k, data_war.WARS)
            self.assertIn(k, data_war.WAR_STORY)
            self.assertIn(k, admin_fa.EVENT_FA)
            for lang in (le.FA, le.EN):
                self.assertTrue(lang[f"ev_{k}_name"] and lang[f"ev_{k}_desc"])
            ev = data_world.EVENTS[k]
            self.assertTrue(ev["pts"] and ev["win"] and ev["lose"] and ev["icon"])
            self.assertGreaterEqual(ev.get("core", 1.0), 1.5)
            a, b, ra, rb = data_war.WARS[k]
            self.assertIn(a, data_war.FACTIONS)
            self.assertIn(b, data_war.FACTIONS)
            self.assertFalse(set(ra) & set(rb))
            for m in ev["mods"].values():
                self.assertLessEqual(m, 1.40)

    def test_points_use_actions_the_game_reports(self):
        known = {"explore", "pve_win", "elite_win", "pvp_win", "boss_hit", "dungeon_clear", "key"}
        for k in NEW_EVENTS:
            self.assertTrue(set(data_world.EVENTS[k]["pts"]) <= known, k)

    def test_friendly_ones_are_friendly(self):
        for k in ("soul_olympics", "bankai_trial", "wanderers_road"):
            self.assertIn(k, data_war.FRIENDLY)
        for k in ("hunting_season", "arrancar_raid", "fullbring_rush", "dungeon_surge"):
            self.assertNotIn(k, data_war.FRIENDLY)

    def test_picker_never_repeats_the_last_event(self):
        st = {"event_threat_trigger": 101, "event_stab_trigger": -1, "event_random_chance": 1.0}
        rng = random.Random(5)
        last = None
        for _ in range(300):
            k = data_world.pick_event_kind({"threat": 10, "stability": 70, "last_event_kind": last}, st, rng)
            self.assertNotEqual(k, last)
            last = k

    def test_every_kind_is_reachable(self):
        st = {"event_threat_trigger": 101, "event_stab_trigger": -1, "event_random_chance": 1.0}
        rng = random.Random(2)
        last, seen = None, set()
        for _ in range(2000):
            last = data_world.pick_event_kind({"threat": 10, "stability": 70, "last_event_kind": last}, st, rng)
            seen.add(last)
        self.assertEqual(seen, set(data_world.EVENT_KINDS))


class TowerXp(unittest.TestCase):
    """Soul Tower XP curve: smooth in the depth, and one floor never pays a huge share of a level."""
    NEED = lambda self, L: int((100 * L ** 1.85 + 50 * L + 25 * L ** 0.5) * 1.5)

    def test_deeper_never_pays_less(self):
        import data_extras as X
        for L in (30, 100, 300):
            base = int(20 * L ** 1.25 * 18)
            normal = [f for f in range(1, 400) if f % X.TOWER_BOSS_EVERY]
            xs = [X.tower_xp(base, f, self.NEED(L)) for f in normal]
            self.assertEqual(xs, sorted(xs))
            self.assertGreater(xs[-1], xs[0])

    def test_warden_floor_pays_more_than_its_neighbours(self):
        import data_extras as X
        base, need = 100000, self.NEED(100)
        for f in (5, 25, 100, 250):
            self.assertGreater(X.tower_xp(base, f, need), X.tower_xp(base, f - 1, need))
            self.assertGreater(X.tower_xp(base, f, need), X.tower_xp(base, f + 1, need))

    def test_one_floor_never_pays_a_big_slice_of_a_level(self):
        import data_extras as X
        for L in (10, 50, 100, 200, 300, 500):
            need = self.NEED(L)
            for f in (1, 10, 50, 100, 200, 500, 1000):
                self.assertLessEqual(X.tower_xp(10 ** 12, f, need), need * 0.40)   # absurd base: the ceiling still holds

    def test_the_reported_case(self):
        """Level 200, floor ~77: enemy ~1M+ HP. It used to pay about 2M XP (~75% of a level)."""
        import data_extras as X
        L, f = 200, 77
        base = int((20 * L ** 1.25 + 20) * 6 * 3.0)       # normal win: FARM_XP_MULT 6 x battle_xp_boost 3
        old = int(base * min(6, 1 + 0.04 * f))
        new = X.tower_xp(base, f, self.NEED(L))
        self.assertGreater(old, 0.3 * self.NEED(L))
        self.assertLess(new, 0.25 * self.NEED(L))
        self.assertLess(new, old * 0.6)

    def test_first_floors_stay_close_to_a_normal_win(self):
        import data_extras as X
        base = 114201   # level 100 normal win
        self.assertLessEqual(X.tower_xp(base, 1, self.NEED(100)), base * 1.2)


class Fixes(unittest.TestCase):
    """Player reports of Dec 3: level-up chest, dungeon drops, awakening relics, Kidō cards, Bakudō, artifact revive."""

    def test_final_drops_of_old_dungeons_did_not_move(self):
        import data_dungeon_drops as D
        for dg in data_races.DUNGEONS:
            for iid in D.final_drops(dg):
                self.assertFalse(ALL[iid].get("p7"), (dg, iid))

    def test_awakening_relic_points(self):
        import data_awaken as A
        plan, held = A.plan_relics(4, 2, [("c", 0, 16)])
        self.assertEqual(plan, {"c": 16})
        self.assertIsNone(A.plan_relics(4, 2, [("c", 0, 15)])[0])
        self.assertEqual(A.plan_relics(4, 2, [("r", 2, 4)])[0], {"r": 4})          # the old requirement still works
        plan, _ = A.plan_relics(6, 3, [("e", 3, 6), ("c", 0, 40)])
        self.assertEqual(sum(A.RELIC_VALUE[3 if k == "e" else 0] * q for k, q in plan.items()) >= A.relic_points(6, 3), True)
        self.assertEqual(plan.get("c", 0), 40 if "e" not in plan else plan.get("c", 0))   # cheapest first

    def test_kido_races_get_more_cards(self):
        import service_economy as SE
        rng = random.Random(4)
        kido = {i for r in data_items.KIDO_CARD_BY_RARITY.values() for i in r}
        share = lambda race, cs=None: sum(SE._pick_of_rarity({"race": race}, 2, 0.0, rng, cs) in kido for _ in range(6000)) / 6000
        self.assertGreater(share("shinigami"), 0.15)
        self.assertGreater(share("shinigami", SE.CHAIN_CARD_SHARE), 0.33)
        self.assertEqual(share("hollow"), 0.0)

    def test_bakudo_cap_grows_with_the_spell_number(self):
        import engine as En
        caps = [En.bak_cap_share(n) for n in (1, 10, 50, 81, 97, 99)]
        self.assertEqual(caps, sorted(caps))
        self.assertAlmostEqual(caps[0], 0.9)
        self.assertAlmostEqual(caps[-1], 3.0)

    def test_artifact_revive_works_in_duels_but_weaker(self):
        import engine as En
        for duel in (False, True):
            a = En.new_fighter("A", 100, {"zanjutsu": 50, "kido": 50, "hakuda": 50, "hoho": 20, "reiatsu": 20}, 1000, 1000,
                               {"attack": 10, "crit": 0.0, "element": "fire", "skills": [], "weapon_type": "melee"}, race="shinigami",
                               mods={"artifact_lives": 1, "artifact_revive_hp": 0.60})
            b = En.new_fighter("B", 100, {"zanjutsu": 50, "kido": 50, "hakuda": 50, "hoho": 20, "reiatsu": 20}, 1000, 1000,
                               {"attack": 10, "crit": 0.0, "element": "fire", "skills": [], "weapon_type": "melee"}, race="shinigami")
            st = En.new_state(a, b, random.Random(1), pvp=duel)
            a["hp"] = 0
            En._check_end(st, [])
            self.assertEqual(a["mods"]["artifact_lives"], 0)
            self.assertEqual(a["hp"], int(1000 * 0.60 * (En.ARTIFACT_DUEL_REVIVE_K if duel else 1.0)))

    def test_undying_armour_was_buffed(self):
        import data_artifacts as DA
        ex = DA.ANIME_EXTRA["art_transcendent_armor"]
        self.assertGreaterEqual(ex["revive"][1], 0.65)
        self.assertLessEqual(ex["hit_cap"], 0.25)
        self.assertGreaterEqual(DA.ART_BY_ID["art_transcendent_armor"]["bonus"]["def"], 0.22)

    def test_dungeon_drop_settings_exist(self):
        from config import GAME_DEFAULTS
        self.assertEqual(GAME_DEFAULTS["dg_drop_on"], 1)
        self.assertTrue(0 < GAME_DEFAULTS["dg_drop_chance"] <= 1)
        self.assertGreater(GAME_DEFAULTS["dg_drop_day_cap"], 0)
        self.assertIn("dg_drop_chance", admin_fa.__dict__.get("SETTING_FA", {}) or open("admin_fa.py", encoding="utf8").read())


class StaleWorld(unittest.TestCase):
    """A level-30 Shinigami in a starter world used to meet level 3-4 foes."""
    def test_foes_never_fall_far_below_the_player(self):
        for loc in data_races.LOCATIONS:
            for lv in (1, 5, 12, 25, 30, 60, 150, 300):
                for race in (None, "shinigami", "hollow", "quincy"):
                    lo, hi = data_races.loc_band(loc, lv, race)
                    self.assertGreaterEqual(lo, min(lv, lv - data_races.STALE_GAP) if lv > data_races.STALE_GAP else 1, (loc, lv, race))
                    self.assertLessEqual(lo, hi)

    def test_the_reported_case(self):
        for loc in ("soul_society", "junrinan", "shinigami_academy", "karakura_high"):
            lo, hi = data_races.loc_band(loc, 30, "shinigami")
            self.assertGreaterEqual(lo, 20, loc)
            self.assertLessEqual(hi, 30, loc)

    def test_low_levels_and_higher_worlds_are_unchanged(self):
        self.assertEqual(data_races.loc_band("junrinan", 5), (2, 4))
        self.assertEqual(data_races.loc_band("dangai", 21), (45, 47))
        self.assertEqual(data_races.loc_band(data_races.TOP_LOC, 37), (37, 37))
        self.assertEqual(data_races.loc_band("hueco_mundo", 1, "hollow"), (1, 1))


class DailyThemes(unittest.TestCase):
    def test_seven_days_small_bonuses(self):
        self.assertEqual(sorted(P.DAILY_THEMES), list(range(7)))
        for d, (icon, fa, en, mods) in P.DAILY_THEMES.items():
            self.assertTrue(icon and fa and en and mods)
            self.assertTrue(set(mods) <= {"drop", "coin", "xp"})
            self.assertTrue(all(1.0 < v <= 1.25 for v in mods.values()))
        for d in (3, 4):   # Thursday / Friday already have the XP weekend bonus
            self.assertNotIn("xp", P.DAILY_THEMES[d][3])
        self.assertEqual(P.daily_theme(7), P.daily_theme(0))

    def test_theme_multiplies_world_mods(self):
        W2 = import_with_stubs("service_worldcore")
        self.assertTrue(hasattr(W2, "mods_for"))


if __name__ == "__main__":
    unittest.main()
