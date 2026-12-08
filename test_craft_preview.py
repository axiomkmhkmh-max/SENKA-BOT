"""Dec 9: the craft preview must show the same blockers craft() does (level, coins, daily key cap)."""
import _testenv  # noqa: F401

import asyncio  # noqa: E402
import unittest  # noqa: E402
from unittest import mock  # noqa: E402

import service_crafting as SC  # noqa: E402
from data_races import DUNGEONS  # noqa: E402


def _recipe():
    d = next(iter(DUNGEONS))
    return {"id": "key_x_2", "type": "key", "out": "k", "dungeon": d, "diff": "nightmare", "coins": 1000, "in": []}


class CraftBlocker(unittest.TestCase):
    def run_blocker(self, ch, cap_used=0, st=None):
        r = _recipe()
        with mock.patch.object(SC, "counter_get", new=mock.AsyncMock(return_value=cap_used)):
            return asyncio.run(SC.craft_blocker(7, r, st or {"craft_cost_k": 1.0}, ch, {"items": {}}))

    def test_level_too_low(self):
        lvl = DUNGEONS[_recipe()["dungeon"]]["level"]
        self.assertEqual(self.run_blocker({"level": lvl - 1, "coins": 10**9}), ("level", lvl))

    def test_not_enough_coins(self):
        self.assertEqual(self.run_blocker({"level": 10**4, "coins": 999}), ("funds", 1000))

    def test_daily_cap_reached(self):
        self.assertEqual(self.run_blocker({"level": 10**4, "coins": 10**9}, cap_used=4), ("dailycap", 4))

    def test_ready_when_all_checks_pass(self):
        self.assertIsNone(self.run_blocker({"level": 10**4, "coins": 10**9}, cap_used=3))


if __name__ == "__main__":
    unittest.main()
