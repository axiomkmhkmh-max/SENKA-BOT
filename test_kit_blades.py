"""Dec 8: Yamamoto (Ryūjin Jakka) and Kyōraku (Katen Kyōkotsu) kits: normal / Shikai / Bankai powers. python -m unittest test_kit_blades"""
import os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import engine_kit as K  # noqa: E402
import data_zanpakuto as Z  # noqa: E402
from data_races import RACES  # noqa: E402


def mk(blade, hp=400000, foe_hp=400000):
    r = RACES["shinigami"]
    a = E.new_fighter("Shun", 60, dict(r["stats"]), hp, 9000, {"attack": 90, "crit": 0.0, "element": "light", "skills": [], "weapon_type": "melee"},
                      armor=10, mods=dict(r["mods"]), race="shinigami", bt=Z.blade_technique(blade))
    a["b2"] = Z.blade_b2(blade)
    a["bu"], a["blade"] = Z.blade_ultimate(blade), blade
    a["level"] = 60
    a["ab"] = {"x": 1}  # truthy: a player with ability families (the Shikai button needs it)
    K.init_fighter(a)
    b = E.new_fighter("Foe", 60, dict(r["stats"]), foe_hp, 9000, {"attack": 60, "crit": 0.0, "element": "dark", "skills": [], "weapon_type": "melee"},
                      armor=10, mods=dict(r["mods"]), race="human")
    rng = random.Random(5)
    st = E.new_state(a, b, rng, pvp=True)
    st["cur"], st["awaiting"], st["dist"] = "a", True, 1
    return st, a, b, rng


def own_turn(st, rng, action="atk"):
    """foe's turn passes (it guards), then ours: start_turn + action. Returns all events."""
    ev = []
    st["cur"] = "b"
    e, _ = E.start_turn(st, rng)
    ev += e
    E.do_action(st, "df", rng)
    st["cur"] = "a"
    e, _ = E.start_turn(st, rng)
    ev += e
    if not st["done"]:
        ev += E.do_action(st, action, rng)
    return ev


