"""Boss raid (dec16_bossfight): pure maths only, no database or Telegram."""
import random
import unittest

import dec16_bossfight as B

PROF = {"max_hp": 6000, "level": 50, "defense": 130, "dodge": 0.0, "take": 1.0, "lives": 0, "revive": 0.5, "regen": 0.0}
BOSS = {"level": 55, "tier": 0.6, "trait": None, "atk": 405, "phase": 1, "hp_frac": 1.0, "max_hp": 10 ** 8, "name_en": "x"}


class Rng(random.Random):
    """A fixed roll: random() always returns `r`."""
    def __init__(self, r):
        super().__init__(1)
        self.r = r

    def random(self):
        return self.r


class RaidTests(unittest.TestCase):
    def test_moves_follow_trait_and_name(self):
        self.assertEqual(B.move_of("Zaraki", "enrage")[0], "berserk")
        self.assertEqual(B.move_of("Gin", "dodge")[0], "multi")
        self.assertEqual(B.move_of("Menos Grande", "armor")[0], "heavy")
        self.assertEqual(B.move_of("Gillian Colossus", None)[0], "cero")
        self.assertEqual(B.move_of("Tide Calamity", None)[0], "heavy")
        for kind, _, _ in list(B.BY_TRAIT.values()) + list(B.NAMED.values()):
            self.assertIn(kind, B.MOVES)

    def test_strike_is_capped_and_never_kills_from_full(self):
        rng = random.Random(3)
        for phase in (1, 2, 3):
            for move in B.MOVES:
                for _ in range(300):
                    b = dict(BOSS, phase=phase)
                    new, res = B.exchange({}, dict(PROF, level=1), b, "sig", move, rng, 1000.0)
                    self.assertLessEqual(res["dmg"], int(PROF["max_hp"] * B.CFG["sig_cap"]) * 3 + 3)
                    self.assertFalse(res["ko"], (phase, move))

    def test_dodge_and_knockout_and_return(self):
        _, res = B.exchange({}, dict(PROF, dodge=1.0), BOSS, "normal", None, random.Random(1), 1000.0)
        self.assertTrue(res["dodged"])
        v = {"hp": 50, "mx": 6000, "t": 1000.0, "ex": 5}
        new, res = B.exchange(v, PROF, BOSS, "normal", None, Rng(0.5), 1000.0)
        self.assertTrue(res["ko"])
        self.assertEqual(new["hp"], 0)
        self.assertGreater(B.down_left(new, 1010.0), 20)
        new2, res2 = B.exchange(new, PROF, BOSS, "normal", None, Rng(0.5), new["dn"] + 1)
        self.assertGreater(new2["hp"], 1000)  # came back with a share of HP, then took one strike

    def test_revive_artifact_answers_death_once(self):
        v = {"hp": 10, "mx": 6000, "t": 1000.0, "ex": 5}
        prof = dict(PROF, lives=1, revive=0.5)
        new, res = B.exchange(v, prof, BOSS, "normal", None, Rng(0.5), 1000.0)
        self.assertTrue(res["revived"] and not res["ko"])
        self.assertEqual(new["lv"], 1)
        new["hp"] = 10
        _, res2 = B.exchange(new, prof, BOSS, "normal", None, Rng(0.5), 1001.0)
        self.assertTrue(res2["ko"])

    def test_regen_and_dot(self):
        v = {"hp": 3000, "mx": 6000, "t": 1000.0, "ex": 5, "b": 2}
        new, res = B.exchange(v, dict(PROF, dodge=1.0), BOSS, "normal", None, Rng(0.0), 1060.0)
        self.assertEqual(new["b"], 1)           # one stack ticked away
        self.assertGreater(res["dot"], 0)
        self.assertGreater(new["hp"], 3000)      # a minute of regen beats one bleed tick

    def test_signature_effects(self):
        _, r = B.exchange({"ex": 9}, PROF, dict(BOSS, tier=1.0), "sig", "bind", Rng(0.5), 1000.0)
        self.assertEqual(r["bind"], 14)
        new, _ = B.exchange({"ex": 9}, PROF, BOSS, "sig", "venom", Rng(0.5), 1000.0)
        self.assertEqual(new["p"], 2)
        _, r = B.exchange({"ex": 9}, dict(PROF, dodge=1.0), BOSS, "sig", "cero", Rng(0.5), 1000.0)
        self.assertFalse(r["dodged"])            # a Cero cannot be dodged
        _, r = B.exchange({"ex": 9}, PROF, BOSS, "sig", "drain", Rng(0.5), 1000.0)
        self.assertGreater(r["heal_boss"], 0)

    def test_shockwave_never_kills(self):
        rng = random.Random(2)
        for _ in range(200):
            hp, dmg, dodged = B.aoe_hit({"hp": 5, "mx": 6000, "dg": 0.0, "mit": 1.0}, BOSS, rng, 0.2)
            self.assertGreaterEqual(hp, 1)
        v = {"a": {"t": 990.0, "hp": 5, "dn": 0}, "b": {"t": 100.0, "hp": 5}, "c": {"t": 995.0, "hp": 5, "dn": 2000.0}}
        self.assertEqual(B.aoe_victims(v, 1000.0), ["a"])

    def test_strong_build_survives_more_than_weak(self):
        def kos(prof, lvl):
            rng, v, now, n = random.Random(7), {}, 1000.0, 0
            for i in range(180):
                b = dict(BOSS, level=lvl)
                v, r = B.exchange(v, prof, b, "sig" if i % 6 == 5 else "normal", "heavy", rng, now)
                now = v["dn"] + 1 if r["ko"] else now + 10
                n += r["ko"]
            return n
        tank = dict(PROF, max_hp=8000, defense=260, dodge=0.35, take=0.9)
        weak = dict(PROF, level=30, max_hp=3000, defense=60, dodge=0.05)
        self.assertLess(kos(tank, 50), kos(weak, 60))

    def test_texts_fit_a_popup(self):
        fn = lambda n, lang: str(n)
        for lang in ("fa", "en"):
            note = {"sig": True, "move": ("ضربه‌ی کوبنده", "Crushing Blow"), "dmg": 123456, "hp_pct": 42, "bind": 14, "aoe": 12, "revived": True}
            self.assertLess(len(B.alert_suffix(lang, note, fn)), 120)
            d = {"hp": 5, "max_hp": 10, "name_en": "Zaraki", "trait": "enrage", "rp": {"1": {"t": 1000.0, "dn": 0}},
                 "bfeed": [{"u": "A", "d": 5, "k": "sig", "ko": 1}, {"k": "aoe", "n": 3}, {"u": "B", "dg": 1}]}
            self.assertIn("☠️", B.panel_extra(lang, d, 1010.0, lambda s: s, fn))


if __name__ == "__main__":
    unittest.main()
