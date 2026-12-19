"""dec23_trial: the Bankai spirit trial. Pure helpers, the simulated fight and the two wrappers (no database, no Telegram)."""
import asyncio
import random
import unittest
from types import SimpleNamespace

import dec23_originals as O
import dec23_trial as P
import engine as E

W = {"attack": 100, "crit": 0.0, "element": "light", "skills": [], "weapon_type": "melee"}
IDS = ("kagutsuchi", "ikazuchi", "yomi_no_tsuki", "senka_shinku")


def fighter(name="A", rei=300, zan=300):
    return E.new_fighter(name, 100, {"zanjutsu": zan, "reiatsu": rei, "hakuda": 1, "hoho": 1, "kido": 1}, 1_000_000, 1500, W, race="shinigami")


def ctx(lang="fa"):
    return SimpleNamespace(uid=7, lang=lang)


class Dec23Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        O.install()  # register original blades before checking the complete roster

    def setUp(self):
        self.saved = (P.TRIAL_ALL_BLADES, P._load, P.trial_panel)

    def tearDown(self):
        P.TRIAL_ALL_BLADES, P._load, P.trial_panel = self.saved

    def test_every_registered_blade_requires_approval_by_default(self):
        import data_zanpakuto as Z
        self.assertTrue(P.TRIAL_ALL_BLADES)
        self.assertEqual(P.trial_blades(), set(Z.BLADE_STAGES))
        self.assertTrue(set(IDS).issubset(P.trial_blades()))
        self.assertIn("zangetsu", P.trial_blades())

    def test_original_only_mode_remains_available_as_a_safety_switch(self):
        P.TRIAL_ALL_BLADES = False
        self.assertEqual(P.trial_blades(), set(IDS))

    def test_trial_needed_truth_table(self):
        self.assertFalse(P.trial_needed({}))
        self.assertFalse(P.trial_needed(None))
        self.assertFalse(P.trial_needed({"blade_id": "zangetsu"}))                                  # no Shikai: spirit has not appeared yet
        self.assertTrue(P.trial_needed({"blade_id": "zangetsu", "shikai": True}))                  # every registered blade, not won
        self.assertTrue(P.trial_needed({"blade_id": "kagutsuchi", "shikai": True}))                # original blade, not won
        self.assertFalse(P.trial_needed({"blade_id": "kagutsuchi", "shikai": True, "trial": {"kagutsuchi": True}}))  # won: kept for good
        self.assertTrue(P.trial_needed({"blade_id": "kagutsuchi", "shikai": True, "trial": {"ikazuchi": True}}))   # the approval is per blade
        self.assertFalse(P.trial_needed({"blade_id": "kagutsuchi", "shikai": True, "bankai": True}))              # Bankai already open: never asked

    def test_trial_needed_follows_the_all_blades_knob(self):
        z = {"blade_id": "zangetsu", "shikai": True}
        self.assertTrue(P.trial_needed(z))
        P.TRIAL_ALL_BLADES = False
        self.assertFalse(P.trial_needed(z))
        P.TRIAL_ALL_BLADES = True
        self.assertTrue(P.trial_needed(z))
        self.assertFalse(P.trial_needed({**z, "bankai": True}))

    def test_spirit_is_stronger_than_the_player(self):
        s = fighter("S")
        hp0, dmg0 = s["max_hp"], float((s.get("mods") or {}).get("dmg", 1.0))
        P.spirit_boost(s)
        self.assertEqual(s["max_hp"], int(hp0 * P.TRIAL_SPIRIT_HP))
        self.assertEqual(s["hp"], s["max_hp"])
        self.assertAlmostEqual(s["mods"]["dmg"], dmg0 * P.TRIAL_SPIRIT_DMG)

    def test_knobs_make_the_spirit_harder_not_easier(self):
        self.assertGreaterEqual(P.TRIAL_SPIRIT_DMG, 1.0)
        self.assertGreaterEqual(P.TRIAL_SPIRIT_HP, 1.0)
        self.assertGreater(P.TRIAL_CD, 0)

    def test_duel_finishes_with_a_verdict(self):
        for seed in (1, 2, 3):
            me, sp = fighter("Me"), P.spirit_boost(fighter("Spirit"))
            win, turns = P.duel(me, sp, random.Random(seed), max_turns=300)
            self.assertIsInstance(win, bool)
            self.assertGreater(turns, 0)

    def test_release_gate_blocks_bankai_without_approval(self):
        calls = []

        async def orig(c, arg):
            calls.append(arg)
            return "released"

        async def load(uid):
            return {"user_id": uid}, {"blade_id": "kagutsuchi", "shikai": True}

        async def panel(c, arg):
            return SimpleNamespace(alert=None, text="trial panel")

        P._load, P.trial_panel = load, panel
        w = P._wrap_release(orig)
        out = asyncio.run(w(ctx(), "2"))
        self.assertEqual(out.text, "trial panel")
        self.assertTrue(out.alert)
        self.assertEqual(calls, [])                                   # the real release was never reached
        self.assertEqual(asyncio.run(w(ctx(), "1")), "released")      # the first form (Shikai) is never gated
        self.assertEqual(calls, ["1"])

    def test_release_gate_lets_an_approved_wielder_through(self):
        async def orig(c, arg):
            return "released"

        async def load(uid):
            return {"user_id": uid}, {"blade_id": "kagutsuchi", "shikai": True, "trial": {"kagutsuchi": True}}

        P._load = load
        self.assertEqual(asyncio.run(P._wrap_release(orig)(ctx(), "2")), "released")

    def test_release_gate_ignores_other_blades(self):
        async def orig(c, arg):
            return "released"

        async def load(uid):
            return {"user_id": uid}, {"blade_id": "not_a_registered_blade", "shikai": True}

        P._load = load
        self.assertEqual(asyncio.run(P._wrap_release(orig)(ctx(), "2")), "released")

    def test_release_gate_fails_open(self):
        async def orig(c, arg):
            return "released"

        async def load(uid):
            raise RuntimeError("db down")

        P._load = load
        self.assertEqual(asyncio.run(P._wrap_release(orig)(ctx(), "2")), "released")

    def test_panel_gets_one_trial_button_above_the_nav_row(self):
        async def orig(c, arg):
            return SimpleNamespace(rows=[[("Train", "ztrn", "")], [("Back", "nav", "")]])

        async def load(uid):
            return {"user_id": uid}, {"blade_id": "ikazuchi", "shikai": True}

        P._load = load
        w = P._wrap_panel(orig)
        out = asyncio.run(w(ctx(), ""))
        self.assertEqual([r[0][1] for r in out.rows], ["ztrn", "d23t", "nav"])
        again = asyncio.run(w(ctx(), ""))
        self.assertEqual(sum(1 for r in again.rows for b in r if b[1] == "d23t"), 1)

    def test_panel_has_no_button_before_shikai_or_after_approval_or_for_old_blades(self):
        async def orig(c, arg):
            return SimpleNamespace(rows=[[("Back", "nav", "")]])

        for z in ({"blade_id": "ikazuchi"},                                                        # Shikai not open
                  {"blade_id": "ikazuchi", "shikai": True, "trial": {"ikazuchi": True}},         # already approved
                  {"blade_id": "ikazuchi", "shikai": True, "bankai": True}):                    # Bankai already open
            async def load(uid, z=z):
                return {"user_id": uid}, z
            P._load = load
            out = asyncio.run(P._wrap_panel(orig)(ctx(), ""))
            self.assertEqual(sum(1 for r in out.rows for b in r if b[1] == "d23t"), 0, z)

    def test_panel_offers_trial_for_previously_uncovered_blades(self):
        async def orig(c, arg):
            return SimpleNamespace(rows=[[("Back", "nav", "")]])

        async def load(uid):
            return {"user_id": uid}, {"blade_id": "zangetsu", "shikai": True}

        P._load = load
        out = asyncio.run(P._wrap_panel(orig)(ctx(), ""))
        self.assertEqual([r[0][1] for r in out.rows], ["d23t", "nav"])

    def test_panel_wrapper_tolerates_a_panel_without_rows(self):
        async def orig(c, arg):
            return SimpleNamespace(rows=None)

        out = asyncio.run(P._wrap_panel(orig)(ctx(), ""))
        self.assertIsNone(out.rows)


if __name__ == "__main__":
    unittest.main()