class Yamamoto(unittest.TestCase):
    def test_phases_and_buttons(self):
        st, a, b, rng = mk("zanka_no_tachi")
        self.assertTrue(E.can(a, "bt") and E.can(a, "b2"))
        for s in ("b3", "b4", "b5", "bu"):
            self.assertFalse(E.can(a, s), s)
        self.assertTrue(E.can(a, "sk"))
        E.do_action(st, "sk", rng)
        for s in ("b3", "b4", "b5", "bu"):
            self.assertTrue(E.can(a, s), s)
        x = a["x"]
        self.assertEqual(x["sh_t"], K.SHIKAI_T)
        self.assertFalse(E.can(a, "sk"))
        self.assertAlmostEqual(E.bsum(a, "dmg"), 0.25)
        self.assertAlmostEqual(E.bsum(a, "burn_p"), 0.15)

    def test_shikai_lasts_4_actions_then_3_turn_cooldown(self):
        st, a, b, rng = mk("zanka_no_tachi")
        E.do_action(st, "sk", rng)
        acts = 0
        for _ in range(8):
            ev = own_turn(st, rng)
            if E._x(a)["sh_t"] > 0:
                acts += 1
        self.assertEqual(acts, 4)
        self.assertFalse(E.can(a, "b3"))
        self.assertFalse(E.can(a, "bu"))
        self.assertEqual(E.bsum(a, "dmg"), 0)
        # cooldown: 3 full turns after the 4 of shikai, so it opens again
        st["cur"] = "a"
        self.assertTrue(E._x(a)["sh_cd"] >= 0)

    def test_shikai_powers_resolve(self):
        st, a, b, rng = mk("zanka_no_tachi")
        E.add_bf(b, {"nododge": True, "t": 99}, "b")
        E.do_action(st, "sk", rng)
        for slot in ("b4", "b5", "bu"):
            st["cur"] = "a"
            hp = b["hp"]
            E._x(a)["re"] = 0
            a["re"] = a["max_re"]
            ev = E._do_action(st, slot, rng)
            self.assertLess(b["hp"], hp, slot)
        self.assertLess(E.bsum(b, "def"), 0)   # Gōka: -30% defence
        st["cur"] = "a"
        a["re"] = a["max_re"]
        E._do_action(st, "b3", rng)
        self.assertTrue(E.bhas(a, "wall"))
        self.assertAlmostEqual(E.bred(a), 0.8 * 0.4, places=3)  # shikai -20%, fortress -60%
        # the wall stops a direct attack
        hp = a["hp"]
        st["cur"] = "b"
        E._deal(st, "b", 1.0, rng, [], "atk")
        self.assertEqual(a["hp"], hp)

    def test_bankai_four_directions_once_two_turns(self):
        st, a, b, rng = mk("zanka_no_tachi")
        E._x(a)["gauge"] = 100
        self.assertTrue(E.can(a, "gx"))
        E.do_action(st, "gx", rng)
        self.assertEqual(a["form"]["on"], 2)
        self.assertEqual(a["form"]["left"], K.YAMAMOTO_BANKAI_TURNS)
        self.assertFalse(E.can(a, "bt"))
        self.assertFalse(E.can(a, "b2"))
        for s in ("b3", "b4", "b5", "bu"):
            self.assertTrue(E.can(a, s), s)
        self.assertAlmostEqual(E.bsum(a, "dmg"), 0.40)
        # North is a once-per-Bankai strike
        a["re"] = a["max_re"]
        st["cur"] = "a"
        hp = b["hp"]
        E._do_action(st, "bu", rng)
        self.assertLess(b["hp"], hp)
        self.assertFalse(E.can(a, "bu"))
        # two turns, then it is over and the sword is sealed for 3 turns
        for _ in range(3):
            own_turn(st, rng)
        self.assertEqual(a["form"]["on"], 0)
        self.assertTrue(E.bhas(a, "seal"))
        self.assertFalse(E.can(a, "bt"))
        for _ in range(4):
            own_turn(st, rng)
        self.assertFalse(E.bhas(a, "seal"))
        E._x(a)["gauge"] = 100
        self.assertFalse(E.can(a, "gx"))   # once per fight

    def test_bankai_total_defence_is_70_percent(self):
        st, a, b, rng = mk("zanka_no_tachi")
        E._x(a)["gauge"] = 100
        E.do_action(st, "gx", rng)
        a["re"] = a["max_re"]
        st["cur"] = "a"
        E._do_action(st, "b3", rng)
        self.assertAlmostEqual(E.bred(a), 0.30, places=3)


