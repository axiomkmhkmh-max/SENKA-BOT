import random
import unittest

import dec21_patch as D
import engine as E
import engine_kit as K
import kyoka_patch as KP


def fighter(name, blade=None, level=100):
    stats = {k: 100 for k in ("zanjutsu", "kido", "hakuda", "hoho", "reiatsu")}
    f = E.new_fighter(name, level, stats, 100000, 50000, None)
    if blade:
        f["blade"] = blade
    return f


class KyokaPatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        D.install()
        KP.install()

    def setUp(self):
        self.a, self.b = fighter("Aizen", KP.BLADE), fighter("Foe")
        self.st = E.new_state(self.a, self.b, random.Random(1))

    def _illusion(self, n, miss=0.40):
        E._ACTOR["f"] = self.a
        try:
            for _ in range(n):
                E.add_bf(self.b, {"miss": miss, "t": 2}, "a")
        finally:
            E._ACTOR["f"] = None

    def test_passive_by_phase(self):
        p = K.passive(self.a)
        self.assertAlmostEqual(p["dodge"], 0.05)
        self.assertAlmostEqual(p["red"], 0.15)
        E._x(self.a)["kyoka_shikai_t"] = 3
        p = K.passive(self.a)
        self.assertAlmostEqual(p["dodge"], 0.0)
        self.assertAlmostEqual(p["red"], 0.20)

    def test_other_blades_untouched(self):
        p = K.passive(fighter("Other"))
        self.assertEqual((p["dodge"], p["red"]), (0.0, 0.0))

    def test_shikai_lasts_five_actions(self):
        E.sk_run(self.st, "a", [])
        x = E._x(self.a)
        self.assertEqual((x["kyoka_shikai_t"], x["kyoka_shikai_cd"]), (KP.SHIKAI_T, KP.SHIKAI_CD))
        self.assertEqual(KP.SHIKAI_T, 6)
        self.assertEqual(KP.SHIKAI_CD - KP.SHIKAI_T, 3)

    def test_illusions_stack_three_times_and_cap_at_65(self):
        E._x(self.a)["kyoka_shikai_t"] = 4
        self._illusion(4)
        self.assertEqual(KP.stacks(self.b), 3)
        self.assertLessEqual(E.bsum(self.b, "miss"), KP.MISS_CAP + 1e-9)

    def test_no_stack_outside_shikai(self):
        self._illusion(2)
        self.assertEqual(KP.stacks(self.b), 0)

    def test_stacks_clear_when_shikai_ends(self):
        E._x(self.a)["kyoka_shikai_t"] = 4
        self._illusion(2)
        self.assertEqual(KP.stacks(self.b), 2)
        E._x(self.a)["kyoka_shikai_t"] = 0
        KP.clear_stacks(self.st)
        self.assertEqual(KP.stacks(self.b), 0)


if __name__ == "__main__":
    unittest.main()
