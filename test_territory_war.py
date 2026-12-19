import unittest

from service_territory_war import siege_winner


class TerritorySiegeTests(unittest.TestCase):
    def test_attacker_wins_only_with_higher_score(self):
        self.assertEqual(siege_winner({"attack": 12, "defend": 11}), "attack")

    def test_defender_holds_on_higher_score(self):
        self.assertEqual(siege_winner({"attack": 11, "defend": 12}), "defend")

    def test_tie_does_not_change_ownership(self):
        self.assertEqual(siege_winner({"attack": 12, "defend": 12}), "draw")

    def test_empty_siege_is_a_draw(self):
        self.assertEqual(siege_winner({}), "draw")


if __name__ == "__main__":
    unittest.main()
