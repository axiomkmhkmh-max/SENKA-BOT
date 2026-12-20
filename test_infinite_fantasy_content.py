"""Regression tests for the Infinite Fantasy dungeon and event pack."""
from data_races import DUNGEONS, DUNGEON_ENEMIES
from data_items import DUNGEON_IDS, PLAN, _KEY_START
from data_world import EVENTS, EVENT_KINDS, event_pts
from data_bleach_frontier import realm_for_dungeon


NEW_DUNGEONS = (
    "royal_archive", "shattered_muken", "garganta_maw",
    "wandenreich_catacombs", "soulking_abyss", "primordial_hollow",
)
NEW_EVENTS = (
    "royal_archive_breach", "muken_breakout", "primordial_hunt",
    "quincy_reckoning", "garganta_collapse", "soulking_resonance",
)


def test_all_new_dungeons_have_stages_and_unique_enemy_rosters():
    for dungeon_id in NEW_DUNGEONS:
        assert dungeon_id in DUNGEONS
        assert DUNGEONS[dungeon_id]["stages"] >= 8
        assert dungeon_id in DUNGEON_ENEMIES
        assert len(DUNGEON_ENEMIES[dungeon_id]["enemies"]) >= 3
        assert DUNGEON_ENEMIES[dungeon_id]["boss"]


def test_new_dungeon_keys_are_registered_without_shifting_old_keys():
    assert DUNGEON_IDS[-6:] == list(NEW_DUNGEONS)
    assert _KEY_START["keyu"] == 47
    assert any(row[0] == "keyu" and row[1] == 30 for row in PLAN)
    assert len(DUNGEON_IDS) == 53


def test_new_dungeons_route_to_their_frontier_realms():
    expected = {
        "royal_archive": "royal_palace",
        "shattered_muken": "muken",
        "garganta_maw": "dangai_precipice",
        "wandenreich_catacombs": "silbern",
        "soulking_abyss": "royal_palace",
        "primordial_hollow": "hueco_desert",
    }
    for dungeon_id, realm in expected.items():
        assert realm_for_dungeon(dungeon_id) == realm


def test_new_events_are_selectable_and_award_their_objectives():
    for event_id in NEW_EVENTS:
        assert event_id in EVENTS
        assert event_id in EVENT_KINDS
        assert EVENTS[event_id]["mods"]["drop"] > 1.0
    assert event_pts("royal_archive_breach", "dungeon_clear", "royal_palace") == 6
    assert event_pts("muken_breakout", "elite_win", "muken") == 4
