"""dec16_patch: the parts that need no database. Missing-item lines and alerts, the item-card bag position memory and the
"stay on the item panel" wrapper's pass-through cases. The forge / temper panels and the 6h artifact tick need the database and
are checked in game (see the PR description)."""
import asyncio
import unittest
from types import SimpleNamespace

import dec16_patch as P


def ctx(lang="en", uid=1):
    return SimpleNamespace(uid=uid, lang=lang)


class Dec16Pure(unittest.TestCase):
    def setUp(self):
        P._last_back.clear()

    def test_missing_alert_lists_and_fits_a_telegram_popup(self):
        # the separator is the Arabic comma in both languages (dec16_patch._missing_alert)
        self.assertEqual(P._missing_alert(ctx("en"), ["Coins x5", "Stone x1"]), "Missing: Coins x5، Stone x1")
        fa = P._missing_alert(ctx("fa"), ["a", "b"])
        self.assertTrue(fa.startswith("کم داری: "))
        long = P._missing_alert(ctx("en"), ["x" * 100] * 5)
        self.assertLessEqual(len(long), 190)          # a callback alert is limited to 200 characters

    def test_line_marks_what_is_enough_and_what_is_not(self):
        self.assertTrue(P._line(ctx("en"), "Coins", 10, 10).startswith("✅"))
        self.assertTrue(P._line(ctx("en"), "Coins", 10, 99).startswith("✅"))
        self.assertTrue(P._line(ctx("en"), "Coins", 10, 9).startswith("❌"))
        self.assertIn("Coins", P._line(ctx("en"), "Coins", 10, 9))

    def test_item_view_remembers_where_the_card_was_opened_from(self):
        seen = []

        async def orig(c, arg):
            seen.append(arg)
            return "panel"

        w = P._wrap_view(orig)
        self.assertEqual(asyncio.run(w(ctx(), "it_0001:2:a:r:")), "panel")
        self.assertEqual(P._last_back[(1, "it_0001")], "2:a:r:")
        self.assertEqual(seen, ["it_0001:2:a:r:"])                     # the original always gets the untouched argument
        asyncio.run(w(ctx(), "it_0002"))                              # opened without a position: the default bag page
        self.assertEqual(P._last_back[(1, "it_0002")], "0:a:r:")
        asyncio.run(w(ctx(uid=2), "it_0001:5:a:r:"))                  # another player has its own memory
        self.assertEqual(P._last_back[(1, "it_0001")], "2:a:r:")

    def test_item_view_memory_is_bounded(self):
        async def orig(c, arg):
            return None

        for i in range(5001):
            P._last_back[(i, "x")] = "0:a:r:"
        asyncio.run(P._wrap_view(orig)(ctx(uid=99999), "it_0001"))
        self.assertLess(len(P._last_back), 5001)

    def test_stay_wrapper_passes_through_errors_and_other_panels(self):
        plain = SimpleNamespace(alert=None, rows=[[("Back", "bag", "")]])
        error_popup = SimpleNamespace(alert="not enough", rows=[[("Back", "nav", "")]])      # an alert, but not the bag repaint
        no_rows = SimpleNamespace(alert="x", rows=None)

        for out in (plain, error_popup, no_rows):
            async def orig(c, arg, out=out):
                return out
            self.assertIs(asyncio.run(P._wrap_stay(orig)(ctx(), "it_0001")), out)


if __name__ == "__main__":
    unittest.main()
