"""Dec 9: Kidō Memory game logic (pure functions, no database) and its locale strings."""
import random
import re
import unittest

from data_minigame_seq import SEQ_LEN, SPELLS, check_step, make_round, seq_text, spell_label


class MakeRound(unittest.TestCase):
    def test_sequence_and_buttons_are_well_formed(self):
        for seed in range(50):
            seq, order = make_round(random.Random(seed))
            self.assertEqual(len(seq), SEQ_LEN)
            self.assertTrue(all(0 <= s < len(SPELLS) for s in seq))
            self.assertEqual(sorted(order), list(range(len(SPELLS))))

    def test_button_order_changes_between_rounds(self):
        orders = {tuple(make_round(random.Random(seed))[1]) for seed in range(30)}
        self.assertGreater(len(orders), 1)


class CheckStep(unittest.TestCase):
    def setUp(self):
        self.seq = [0, 2, 1]
        self.order = [2, 0, 3, 1]  # button 0 shows spell 2, button 1 shows spell 0, ...

    def test_right_tap_advances(self):
        self.assertEqual(check_step(self.seq, [], self.order, 1), "next")  # spell 0 == seq[0]

    def test_wrong_tap_ends(self):
        self.assertEqual(check_step(self.seq, [], self.order, 0), "wrong")  # spell 2 != seq[0]

    def test_last_right_tap_finishes(self):
        self.assertEqual(check_step(self.seq, [0, 2], self.order, 3), "right")  # spell 1 == seq[2]

    def test_out_of_range_button_is_invalid(self):
        self.assertEqual(check_step(self.seq, [], self.order, 9), "invalid")
        self.assertEqual(check_step(self.seq, [], self.order, -1), "invalid")

    def test_tap_after_finish_is_invalid(self):
        self.assertEqual(check_step(self.seq, [0, 2, 1], self.order, 0), "invalid")


class Text(unittest.TestCase):
    def test_sequence_text_names_each_spell(self):
        txt = seq_text([0, 1], "en")
        self.assertIn(SPELLS[0][2], txt)
        self.assertIn(SPELLS[1][2], txt)
        self.assertIn("→", txt)
        self.assertIn(SPELLS[1][1], seq_text([1], "fa"))

    def test_spell_label_has_emoji_and_name(self):
        self.assertEqual(spell_label("en", 2), f"{SPELLS[2][0]} {SPELLS[2][2]}")


class LocaleKeys(unittest.TestCase):
    def test_every_new_key_is_in_both_languages(self):
        keys = ["m_mgs", "mgs_intro", "b_show", "b_ready", "mgs_shown", "mgs_seen", "mgs_step",
                "mgs_right", "mgs_wrong", "mgs_gone"]
        for path in ("locale_fa.py", "locale_en.py"):
            src = open(path, encoding="utf-8").read()
            for k in keys:
                self.assertEqual(len(re.findall(rf'"{k}":', src)), 1, f"{k} missing or duplicated in {path}")

    def test_captain_quiz_is_gone(self):
        src = open("service_social.py", encoding="utf-8").read()
        self.assertNotIn("captain", src)


if __name__ == "__main__":
    unittest.main()
