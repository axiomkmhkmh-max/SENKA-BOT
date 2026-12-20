"""Kidō the Bleach way (data_kido + engine): pick the spell, the incantation, each spell's own effect, cooldowns.
No MongoDB needed. Run: python -m unittest test_kido_system -v"""
import copy
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_kido as KD  # noqa: E402
import engine as E  # noqa: E402

STATS = {"zanjutsu": 10, "kido": 40, "hakuda": 10, "hoho": 10, "reiatsu": 10}
HADO = [1, 4, 31, 63, 88, 90, 96]
BAK = [1, 61, 63, 81]


def battle(armor_b=0, boss=False):
    a = E.new_fighter("A", 100, dict(STATS), 5000, 9000, None, race="shinigami", kido={"had": list(HADO), "bak": list(BAK)})
    b = E.new_fighter("B", 100, dict(STATS), 10 ** 6, 5000, None, armor=armor_b, race="human")
    if boss:
        b["foe"] = "boss"
    st = E.new_state(a, b, random.Random(1))
    st["cur"] = "a"
    return st


def cast(st, action, seed=7):
    st["cur"] = "a"
    st["awaiting"] = True
    return E.do_action(st, action, random.Random(seed))


class PickAndChant(unittest.TestCase):
    def test_picked_spell_is_the_one_cast(self):
        st = battle()
        ev = cast(st, "kd:31")
        hit = [e for e in ev if e.get("num")][0]
        self.assertEqual((hit["num"], hit["spell"]), (31, "Shakkahō"))
        self.assertTrue(E.has_fx(st["b"], "burn"))          # Shakkahō burns

    def test_without_a_pick_the_best_castable_is_used(self):
        st = battle()
        self.assertEqual(E.best_kido(st["a"], "had"), 96)    # 88 / 90 / 96 are all cast bare now; the top spell wins
        self.assertEqual(E.best_kido(st["a"], "bak"), 81)

    def test_unknown_or_bad_pick_is_a_plain_attack(self):
        st = battle()
        ev = cast(st, "kd:7")                                # not learned
        self.assertFalse([e for e in ev if e.get("num")])
        self.assertFalse(E.has_fx(st["b"], "burn"))
        self.assertFalse([e for e in cast(battle(), "kd:abc") if e.get("num")])

    def test_high_spells_cast_bare_or_chanted(self):
        st = battle()
        self.assertTrue(E.kido_castable(st["a"], "had", 90))   # 90 is cast bare
        self.assertTrue(E.kido_castable(st["a"], "had", 96))   # and so is 96 now
        bare = [e for e in cast(battle(), "kd:96") if e.get("num")][0]
        self.assertEqual(bare["num"], 96)
        self.assertFalse(bare["chant"])
        self.assertTrue(bare["short"])                         # bare = weaker
        cast(st, "ch")
        self.assertTrue(E.kido_castable(st["a"], "had", 96))
        ev = cast(st, "kd:96")
        hit = [e for e in ev if e.get("num")][0]
        self.assertEqual(hit["num"], 96)
        self.assertTrue(hit["chant"])
        self.assertTrue(E.has_fx(st["b"], "burn"))           # Ittō Kasō burns
        self.assertEqual(E._x(st["a"])["chant"], 0)          # the incantation is spent

    def test_unchanted_high_spell_hits_weaker(self):
        a, b = battle(), battle()
        cast(b, "ch")                                        # same spell with the incantation: stronger
        weak = [e for e in cast(a, "kd:63") if e.get("num")][0]
        strong = [e for e in cast(b, "kd:63") if e.get("num")][0]
        self.assertTrue(weak["short"])
        self.assertFalse(strong["short"])
        self.assertLess(weak["n"], strong["n"])

    def test_low_spells_do_not_lose_power_without_the_chant(self):
        self.assertEqual(KD.unchanted_mult(31), 1.0)
        self.assertLess(KD.unchanted_mult(60), 1.0)
        self.assertFalse(KD.needs_chant(91) or KD.needs_chant(99) or KD.needs_chant(99, "bak"))  # nothing needs the chant any more


