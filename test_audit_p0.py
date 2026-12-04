"""P0 audit fixes: Bount Seal button + stack gating, Final Judgment setting and resume, Xcution duel cap."""
import re
import unittest
import engine as E
import data_gangs as G


class BountSealButton(unittest.TestCase):
    def test_button_wired_and_localised(self):
        src = open("handlers_combat.py", encoding="utf8").read()
        self.assertIn('("bnt", "a_bnt")', src)
        loc = open("locale_bleachfx.py", encoding="utf8").read()
        self.assertEqual(len(re.findall(r'"a_bnt":', loc)), 2)  # one fa, one en

    def test_stacks_gated_by_mode(self):
        src = open("service_combat.py", encoding="utf8").read()
        self.assertIn('_plain = not (tower or war or trial', src)


class FinalJudgmentSetting(unittest.TestCase):
    def test_default_closed_and_admin_visible(self):
        from config import GAME_DEFAULTS
        fj_src = open("service_final_judgment.py", encoding="utf8").read()
        self.assertEqual(GAME_DEFAULTS["fj_open"], 0)
        self.assertRegex(fj_src, r"(?m)^FJ_OPEN\s*=\s*False")
        self.assertIn('"fj_open"', open("admin_fa.py", encoding="utf8").read())

    def test_resume_path_exists(self):
        src = open("service_final_judgment.py", encoding="utf8").read()
        self.assertIn('"last"', src)
        self.assertIn("expired (2h without a move)", src)


class XcutionDuelCap(unittest.TestCase):
    def test_cap_value(self):
        full = (1 + G.XCUTION_RANK_DMG * 4) * (1 + G.SURGE_DMG) * (1 + G.XCUTION_BOSS_DMG[-1])
        self.assertGreater(full, 1.25)
        self.assertLess(G.XCUTION_DUEL_DMG_CAP, full)


if __name__ == "__main__":
    unittest.main()


class EngineBehaviour(unittest.TestCase):
    """Real engine runs (no database): Seal availability and the duel cap on the Xcution bonus."""

    @staticmethod
    def _fighter(name, mods=None):
        from test_duel_rules import fighter
        f = fighter(name, 50, 50, 50)
        if mods:
            f["mods"] = {**(f.get("mods") or {}), **mods}
        return f

    def test_seal_needs_stacks_and_binds_the_foe(self):
        import random
        a, b = self._fighter("A"), self._fighter("B")
        st = E.new_state(a, b, random.Random(1), pvp=False)
        self.assertFalse(E.can(st["a"], "bnt"))               # no stacks (every non-plain mode starts at 0)
        st["a"]["x"]["bstack"] = G.BOUNT_SEAL["stacks"]
        st["a"]["x"]["cd"] = 0
        self.assertTrue(E.can(st["a"], "bnt"))
        st["cur"], st["awaiting"] = "a", True
        ev = E.do_action(st, "bnt", random.Random(2))
        self.assertTrue(any(e.get("k") == "bount_seal" for e in ev))   # the engine path runs end to end
        self.assertEqual(st["a"]["x"]["bstack"], 0)                    # the stacks were spent
        self.assertFalse(E.can(st["a"], "bnt"))                        # and it cannot be spammed

    def test_duel_caps_the_member_bonus(self):
        import random
        full = (1 + G.XCUTION_RANK_DMG * 4) * (1 + G.SURGE_DMG) * (1 + G.XCUTION_BOSS_DMG[-1])
        a = self._fighter("A", {"dmg": full, "xc_mult": full})
        b = self._fighter("B")
        E.new_state(a, b, random.Random(1), pvp=True)
        self.assertAlmostEqual(a["mods"]["dmg"], G.XCUTION_DUEL_DMG_CAP, places=6)
        a2 = self._fighter("A2", {"dmg": full, "xc_mult": full})
        E.new_state(a2, self._fighter("B2"), random.Random(1), pvp=False)  # PvE keeps the full bonus
        self.assertAlmostEqual(a2["mods"]["dmg"], full, places=6)


class FjStageReward(unittest.TestCase):
    def test_formula_coins_only_and_wired(self):
        src = open("service_final_judgment.py", encoding="utf8").read()
        self.assertIn("_pay_stage", src)
        self.assertIn('"paid_stages": {"$ne"', src)  # once per stage per attempt
        ns = {}
        exec(src[src.index("def stage_coins"):src.index("async def _pay_stage")], ns)
        self.assertEqual(ns["stage_coins"](9, 50), 1800)
        self.assertGreater(ns["stage_coins"](2, 50), ns["stage_coins"](1, 50))
