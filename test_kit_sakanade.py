import unittest

import dec21_patch  # noqa: F401
import engine_kit as K
import kit_captains  # noqa: F401
import kit_sakanade as S


class Sakanade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S.install()

    def test_bankai_has_four_powers(self):
        sp = K.specs_for("sakanade", "bankai")
        self.assertEqual(sorted(k for k, v in sp.items() if v), ["b2", "b3", "b4", "bt"])
        self.assertEqual(sp["b2"]["en"], "Enemy Conversion")

    def test_bankai_renders(self):
        self.assertTrue(K.describe("sakanade", True))
        self.assertTrue(K.describe("sakanade", False))

    def test_other_phases_unchanged(self):
        self.assertEqual(len([v for v in K.specs_for("sakanade", "shikai").values() if v]), 4)


if __name__ == "__main__":
    unittest.main()