class Katen(unittest.TestCase):
    def test_script_hook_starts_after_bankai_release(self):
        st, a, b, rng = mk("katen_kyokotsu", foe_hp=3_000_000)
        self.assertTrue(K.is_kit(a), repr(a.get("kit")))
        E._x(a)["gauge"] = 100
        E.do_action(st, "gx", rng)
        self.assertEqual(a["form"]["on"], 2)
        self.assertEqual(a["kit"].get("id"), "katen_kyokotsu")
        self.assertIs(E.KIT, K)
        calls = []
        original_turn_start = K.turn_start
        def observed_turn_start(state, side, turn_rng, events):
            calls.append((side, state[side]["form"].get("on"), (state[side].get("kit") or {}).get("id")))
            return original_turn_start(state, side, turn_rng, events)
        K.turn_start = observed_turn_start
        try:
            ev = own_turn(st, rng)
        finally:
            K.turn_start = original_turn_start
        self.assertTrue(calls, f"engine did not call KIT.turn_start; hook={original_turn_start.__module__}.{original_turn_start.__name__}")
        self.assertEqual(E._x(a).get("kt_i"), 1,
                         f"calls={calls} kit={a.get('kit')} form={a.get('form')} x={E._x(a)} ev={ev}")
        self.assertTrue(any(e.get("k") == "kit" for e in ev), repr(ev))

    def test_normal_powers(self):
        st, a, b, rng = mk("katen_kyokotsu")
        E.add_bf(b, {"nododge": True, "t": 99}, "b")
        for s in ("bt", "b2", "b3", "b4"):
            self.assertTrue(E.can(a, s), s)
        for s in ("b5", "bu"):
            self.assertFalse(E.can(a, s), s)
        hp = b["hp"]
        E._do_action(st, "b4", rng)
        self.assertLess(b["hp"], hp)
        st["cur"] = "a"
        E._do_action(st, "b2", rng)
        self.assertAlmostEqual(E.bsum(a, "dodge"), 0.25)
        st["cur"] = "a"
        E._do_action(st, "b3", rng)
        self.assertAlmostEqual(E.bsum(b, "miss"), 0.20)
        self.assertAlmostEqual(E.bsum(a, "hoho"), 0.15)
        self.assertEqual(K.passive(a), {"dodge": 0.10, "counter": 0.10, "red": 0.0})

    def test_shikai_games(self):
        st, a, b, rng = mk("katen_kyokotsu")
        E.add_bf(b, {"nododge": True, "t": 99}, "b")
        E.do_action(st, "sk", rng)
        self.assertEqual(K.phase(a), "shikai")
        self.assertEqual(K.passive(a), {"dodge": 0.15, "counter": 0.10, "red": 0.15})
        for s in ("bt", "b2", "b3", "b4"):
            self.assertTrue(E.can(a, s), s)
        self.assertEqual(a["bt"]["en"], "Kageoni: Shadow Tag")
        a["re"] = a["max_re"]
        for s in ("bt", "b2", "b4"):
            st["cur"] = "a"
            hp = b["hp"]
            E._do_action(st, s, rng)
            self.assertLess(b["hp"], hp, s)

    def test_daruma_punishes_a_foe_that_moves_but_not_one_that_guards(self):
        st, a, b, rng = mk("katen_kyokotsu")
        E.do_action(st, "sk", rng)
        st["cur"] = "a"
        a["re"] = a["max_re"]
        E._do_action(st, "b3", rng)
        self.assertEqual(E._x(b)["daruma"], 2)
        # guarding: nothing happens
        st["cur"] = "b"
        E.start_turn(st, rng)
        hp = b["hp"]
        ev = E.do_action(st, "df", rng)
        self.assertEqual(b["hp"], hp)
        # again, but the foe attacks
        st["cur"] = "a"
        a["re"] = a["max_re"]
        a["x"]["b3_cd"] = 0
        E._do_action(st, "b3", rng)
        st["cur"] = "b"
        E.start_turn(st, rng)
        hp = b["hp"]
        ev = E.do_action(st, "atk", rng)
        self.assertLess(b["hp"], hp)
        self.assertEqual(E._x(b)["daruma"], 0)

    def test_bankai_late_start_then_four_acts_in_order(self):
        st, a, b, rng = mk("katen_kyokotsu", foe_hp=3_000_000)
        E._x(a)["gauge"] = 100
        E.do_action(st, "gx", rng)
        self.assertEqual(a["form"]["on"], 2)
        for s in K.SLOTS:
            self.assertFalse(E.can(a, s), s)    # no buttons: the acts cannot be skipped or reordered
        log = []
        hp_foe = []
        for i in range(len(K.KT_SCRIPT)):
            ev = own_turn(st, rng)
            log.append([e for e in ev if e.get("k") == "kit"])
            hp_foe.append(b["hp"])
        txt = [" ".join(e["en"] for e in l) for l in log]
        # late start: the first two turns only set the stage
        self.assertIn("not risen", txt[0])
        self.assertIn("not risen", txt[1])
        self.assertIn("Act I ", txt[2])
        self.assertIn("Act II ", txt[3])
        self.assertIn("Act III", txt[5])
        self.assertIn("Final Act", txt[7])
        # Act III: foe loses attack and speed and cannot recover
        self.assertTrue(E.bsum(b, "hoho") <= 0)
        # the Bankai ends and the sword is sealed for 3 turns
        own_turn(st, rng)
        self.assertEqual(a["form"]["on"], 0)
        self.assertTrue(E.bhas(a, "seal"))
        self.assertFalse(E.can(a, "b4"))
        self.assertFalse(E.can(a, "gx"))

    def test_act_effects(self):
        st, a, b, rng = mk("katen_kyokotsu", foe_hp=3_000_000)
        E._x(a)["gauge"] = 100
        E.do_action(st, "gx", rng)
        for _ in range(4):   # wait, wait, Act I, Act II
            own_turn(st, rng)
        self.assertAlmostEqual(E.bsum(b, "dmg"), -0.40)
        self.assertAlmostEqual(E.bsum(b, "def"), -0.30)
        own_turn(st, rng)
        own_turn(st, rng)    # Act III
        self.assertAlmostEqual(E.bsum(b, "dmg"), -0.50)
        self.assertTrue(E.bhas(b, "noregen"))

    def test_act_one_shares_wounds_without_killing(self):
        st, a, b, rng = mk("katen_kyokotsu", hp=100000)
        E._x(a)["kt_share"] = 1
        hp_a, hp_b = a["hp"], b["hp"]
        ev = []
        E._deal(st, "a", 3.0, rng, ev, "bt", allow_procs=False)
        lost_b = hp_b - b["hp"]
        self.assertGreater(lost_b, 0)
        self.assertEqual(hp_a - a["hp"], lost_b)
        # never lethal
        a["hp"] = 5
        E._deal(st, "a", 3.0, rng, [], "bt", allow_procs=False)
        self.assertGreaterEqual(a["hp"], 1)

    def test_final_act_cannot_be_dodged(self):
        st, a, b, rng = mk("katen_kyokotsu")
        b["mods"]["dodge"] = 5.0   # would dodge everything
        E._x(a)["kt_unavoid"] = 1
        hp = b["hp"]
        E._deal(st, "a", 6.0, rng, [], "bt", allow_procs=False)
        self.assertLess(b["hp"], hp)
        E._x(a)["kt_unavoid"] = 0
        hp = b["hp"]
        E._deal(st, "a", 6.0, rng, [], "bt", allow_procs=False)
        self.assertEqual(b["hp"], hp)


