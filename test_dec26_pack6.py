"""Dec 26, batch 6: pure helper tests (season goals, reputation, group goal, mentor milestones). Nothing here touches Mongo or Telegram."""
import dec26_pack6 as P


def test_goals_are_stable_per_season_and_differ_between_seasons():
    a, b = P.goals_for_season(3), P.goals_for_season(3)
    assert [g["k"] for g in a] == [g["k"] for g in b]
    assert len(a) == P.GOALS_PER_SEASON and len({g["k"] for g in a}) == P.GOALS_PER_SEASON
    seen = {tuple(g["k"] for g in P.goals_for_season(s)) for s in range(1, 15)}
    assert len(seen) > 1


def test_pool_is_well_formed():
    keys = [g["k"] for g in P.POOL]
    assert len(keys) == len(set(keys)) >= P.GOALS_PER_SEASON
    for g in P.POOL:
        assert g["n"] > 0 and g["rep"] > 0 and g["fa"] and g["en"]
    assert all(m in keys for m in P.GG_WEIGHT)   # every group metric is also a goal metric


def test_goal_target_scales_and_never_hits_zero():
    g = P.POOL[0]
    assert P.goal_target(g) == g["n"]
    assert P.goal_target(g, 2.0) == g["n"] * 2
    assert P.goal_target(g, 0.0001) == 1


def test_progress_and_bar():
    assert P.progress_of(None, "x") == 0
    assert P.progress_of({"p": {"x": 4}}, "x") == 4
    assert P.bar(0, 10) == "░" * 10 and P.bar(10, 10) == "█" * 10 and P.bar(99, 10) == "█" * 10
    assert P.bar(5, 0) == "░" * 10


def test_tiers():
    assert P.tier_of(0) == 0 and P.tier_of(29) == 0 and P.tier_of(30) == 1 and P.tier_of(500) == 5 and P.tier_of(9999) == 5
    assert P.claimable_tiers(80, []) == [1, 2]
    assert P.claimable_tiers(80, [1]) == [2]
    assert P.claimable_tiers(80, [1, 2]) == []
    assert P.next_tier_need(0) == 30 and P.next_tier_need(500) is None
    assert len(P.TIER_NAMES) == len(P.REP_TIERS) + 1
    assert P.tier_coins(2, 30, 1.0) > P.tier_coins(1, 30, 1.0)


def test_group_target_grows_with_members_and_is_capped():
    assert P.group_target(None) == P.group_target(1) == P.group_target(3)
    assert P.group_target(10) > P.group_target(3)
    assert P.group_target(500) == P.group_target(P.GG_MEMBER_CAP)
    assert P.group_target(10, 2.0) == 2 * P.group_target(10)


def test_settle_metrics():
    win = {"win": True}
    assert P.metrics_of_settle({}, None) == []
    assert P.metrics_of_settle({}, {"win": False}) == []
    assert P.metrics_of_settle({"dungeon": None}, win) == [("pve", 1)]
    tower = P.metrics_of_settle({"dungeon": {"tower": True}}, win)
    assert ("tower", 1) in tower and ("pve", 1) in tower
    capt = P.metrics_of_settle({"dungeon": {"tower": True}}, {"win": True, "captain": {"floor": 10}})
    assert ("capt", 1) in capt and ("tower", 1) in capt
    assert ("dung", 1) in P.metrics_of_settle({"dungeon": {}}, {"win": True, "dungeon_done": True})


def test_ghost_only_counts_as_a_ghost_win():
    d = {"dungeon": {"ghost": True}}
    assert P.metrics_of_settle(d, {"win": True, "ghost": {"win": True}}) == [("ghost", 1)]
    assert P.metrics_of_settle(d, {"win": False, "ghost": {"win": False}}) == []
    assert P.metrics_of_settle(d, {"win": True, "ghost": {"win": False}}) == []


def test_mentor_milestones():
    assert P.milestone_of(9) == 0 and P.milestone_of(10) == 10 and P.milestone_of(39) == 30
    assert P.mentor_coins(30, 1.0) == 30 * P.MENTOR_COIN_K
    assert P.mentor_coins(30, 2.0, 10) == 600
    assert P.mentor_item(30) and P.mentor_item(60) and not P.mentor_item(10) and not P.mentor_item(0)
