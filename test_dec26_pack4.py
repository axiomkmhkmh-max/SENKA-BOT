"""Dec 26 batch 4: pure checks of the NPC teammates and the captain trials (no MongoDB / Telegram)."""
import unittest

import dec26_pack4 as P

CHARS = {
    "a": {"rarity": "Mythic", "role": "attacker", "name_fa": "الف", "name_en": "A"},
    "b": {"rarity": "Common", "role": "tank", "name_fa": "ب", "name_en": "B"},
    "c": {"rarity": "Epic", "role": "support", "name_fa": "ج", "name_en": "C"},
    "d": {"rarity": "Rare", "role": "caster", "name_fa": "د", "name_en": "D"},
}


class Slots(unittest.TestCase):
    def test_recent_others_ignores_self_and_old(self):
        rp = {"1": {"t": 990}, "2": {"t": 950}, "3": {"t": 100}, "4": {}}
        self.assertEqual(P.recent_others(rp, 1, 1000), 1)       # only "2" is recent and not me
        self.assertEqual(P.recent_others(rp, 9, 1000), 2)
        self.assertEqual(P.recent_others(None, 1, 1000), 0)

    def test_slots_shrink_as_players_arrive(self):
        self.assertEqual([P.ally_slots(o, 3) for o in range(5)], [3, 2, 1, 0, 0])

    def test_slots_never_exceed_party_or_cap(self):
        self.assertEqual(P.ally_slots(0, 1), 1)
        self.assertEqual(P.ally_slots(0, 5, below=9, cap=2), 2)
        self.assertEqual(P.ally_slots(0, 0), 0)


class Damage(unittest.TestCase):
    def team(self, *ids):
        return P.pick_roster(list(ids), {i: 1 for i in CHARS}, [], CHARS)

    def test_attacker_beats_tank_and_rarity_counts(self):
        self.assertGreater(P.ally_share("Mythic", "attacker", 1), P.ally_share("Mythic", "tank", 1))
        self.assertGreater(P.ally_share("Epic", "caster", 1), P.ally_share("Common", "caster", 1))

    def test_stars_and_level_raise_the_share(self):
        self.assertGreater(P.ally_share("Rare", "attacker", 10), P.ally_share("Rare", "attacker", 1))
        self.assertGreater(P.ally_share("Rare", "attacker", 3), P.ally_share("Rare", "attacker", 2))

    def test_total_capped_at_share_of_the_hit(self):
        owned = {"a": 10, "c": 10, "d": 10}
        team = P.pick_roster(["a", "c", "d"], owned, [], CHARS)
        hits = P.ally_hits(team, 10000)
        self.assertLessEqual(sum(d for _, d in hits), int(10000 * P.ALLY_TOTAL_CAP))
        self.assertTrue(all(d >= 0 for _, d in hits))

    def test_small_team_not_capped(self):
        team = self.team("b")
        hits = P.ally_hits(team, 10000)
        self.assertEqual(hits[0][1], int(10000 * P.ally_share("Common", "tank", 1)))

    def test_zero_damage_and_k(self):
        self.assertEqual(sum(d for _, d in P.ally_hits(self.team("a"), 0)), 0)
        self.assertEqual(sum(d for _, d in P.ally_hits(self.team("a"), 1000, k=0)), 0)

    def test_never_the_killing_blow(self):
        hits = [({"id": "x"}, 600), ({"id": "y"}, 600)]
        out = P.fit_to_hp(hits, 500)
        self.assertLessEqual(sum(d for _, d in out), 499)
        self.assertEqual(P.fit_to_hp(hits, 5000), hits)
        self.assertEqual(sum(d for _, d in P.fit_to_hp(hits, 1)), 0)

    def test_heal_only_tank_and_support_and_capped(self):
        self.assertEqual(P.heal_share(self.team("a", "d")), 0.0)
        self.assertGreater(P.heal_share(self.team("b", "c")), 0.0)
        many = [{"role": "tank"}] * 10
        self.assertEqual(P.heal_share(many), P.HEAL_CAP)


class Roster(unittest.TestCase):
    def test_party_first_and_dispatch_away(self):
        owned = {"a": 1, "b": 2, "c": 1}
        self.assertEqual([m["id"] for m in P.pick_roster(["b", "c"], owned, [], CHARS)], ["b", "c"])
        self.assertEqual([m["id"] for m in P.pick_roster(["b", "c"], owned, ["b"], CHARS)], ["c"])

    def test_not_owned_party_member_is_skipped(self):
        self.assertEqual([m["id"] for m in P.pick_roster(["d", "b"], {"b": 1}, [], CHARS)], ["b"])

    def test_no_party_falls_back_to_strongest(self):
        owned = {"a": 1, "b": 5, "c": 1, "d": 1}
        got = [m["id"] for m in P.pick_roster([], owned, [], CHARS)]
        self.assertEqual(got[0], "a")
        self.assertEqual(got[-1], "b")

    def test_nothing_owned(self):
        self.assertEqual(P.pick_roster([], {}, [], CHARS), [])

    def test_popup_line_is_short(self):
        line = P.ally_line("en", 3, 1234567, lambda v, lang: str(v))
        self.assertLess(len(line), 40)


class Captains(unittest.TestCase):
    def test_only_every_tenth_floor(self):
        self.assertEqual([f for f in range(1, 61) if P.is_captain_floor(f)], [10, 20, 30, 40, 50, 60])
        self.assertFalse(P.is_captain_floor(0))
        self.assertIsNone(P.captain_for(15))

    def test_rotation_and_wrap(self):
        names = [P.captain_for(10 * i)[0] for i in range(1, len(P.CAPTAINS) + 2)]
        self.assertEqual(names[0], "senbonzakura")
        self.assertEqual(names[len(P.CAPTAINS)], names[0])
        self.assertEqual(len(set(names[:len(P.CAPTAINS)])), len(P.CAPTAINS))

    def test_unknown_blades_are_skipped(self):
        self.assertEqual(P.captain_for(10, known={"zanka_no_tachi"})[0], "zanka_no_tachi")
        self.assertIsNone(P.captain_for(10, known=set()))

    def test_boost_grows_and_caps(self):
        a, b, c = P.captain_boost(10), P.captain_boost(50), P.captain_boost(5000)
        self.assertGreater(b["dmg"], a["dmg"])
        self.assertGreater(b["hp"], a["hp"])
        self.assertEqual(c, {"dmg": 1.8, "hp": 3.0})

    def test_points_grow_and_cap(self):
        self.assertEqual(P.captain_points(10), 40)
        self.assertEqual(P.captain_points(30), 60)
        self.assertEqual(P.captain_points(10000), P.CAPTAIN_PTS_CAP)
        self.assertEqual(P.captain_points(10, base=100), 100)

    def test_result_lines_both_languages(self):
        c = {"floor": 10, "fa": "الف", "en": "Byakuya", "pts": 40, "item": "x"}
        for lang in ("fa", "en"):
            t = P.captain_lines(lang, c, iname=lambda i, l: "ITEM", fnum=lambda v, l: str(v))
            self.assertIn("40", t)
            self.assertIn("ITEM", t)
        none = P.captain_lines("en", dict(c, pts=0, item=None))
        self.assertNotIn("+0", none)

    def test_header(self):
        self.assertIn("Byakuya", P.captain_header("en", P.CAPTAINS[0], 10))
        self.assertIn("10", P.captain_header("fa", P.CAPTAINS[0], 10))


if __name__ == "__main__":
    unittest.main()