class Cooldowns(unittest.TestCase):
    def test_hado_cooldown_grows_with_the_number_and_bakudo_has_none(self):
        self.assertEqual([KD.spell_cd(n) for n in (1, 39, 40, 69, 70, 89, 90, 99)], [2, 2, 5, 5, 7, 7, 10, 10])
        self.assertEqual({KD.spell_cd(n, "bak") for n in range(1, 100)}, {0})
        st = battle()
        cast(st, "kd:63")
        self.assertFalse(E.kido_castable(st["a"], "had", 63))   # cooling down
        self.assertTrue(E.kido_castable(st["a"], "had", 31))    # another spell is still free
        self.assertEqual(E.kido_cooling(st["a"])[0][:2], ("had", 63))

    def test_old_saved_fighter_without_kcd_still_works(self):
        st = battle()
        x = E._x(st["a"])
        x.pop("kcd", None)
        x.pop("pick", None)
        self.assertTrue(E.kido_castable(st["a"], "had", 31))
        cast(st, "kd:31")


class SpellEffects(unittest.TestCase):
    def test_byakurai_pierces_armour(self):
        hits = {}
        for pierce in (0.5, 0.0):
            saved = KD.HADO[4]
            KD.HADO[4] = {"pierce": pierce}
            try:
                st = battle(armor_b=400)
                hits[pierce] = [e for e in cast(st, "kd:4") if e.get("num")][0]["n"]
            finally:
                KD.HADO[4] = saved
        self.assertGreater(hits[0.5], hits[0.0])

    def test_daichi_tenyo_roots_and_tenran_pushes(self):
        # Daichi Tenyō has a 55% root chance; test its probability over many seeds
        # instead of assuming one arbitrary random stream must land the effect.
        rooted = None
        landed = 0
        for seed in range(200):
            candidate = battle()
            candidate["a"]["kido"]["had"] = [57]
            cast(candidate, "kd:57", seed=seed)
            if E.bhas(candidate["b"], "root"):
                landed += 1
                if rooted is None:
                    rooted = candidate
        self.assertIsNotNone(rooted)
        self.assertAlmostEqual(landed / 200, 0.55, delta=0.12)
        rooted["cur"] = "b"
        rooted["awaiting"] = True
        old_dist = rooted["dist"]
        blocked = E.do_action(rooted, "mvs", random.Random(2))
        self.assertEqual(rooted["dist"], old_dist)
        self.assertTrue(any(event.get("fx") == "root" for event in blocked))

        pushed = battle()
        pushed["a"]["kido"]["had"] = [58]
        pushed["dist"] = 1
        cast(pushed, "kd:58")
        self.assertEqual(pushed["dist"], 3)

    def test_sekienton_creates_distance_and_kyokko_evades(self):
        smoke = battle()
        smoke["a"]["kido"]["bak"] = [21]
        smoke["dist"] = 1
        cast(smoke, "bk:21")
        self.assertEqual(smoke["dist"], 3)

        hidden = battle()
        hidden["a"]["kido"]["bak"] = [26]
        cast(hidden, "bk:26")
        self.assertEqual(E._x(hidden["a"])["ev"]["n"], 1)
        self.assertTrue(E._x(hidden["a"])["ev"]["all"])

    def test_gochutekkan_applies_control(self):
        pillars = battle()
        pillars["a"]["kido"]["bak"] = [75]
        cast(pillars, "bk:75", seed=1)
        self.assertTrue(E.has_fx(pillars["b"], "skip"))

    def test_rikujokoro_always_binds_sai_often(self):
        st = battle()
        cast(st, "bk:61")
        self.assertTrue(E.has_fx(st["b"], "skip"))
        bound = 0
        for seed in range(200):
            s2 = battle()
            cast(s2, "bk:1", seed)
            bound += E.has_fx(s2["b"], "skip")
        self.assertAlmostEqual(bound / 200, 0.55, delta=0.12)

    def test_sajo_sabaku_binds_two_turns_but_a_boss_only_one(self):
        st = battle()
        cast(st, "bk:63")
        self.assertEqual([x["t"] for x in st["b"]["fx"] if x["k"] == "skip"], [2])
        for seed in range(40):
            s2 = battle(boss=True)
            cast(s2, "bk:63", seed)
            self.assertTrue(all(x["t"] <= 1 for x in s2["b"]["fx"] if x["k"] == "skip"))

    def test_walls_shield_more_and_never_bind(self):
        sai, danku = battle(), battle()
        cast(sai, "bk:1")
        cast(danku, "bk:81")
        self.assertGreater(danku["a"]["shield"], sai["a"]["shield"])
        self.assertFalse(E.has_fx(danku["b"], "skip"))

    def test_sho_is_cheap(self):
        # cost tiers: 1-39 = 2%, 40-69 = 3.5%, 70-90 = 5%, 91+ = 8% of max reiatsu
        for br in ("had", "bak"):
            for n, c in ((1, 20), (31, 20), (61, 35), (89, 50), (90, 50)):
                self.assertEqual(KD.cost(br, n, 1000), c)
            for n in (91, 95, 99):
                self.assertEqual(KD.cost(br, n, 1000), 80)

    def test_cost_is_a_share_of_max_reiatsu_and_no_level_gate(self):
        for lvl, mx in ((1, 200), (59, 1000)):
            st = battle()
            f = st["a"]; f["level"] = lvl; f["max_re"] = mx; f["re"] = mx
            f["kido"] = {"had": list(range(1, 100)), "bak": list(range(1, 100))}
            f["x"] = {"chant": 0}
            self.assertEqual(E.kido_list(f, "had")[0], 99)
            self.assertEqual(E.kido_list(f, "bak")[0], 99)

    def test_spell_without_enough_reiatsu_is_not_castable(self):
        st = battle()
        st["a"]["kido"]["had"] = [1, 31, 91]
        st["a"]["re"] = KD.cost("had", 91, st["a"]["max_re"]) - 1
        st["a"]["x"] = {"chant": 1}
        self.assertFalse(E.kido_castable(st["a"], "had", 91))
        self.assertTrue(E.kido_castable(st["a"], "had", 31))

    def test_unlisted_spells_keep_the_old_behaviour(self):
        p = KD.bakudo_params(23)
        self.assertEqual((p["shield"], p["turns"]), (1.0, 1))
        self.assertAlmostEqual(p["bind"], min(0.6, 0.10 + 0.05 * 23))
        self.assertEqual(KD.hado_params(23), {"mult": 1.0, "pierce": 0.0, "burn": False, "weaken": False, "stun": 0.0, "fx": None, "fx_turns": 1, "fx_p": 1.0, "push": 0, "cost_k": 1.0})

    def test_every_named_spell_is_in_the_name_table(self):
        from data_misc import KIDO_NAMES
        for n in KD.HADO:
            self.assertIn(("had", n), KIDO_NAMES, n)
        for n in KD.BAKUDO:
            self.assertIn(("bak", n), KIDO_NAMES, n)


