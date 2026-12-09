"""Dec 9: Shinigami Academy, Hollow Hunt and the Captain stipend (pure formulas and menu wiring)."""
import unittest

from data_academy import (CAPTAIN_STIPEND_CAP, HUNT_DAILY_CAP, HUNT_TIERS, TRAIN_DAILY_CAP, captain_stipend,
                          hunt_reward, train_xp)


class Formulas(unittest.TestCase):
    def test_training_grows_with_level(self):
        self.assertLess(train_xp(1), train_xp(50))
        self.assertEqual(train_xp(10), 70)
        self.assertEqual(TRAIN_DAILY_CAP, 10)

    def test_hunt_tiers_cost_and_pay_more_as_they_get_harder(self):
        low, mid, high = (HUNT_TIERS[t] for t in ("low", "mid", "high"))
        self.assertLess(low["energy"], mid["energy"])
        self.assertLess(mid["energy"], high["energy"])
        self.assertLess(low["coins"], mid["coins"])
        self.assertLess(mid["xp"], high["xp"])
        self.assertEqual(HUNT_DAILY_CAP, 20)

    def test_hunt_coins_grow_with_level_and_are_ints(self):
        c1, x1 = hunt_reward("mid", 1)
        c100, x100 = hunt_reward("mid", 100)
        self.assertLess(c1, c100)
        self.assertEqual(x1, x100)
        self.assertIsInstance(c1, int)

    def test_captain_stipend_is_once_a_day(self):
        self.assertEqual(CAPTAIN_STIPEND_CAP, 1)
        self.assertGreater(captain_stipend(150), captain_stipend(1))


class Wiring(unittest.TestCase):
    def test_new_menu_buttons_have_labels_in_both_languages(self):
        import re
        for path in ("locale_fa.py", "locale_en.py"):
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            for key in ("m_acd", "m_hnt", "m_cpt"):
                self.assertTrue(re.search(r'"%s": "[^"\n]+"' % key, src), (path, key))

    def test_handlers_are_registered_in_core(self):
        with open("handlers_core.py", encoding="utf-8") as fh:
            self.assertIn("import handlers_academy", fh.read())


if __name__ == "__main__":
    unittest.main()
