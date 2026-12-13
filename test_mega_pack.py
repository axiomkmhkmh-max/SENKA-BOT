"""Run: python -m unittest test_mega_pack -v"""
import unittest

import data_mega_pack as M


class MegaPack(unittest.TestCase):
    def test_counts_and_unique_names(self):
        self.assertEqual(len(M._rows(M._DUNGEONS)), 30)
        self.assertEqual(len(M._rows(M._EVENTS)), 40)
        items = M.item_specs()
        self.assertEqual(len(items), 150)
        self.assertEqual(len({i[4] for i in items}), 150)

    def test_install(self):
        M.install()
        import data_crafting as C
        import data_items as I
        import data_races as R
        import data_world as W
        self.assertEqual(set(I.DUNGEON_IDS), set(R.DUNGEONS))
        self.assertEqual(I.DUNGEON_IDS, C.DUNGEON_IDS)
        self.assertTrue(all(k in W.EVENT_KINDS for k in ("mpe_01", "mpe_40")))
        self.assertIn("it_mp150", I.ALL)


if __name__ == "__main__":
    unittest.main()