class SpellMenu(unittest.TestCase):
    def test_menu_lists_every_castable_spell_highest_first(self):
        st = battle()
        menu = E.kido_menu(st["a"], "had")
        self.assertEqual([n for n, _ in menu], [96, 90, 88, 63, 31, 4, 1])
        self.assertEqual([n for n, _ in E.kido_menu(st["a"], "bak")], [81, 63, 61, 1])
        self.assertEqual(dict(menu)[31], KD.cost_pct("had", 31))

    def test_chant_locked_hint_and_chanted_menu(self):
        st = battle()
        self.assertFalse(E.kido_chant_locked(st["a"], "had"))   # nothing is locked behind the chant any more
        self.assertFalse(E.kido_chant_locked(st["a"], "bak"))
        cast(st, "ch")
        self.assertFalse(E.kido_chant_locked(st["a"], "had"))
        self.assertIn(96, [n for n, _ in E.kido_menu(st["a"], "had")])

    def test_picking_a_cheap_spell_does_not_cast_the_best(self):
        st = battle()
        ev = cast(st, "kd:1")
        self.assertEqual([e["num"] for e in ev if e.get("num")], [1])
        ev = cast(st, "bk:61")
        self.assertEqual([e["num"] for e in ev if e.get("num")], [61])

    def test_pick_is_forgotten_when_the_turn_only_closes_the_gap(self):
        st = battle()
        st["dist"] = 5
        cast(st, "kd:1")
        self.assertIsNone(E._x(st["a"])["pick"])


if __name__ == "__main__":
    unittest.main()


class TopTier(unittest.TestCase):
    """Nov 25: a 91-99 card is never worse than Kurohitsugi (90), bare or chanted."""
    def test_99_beats_90_bare_and_chanted(self):
        self.assertGreater(KD.hado_params(99)["mult"], KD.hado_params(90)["mult"])
        for n in range(91, 100):
            self.assertGreater(KD.hado_params(n)["mult"], KD.hado_params(90)["mult"], n)
            self.assertGreaterEqual(KD.hado_params(n + 1)["mult"] if n < 99 else 9, KD.hado_params(n)["mult"] - 1e-9)
        def dmg(n, chant):
            st = battle()
            st["a"]["kido"]["had"] = [n]
            if chant:
                cast(st, "ch")
            return [e for e in cast(st, f"kd:{n}") if e.get("num")][0]["n"]
        self.assertGreater(dmg(99, False), dmg(90, False))
        self.assertGreater(dmg(99, True), dmg(90, True))
        self.assertGreater(dmg(99, True), dmg(99, False))
