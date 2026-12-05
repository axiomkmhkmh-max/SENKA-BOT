import _testenv  # noqa: F401  (stubs missing aiogram/motor/pymongo)
"""Big update pack 1: Schrift letters, Gintō Vial, Segunda Etapa, Reiatsu Clash (new ability types)."""
import _isolate  # noqa: E402

setUpModule, tearDownModule = _isolate.set_up, _isolate.tear_down

import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import data_abilities as AB
import engine as E
from data_abilities_pack1 import EXTRA_TYPES

NEW_IDS = {(fam, t["id"]) for fam, lst in EXTRA_TYPES.items() for t in lst}


def _f(name, race, ab=None, level=40, ai=False):
    st = {"zanjutsu": 60, "kido": 40, "hakuda": 50, "hoho": 50, "reiatsu": 60}
    f = E.new_fighter(name, level, st, 6000, 1000, None, race=race, ai=ai)
    if ab is not None:
        f["ab"], f["abx"] = ab, {}
    return f


def _slot(race, fam):
    return AB.fam_slots(race, fam)[0]


class Data(unittest.TestCase):
    def test_types_are_registered_once(self):
        for fam, tid in NEW_IDS:
            ids = [t["id"] for t in AB.FAMILIES[fam]["types"]]
            self.assertEqual(ids.count(tid), 1, (fam, tid))
            self.assertIn(tid, AB.FAMILIES[fam]["by"])

    def test_type_ids_unique_inside_each_family(self):
        for fam, F in AB.FAMILIES.items():
            ids = [t["id"] for t in F["types"]]
            self.assertEqual(len(ids), len(set(ids)), fam)

    def test_old_types_keep_their_place(self):
        # the new types come last: the first types of each family are the old ones, in the old order
        self.assertEqual(AB.FAMILIES["arrow"]["types"][0]["id"], "licht_regen")
        self.assertEqual(AB.FAMILIES["hierro"]["types"][0]["id"], "hierro")
        self.assertEqual(AB.FAMILIES["ginto"]["types"][0]["id"], "gritz")
        self.assertEqual(AB.FAMILIES["shunpo"]["types"][0]["id"], "shunpo")
        self.assertEqual(len(AB.FAMILIES["cero"]["types"]), 20)  # an old test pins this family: untouched

    def test_names_and_gates(self):
        for fam, tid in NEW_IDS:
            t = AB.FAMILIES[fam]["by"][tid]
            self.assertTrue(t["fa"] and t["en"] and all(t["src"]))
            self.assertIn(t["rar"], range(6))
            self.assertTrue(0 < t["cost"] <= 0.25)
            self.assertTrue(t["cd"] is None or 1 <= t["cd"] <= 8)
            self.assertTrue(t["gate"] is None or t["gate"] in AB.GATES, tid)

    def test_cards_exist_and_are_race_locked(self):
        from data_items import ALL
        for fam, tid in NEW_IDS:
            cid = AB.card_id(fam, tid)
            self.assertIn(cid, ALL)
            card = ALL[cid]
            self.assertEqual(card["effect"]["fam"], fam)
            self.assertEqual(card["effect"]["tid"], tid)
            self.assertEqual(sorted(card["races"]), sorted(AB.races_of_family(fam)))
        schrift = [AB.card_id(f, t) for f, t in NEW_IDS if t.startswith("sch_")]
        self.assertEqual(len(schrift), 9)
        for cid in schrift:
            self.assertEqual(ALL[cid]["races"], ["quincy"])  # only Quincy can learn a Schrift
        self.assertEqual(ALL[AB.card_id("hierro", "segunda_rend")]["races"], ["arrancar"])

    def test_no_item_id_collision(self):
        from data_items import ALL
        ids = [AB.card_id(f, t["id"]) for f, F in AB.FAMILIES.items() for t in F["types"]]
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids:
            self.assertIn(i, ALL)

    def test_drops_reach_the_right_race(self):
        from data_items import race_cards
        pool = set()
        for rar in AB.RARITIES:
            pool.update(race_cards("quincy", rar))
        self.assertIn(AB.card_id("ginto", "sch_miracle"), pool)
        other = set()
        for rar in AB.RARITIES:
            other.update(race_cards("shinigami", rar))
        self.assertNotIn(AB.card_id("ginto", "sch_miracle"), other)


