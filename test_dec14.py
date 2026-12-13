"""Pure checks of the Dec 14 pack (no database, no Telegram)."""
import unittest

from data_dec14 import ARTIFACTS14, DUNGEONS14, EVENTS14, ITEM_SETS
from dec14_patch import build_items


class Dec14(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(DUNGEONS14), 15)
        self.assertEqual(len(build_items()), 100)
        self.assertEqual(len(EVENTS14), 20)
        self.assertEqual(len(ARTIFACTS14), 30)

    def test_unique(self):
        items = [it for _, it in build_items()]
        for key in ("_id", "name_en", "name_fa"):
            self.assertEqual(len({i[key] for i in items}), 100, key)
        self.assertEqual(len({a[0] for a in ARTIFACTS14}), 30)
        self.assertEqual(len(ITEM_SETS), 20)


if __name__ == "__main__":
    unittest.main()
