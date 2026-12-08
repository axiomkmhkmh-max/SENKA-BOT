import _testenv  # noqa: F401
import ast
import unittest

import data_senka4 as R
import data_infinite_world as W
import data_zanpakuto as Z
import service_reiatsu as S
import locale_infinite


class Senka4CatalogSafety(unittest.TestCase):
    def test_all_ids_are_authoritative(self):
        self.assertTrue(R.validate_catalog_ids())
        self.assertEqual(R.RESONANCE_BLADE_IDS, frozenset(Z.BLADE_STAGES))
        self.assertLessEqual(R.MASTERY_MOD_CAP, W.COMBAT_MOD_CAP)

    def test_no_player_text_or_randomness_in_rules(self):
        tree = ast.parse(open("data_senka4.py", encoding="utf8").read())
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        self.assertNotIn("random", names)
        self.assertNotIn("name_fa", open("data_senka4.py", encoding="utf8").read())


class ReiatsuRules(unittest.TestCase):
    def test_tiers_and_costs_are_bounded(self):
        self.assertEqual(R.mastery_tier(-1), 0)
        self.assertEqual(R.mastery_tier(3000), 5)
        self.assertIsNone(R.mastery_upgrade_cost(5))

    def test_paths_extend_existing_specializations(self):
        self.assertEqual(set(R.MASTERY_PATH_BY_SPECIALIZATION), set(W.SPECIALIZATIONS))
        self.assertEqual(len(set(R.MASTERY_PATH_BY_SPECIALIZATION.values())), 4)

    def test_mods_are_path_specific_and_capped(self):
        seen = [R.mastery_mods(spec, 5) for spec in W.SPECIALIZATIONS]
        self.assertEqual(len({tuple(sorted(x.items())) for x in seen}), 4)
        for mods in seen:
            self.assertTrue(all(abs(v) <= R.MASTERY_MOD_CAP for v in mods.values()))

    def test_existing_players_lazy_default(self):
        st = S.state_of({"specialization": "vanguard"})
        self.assertEqual(st["tier"], 0)
        self.assertEqual(st["xp"], 0)
        self.assertEqual(st["path"], "destruction")


class LocaleParity(unittest.TestCase):
    def test_reiatsu_keys_and_placeholders_match(self):
        keys = {k for k in locale_infinite.EN if k.startswith("rm_")}
        self.assertEqual(keys, {k for k in locale_infinite.FA if k.startswith("rm_")})
        for key in keys:
            en = {x[1] for x in __import__("string").Formatter().parse(locale_infinite.EN[key]) if x[1]}
            fa = {x[1] for x in __import__("string").Formatter().parse(locale_infinite.FA[key]) if x[1]}
            self.assertEqual(en, fa, key)


if __name__ == "__main__":
    unittest.main()