class Fights(unittest.TestCase):
    def _run(self, race, fam, tid, lv=10, setup=None, turns=3):
        act = _slot(race, fam)
        a = _f("A", race, ab={act: {"fam": fam, "tid": tid, "lv": lv}}, ai=True)
        a["x"]["sk"], a["form"]["on"] = 1, 2
        a["x"]["buff_t"], a["x"]["art"] = 3, 1
        b = _f("B", "human", ai=True)
        rng = random.Random(7)
        st = E.new_state(a, b, rng)
        st["cur"], st["awaiting"] = "a", True
        if setup:
            setup(st, a, b)
        return st, a, b, act, rng

    def test_every_new_type_fires(self):
        for fam, tid in sorted(NEW_IDS):
            race = AB.races_of_family(fam)[0]
            if fam == "hierro":
                race = "arrancar"
            st, a, b, act, rng = self._run(race, fam, tid)
            a["hp"] = 2000
            fired = False
            for _ in range(3):
                if st["done"]:
                    break
                if E.can(a, act):
                    ev = []
                    E._ab_run(st, "a", act, rng, ev)
                    fired = fired or any(e["k"] in ("ab", "ab_charge") for e in ev)
                E.start_turn(st, rng)
            self.assertTrue(fired, (fam, tid))
            self.assertTrue(AB.describe(AB.FAMILIES[fam]["by"][tid], 5, "fa", race))
            self.assertTrue(AB.describe(AB.FAMILIES[fam]["by"][tid], 5, "en", race))

    def test_segunda_needs_resurreccion(self):
        for tid in ("segunda_armor", "segunda_rend"):
            act = _slot("arrancar", "hierro")
            a = _f("A", "arrancar", ab={act: {"fam": "hierro", "tid": tid, "lv": 5}})
            b = _f("B", "human")
            st = E.new_state(a, b, random.Random(1))
            st["cur"], st["awaiting"] = "a", True
            self.assertFalse(E.can(a, act), tid)   # no release: closed
            a["form"]["on"] = 1
            self.assertTrue(E.can(a, act), tid)    # released: open

    def test_segunda_closed_for_other_races(self):
        for race in AB.RACE_SLOTS:
            if race == "arrancar":
                continue
            self.assertNotIn("hierro", [f for _a, f, _i in AB.slots_of(race)])

    def test_vial_gives_more_reiatsu_than_it_costs(self):
        t = AB.FAMILIES["ginto"]["by"]["ginto_vial"]
        self.assertGreater(t["spec"]["re"], t["cost"])
        st, a, b, act, rng = self._run("quincy", "ginto", "ginto_vial", lv=1)
        a["re"] = 300
        E._ab_run(st, "a", act, rng, [])
        self.assertGreater(a["re"], 300 - int(a["max_re"] * t["cost"]))

    def test_miracle_is_once_per_fight(self):
        st, a, b, act, rng = self._run("quincy", "ginto", "sch_miracle", lv=1)
        a["hp"] = 1500
        self.assertTrue(E.can(a, act))
        E._ab_run(st, "a", act, rng, [])
        self.assertGreater(a["hp"], 1500)
        a["x"]["acd"] = {}
        a["re"] = a["max_re"]
        self.assertFalse(E.can(a, act))

    def test_clash_takes_the_foes_reiatsu(self):
        st, a, b, act, rng = self._run("shinigami", "shunpo", "reiatsu_clash", lv=1)
        b["re"] = b["max_re"]
        before = b["re"]
        E._ab_run(st, "a", act, rng, [])
        self.assertLess(b["re"], before)

    def test_schrift_never_runs_for_other_races(self):
        for fam, tid in NEW_IDS:
            if tid.startswith("sch_"):
                self.assertEqual(AB.races_of_family(fam), ["quincy"])


if __name__ == "__main__":
    unittest.main()
