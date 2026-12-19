"""Dec 19: the Shinigami crowd is spread over the races (service_respec.plan_shinigami_split) and the PvP multipliers stay in range."""
import unittest

from _stubs import import_with_stubs

R = import_with_stubs("service_respec")


class SplitPlan(unittest.TestCase):
    def test_even_spread_and_stayers(self):
        shin = list(range(1, 61))
        plan = R.plan_shinigami_split(shin, {"shinigami": 60, "quincy": 3, "human": 1}, keep={1, 2})
        self.assertNotIn(1, plan)
        self.assertNotIn(2, plan)
        final = {r: 0 for r in R.SPLIT_RACES}
        for r, n in {"quincy": 3, "human": 1}.items():
            final[r] += n
        final["shinigami"] = 2 + sum(1 for u in shin if u not in plan and u not in (1, 2))
        for r in plan.values():
            final[r] += 1
        self.assertLessEqual(max(final.values()) - min(final.values()), 1)
        self.assertNotIn("visored", set(plan.values()))

    def test_deterministic(self):
        a = R.plan_shinigami_split(list(range(30)), {}, keep=set())
        b = R.plan_shinigami_split(list(range(30)), {}, keep=set())
        self.assertEqual(a, b)

    def test_pvp_multipliers_in_range(self):
        import data_race_rules as RR
        for race, ctx in RR.RACE_CONTEXT_DMG.items():
            self.assertTrue(0.6 <= ctx["pvp"] <= 2.1, race)


if __name__ == "__main__":
    unittest.main()
