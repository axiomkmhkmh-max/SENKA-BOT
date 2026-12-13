"""Dec 12: HP scaling helper and the 10-spin wheel plumbing (pure checks, no database)."""
import os
import unittest

import dec12_patch
import engine as E

_ROOT = os.path.dirname(os.path.abspath(__file__))


class Dec12Hp(unittest.TestCase):
    def test_scale_hp_grows_pool_and_keeps_heals_on_old_pool(self):
        f = E.new_fighter("A", 10, {"zanjutsu": 10, "hoho": 10, "kido": 10, "hakuda": 10, "reiatsu": 10}, 1000, 100, None, armor=0)
        before = E._hb(f)
        dec12_patch.scale_hp(f, 5.0)
        self.assertEqual(f["max_hp"], 5000)
        self.assertEqual(f["hp"], 5000)
        self.assertAlmostEqual(E._hb(f), before)

    def test_scale_hp_never_shrinks(self):
        f = E.new_fighter("A", 10, {"zanjutsu": 10, "hoho": 10, "kido": 10, "hakuda": 10, "reiatsu": 10}, 1000, 100, None, armor=0)
        dec12_patch.scale_hp(f, 0.2)
        self.assertEqual(f["max_hp"], 1000)

    def test_knobs_exist(self):
        self.assertGreaterEqual(dec12_patch.DUEL_HP_K, 1.0)
        self.assertGreaterEqual(dec12_patch.PVE_HP_K, 1.0)


class Dec12Wheel(unittest.TestCase):
    def test_spin_has_cooldown_switch_and_handler_exists(self):
        svc = open(os.path.join(_ROOT, "service_wheels.py"), encoding="utf-8").read()
        self.assertIn("cooldown: bool = True", svc)
        hnd = open(os.path.join(_ROOT, "handlers_wheel.py"), encoding="utf-8").read()
        self.assertIn('@action("wsx")', hnd)


if __name__ == "__main__":
    unittest.main()