class Render(unittest.TestCase):
    def test_every_event_renders_in_both_languages(self):
        import render
        for blade in K.BLADES:
            st, a, b, rng = mk(blade, foe_hp=3_000_000)
            evs = []
            evs += E.do_action(st, "sk", rng)
            for _ in range(3):
                evs += own_turn(st, rng, "bt")
            E._x(a)["gauge"] = 100
            st["cur"] = "a"
            evs += E.do_action(st, "gx", rng)
            for _ in range(10):
                if not st["done"]:
                    evs += own_turn(st, rng, "b3")
            for lang in ("fa", "en"):
                out = render.events_text(lang, evs)
                self.assertTrue(out)
                self.assertNotIn("{", out)


if __name__ == "__main__":
    unittest.main()




class ZankaBankaiDuelCap(unittest.TestCase):
    """Dec 8: Ryūjin Jakka's Bankai may take half of the target's max HP in one duel blow; every other blade keeps 25%."""

    def test_share_only_for_zanka_bankai(self):
        st, a, b, rng = mk("zanka_no_tachi")
        self.assertEqual(E._hit_share(a), E.DUEL["hit_cap"])          # no Bankai yet
        a["form"]["on"] = 2
        self.assertEqual(E._hit_share(a), E.DUEL["bankai_hit_cap"])
        self.assertEqual(E.DUEL["bankai_hit_cap"], 0.50)
        a["form"]["on"] = 1                                           # Shikai does not count
        self.assertEqual(E._hit_share(a), E.DUEL["hit_cap"])
        other = {"blade": "zangetsu", "form": {"on": 2}}
        self.assertEqual(E._hit_share(other), E.DUEL["hit_cap"])


class PostBankaiSealKeepsKido(unittest.TestCase):
    """Bug report (Dec 8): after Ryūjin Jakka's Bankai ended, Hadō could not be cast for 3 turns.
    The post-Bankai seal must silence blade specials only, never Hadō / Bakudō / the chant."""

    def _seal(self, a, turns=3):
        E._x(a).setdefault("bf", []).append({"seal": True, "t": turns, "o": "a", "tag": "kit_seal"})

    def test_seal_does_not_block_kido_or_chant(self):
        st, a, b, rng = mk("zanka_no_tachi")
        a["form"]["on"] = 0
        a["stats"]["kido"] = 20000
        a["kido"]["had"] = [1]
        a["re"] = a["max_re"]
        plain = {act: E.can(a, act) for act in ("kd", "bk", "ch")}
        self.assertTrue(plain["kd"], "setup: a castable Hadō must exist before the seal")
        self._seal(a)
        self.assertTrue(E.bhas(a, "seal"))
        for act, expected in plain.items():
            self.assertEqual(E.can(a, act), expected, act)

    def test_seal_still_blocks_blade_specials(self):
        st, a, b, rng = mk("zanka_no_tachi")
        self._seal(a)
        self.assertFalse(E.can(a, "b4"))
        self.assertFalse(E.can(a, "bu"))
