"""dec23_originals: four original Zanpakutō written into data_zanpakuto's shared tables. The tables are snapshotted and restored, so
other test files keep seeing the old data."""
import copy
import unittest

import data_zanpakuto as Z
import dec22_patch as D22
import dec23_originals as P

_TABLES = ("BLADE_STAGES", "BLADE_TIER", "BLADE_UNLOCK", "PAID_BLADES", "BLADE_STYLE", "RELEASE_CALL", "BLADE_TECH", "BLADE_TECH_OVERRIDE",
           "BANKAI_TECH_NAME", "BLADE_B2", "BLADE_ULT", "BANKAI_SCENE", "TIER_NAMES")
IDS = ("kagutsuchi", "ikazuchi", "yomi_no_tsuki", "senka_shinku")


class Dec23(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = {n: copy.deepcopy(getattr(Z, n)) for n in _TABLES}
        P.install_into(Z)

    @classmethod
    def tearDownClass(cls):
        for n, v in cls.snap.items():
            t = getattr(Z, n)
            t.clear(); t.update(v)

    def test_four_blades_with_distinct_ids(self):
        self.assertEqual(set(P.blade_ids()), set(IDS))
        for b in IDS:
            self.assertNotIn(b, self.snap["BLADE_STAGES"])          # original ids: no clash with an existing blade

    def test_every_table_has_every_blade(self):
        for b in IDS:
            self.assertIn(b, Z.BLADE_STAGES)
            self.assertIn(b, Z.BLADE_TIER)
            self.assertIn(b, Z.BLADE_UNLOCK)
            self.assertIn(b, Z.PAID_BLADES)
            self.assertIn(b, Z.BLADE_STYLE)
            self.assertIn(b, Z.RELEASE_CALL)
            self.assertIn(b, Z.BLADE_TECH)
            self.assertIn(b, Z.BANKAI_SCENE)

    def test_tiers(self):
        self.assertEqual([Z.blade_tier(b) for b in IDS], [5, 4, 5, 6])
        self.assertIn("ویژه", Z.tier_label("senka_shinku", "fa"))
        self.assertIn("Special", Z.tier_label("senka_shinku", "en"))
        self.assertIn("Mythic", Z.tier_label("kagutsuchi", "en"))

    def test_reiatsu_multiplier_follows_tier(self):
        self.assertEqual([D22.reiatsu_k(b) for b in IDS], [1.8, 1.6, 1.8, 2.0])

    def test_names_and_calls(self):
        for b in IDS:
            for lang in ("fa", "en"):
                self.assertTrue(Z.stage_name(b, "shikai", lang))
                self.assertTrue(Z.stage_name(b, "bankai", lang))
                self.assertTrue(Z.release_call(b, lang))
                self.assertTrue(Z.release_call(b, lang, "bankai"))
                scene = Z.bankai_scene(b, lang, "A", "D")
                self.assertIn("D", scene)
                self.assertNotIn("{", scene)

    def test_abilities_are_complete(self):
        for b in IDS:
            t, b2, u = Z.blade_technique(b), Z.blade_b2(b), Z.blade_ultimate(b)
            for ab in (t, b2, u):
                self.assertTrue(ab and ab.get("fa") and ab.get("en"))
                self.assertTrue(ab.get("bk") and ab["bk"].get("fa") and ab["bk"].get("en"), b)
            self.assertGreater(t["mult"], 1.0)
            self.assertGreater(u["bk"]["mult"], u["mult"])           # Bankai finisher is stronger than the Shikai one
            self.assertLessEqual(u["bk"]["pierce"], 0.60)

    def test_paid_gated_and_listed(self):
        for b in IDS:
            self.assertGreater(Z.blade_price(b), 0)
            self.assertNotIn(b, Z.unlocked_blades(999))               # paid: not usable until owned
            self.assertIn(b, Z.unlocked_blades(999, owned=[b]))
            self.assertNotIn(b, Z.reachable_blades(Z.BLADE_UNLOCK[b] - 1))
            self.assertIn(b, Z.reachable_blades(Z.BLADE_UNLOCK[b]))
            self.assertTrue(Z.blade_valid(b, 999, owned=[b]))
            self.assertFalse(Z.blade_valid(b, 999))

    def test_special_blade_is_the_best_and_below_the_hard_cap(self):
        sp = Z.BLADE_ULT["senka_shinku"]
        self.assertEqual(max(Z.blade_tier(b) for b in Z.BLADE_STAGES), 6)
        self.assertGreater(Z.BLADE_STAGES["senka_shinku"]["shikai_bonus"], Z.BLADE_STAGES["kagutsuchi"]["shikai_bonus"])
        self.assertGreater(sp["mult"], Z.BLADE_ULT["kagutsuchi"]["mult"])
        for b in IDS:
            self.assertLessEqual(Z.BLADE_ULT[b]["bk"]["mult"], 12.0)
            self.assertLess(Z.BLADE_ULT[b]["bk"]["mult"], 12.0 + 1e-9)
        # Ryūjin Jakka keeps the strongest Bankai bonus (0.40): the Special blade only ties it
        self.assertLessEqual(Z.BLADE_STAGES["senka_shinku"]["bankai_bonus"], Z.BLADE_STAGES["zanka_no_tachi"]["bankai_bonus"])

    def test_install_is_idempotent(self):
        before = copy.deepcopy(Z.BLADE_ULT["kagutsuchi"])
        P.install_into(Z)
        self.assertEqual(Z.BLADE_ULT["kagutsuchi"], before)
        self.assertEqual(Z.blade_ultimate("kagutsuchi")["mult"], before["mult"])   # the table entry is copied, not shared


if __name__ == "__main__":
    unittest.main()
