"""Dec 8: the owner can use every paid / high-level blade to test it; nobody else can. python -m unittest test_owner_blades"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import znp_lock as L  # noqa: E402
from config import settings  # noqa: E402
from data_zanpakuto import PAID_BLADES, blade_valid, reachable_blades, unlocked_blades  # noqa: E402


class OwnerBlades(unittest.TestCase):
    def setUp(self):
        self._old = settings.owner_id
        settings.owner_id = 4242

    def tearDown(self):
        settings.owner_id = self._old

    def test_owner_reaches_paid_blades_at_level_1_without_buying(self):
        lv, own = L.gate(4242, 1), L.owned_for(4242, [])
        for b in ("benihime", "katen_kyokotsu", "zanka_no_tachi"):
            self.assertTrue(blade_valid(b, lv, own), b)
        self.assertIn("katen_kyokotsu", unlocked_blades(lv, own))

    def test_players_still_need_level_and_coins(self):
        lv, own = L.gate(7, 30), L.owned_for(7, [])
        self.assertEqual((lv, own), (30, []))
        self.assertFalse(blade_valid("katen_kyokotsu", lv, own))
        self.assertFalse(blade_valid("katen_kyokotsu", 60, []))           # level reached, not bought
        self.assertTrue(blade_valid("katen_kyokotsu", 60, ["katen_kyokotsu"]))
        self.assertNotIn("benihime", reachable_blades(10))

    def test_owner_keeps_what_he_owns(self):
        self.assertEqual(set(L.owned_for(4242, ["x"])), set(PAID_BLADES) | {"x"})


if __name__ == "__main__":
    unittest.main()
