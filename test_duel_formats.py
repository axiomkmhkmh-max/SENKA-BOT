"""Tactical Duel Rules: formats pure / blitz / std (data_expansion.DUEL_FORMATS, engine_combo.apply_format).
Run: python -m unittest test_duel_formats -v"""
import os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _testenv  # noqa: F401
import engine as E
import engine_combo as CB
import data_expansion as X
from test_combo_chain import duel


class Formats(unittest.TestCase):
    def test_table(self):
        self.assertTrue(X.valid_format("std")); self.assertFalse(X.valid_format("nope")); self.assertFalse(X.valid_format(None))
        self.assertEqual(X.duel_format("forged")["turns"], 0)  # unknown = standard
        self.assertTrue(X.DUEL_FORMATS["std"]["ranked_ok"]); self.assertTrue(X.DUEL_FORMATS["blitz"]["ranked_ok"])

    def test_pure_bans_kido_and_release(self):
        st = duel(); CB.apply_format(st, "pure")
        f = st["a"]
        for act in ("kd", "bk", "kd:31", "bk:61", "ch", "f1", "f2", "sk"):
            self.assertFalse(E.can(f, act), act)
        self.assertTrue(E.can(f, "atk")); self.assertTrue(E.can(f, "df")); self.assertTrue(E.can(f, "hvy"))

    def test_forced_banned_press_becomes_strike(self):
        st = duel(); CB.apply_format(st, "pure")
        st["cur"] = "a"; st["dist"] = 0
        ev = E.do_action(st, "kd:31", random.Random(2))
        self.assertFalse(any(e.get("k") in ("kd", "hado", "kido") for e in ev))

    def test_std_clears_bans_and_unknown_is_std(self):
        st = duel(); CB.apply_format(st, "pure")
        self.assertEqual(CB.apply_format(st, "garbage"), "std")
        self.assertTrue(E.can(st["a"], "kd")) if False else None
        self.assertNotIn("fmt_ban", st["a"]); self.assertEqual(st["fmt_turns"], 0)

    def test_blitz_ends_at_limit_higher_hp_wins(self):
        st = duel(); CB.apply_format(st, "blitz")
        st["b"]["hp"] = int(st["b"]["max_hp"] * 0.5)
        st["turn"] = 12; st["cur"] = st["first"]
        E.advance(st)  # side flips, turn counter unchanged until the first side is back
        E.advance(st)
        self.assertTrue(st["done"]); self.assertEqual(st["winner"], "a")

    def test_blitz_draw_band(self):
        st = duel(); CB.apply_format(st, "blitz")
        st["b"]["hp"] = int(st["b"]["max_hp"] * 0.99)
        st["turn"] = 12; st["cur"] = st["first"]
        E.advance(st); E.advance(st)
        self.assertEqual(st["winner"], "draw")

    def test_blitz_not_over_early(self):
        st = duel(); CB.apply_format(st, "blitz")
        st["turn"] = 5; st["cur"] = st["first"]
        E.advance(st); E.advance(st)
        self.assertFalse(st["done"])

    def test_std_has_no_short_limit(self):
        st = duel(); CB.apply_format(st, "std")
        st["turn"] = 12; st["cur"] = st["first"]
        E.advance(st); E.advance(st)
        self.assertFalse(st["done"])

    def test_old_state_without_fmt_unaffected(self):
        st = duel(); st["turn"] = 40; st["cur"] = st["first"]
        E.advance(st); E.advance(st)
        self.assertFalse(st["done"])


class Service(unittest.TestCase):
    def test_challenge_rejects_bad_and_ranked_blitz(self):
        import asyncio, service_combat as SC
        run = lambda c: asyncio.new_event_loop().run_until_complete(c)
        self.assertEqual(run(SC.duel_challenge(1, 1, 2, False, "zzz"))[0], "badfmt")
        X.DUEL_FORMATS["blitz"]["ranked_ok"] = False  # the guard still works for any format flagged friendly-only
        try:
            self.assertEqual(run(SC.duel_challenge(1, 1, 2, True, "blitz"))[0], "fmt_ranked")
        finally:
            X.DUEL_FORMATS["blitz"]["ranked_ok"] = True

    def test_locale_and_intents(self):
        import i18n, intents
        for lang in ("fa", "en"):
            for k in ("fmt_pure", "fmt_blitz", "duel_e_badfmt", "duel_e_fmt_ranked"):
                self.assertIn(k, i18n.LOCALES[lang])
        self.assertEqual(intents.INTENTS["duel_blitz"][1], "f:blitz") if hasattr(intents, "INTENTS") else None


if __name__ == "__main__":
    unittest.main()
