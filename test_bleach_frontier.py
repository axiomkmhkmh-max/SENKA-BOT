from data_bleach_frontier import DISCIPLINES, discipline_available, discipline_mods


def test_bleach_disciplines_have_distinct_live_modifiers():
    assert set(DISCIPLINES) == {"zanjutsu", "kido", "hakuda", "hoho", "reiatsu"}
    assert discipline_mods({"bleach_discipline": "zanjutsu"}) == {"dmg": 0.08}
    assert discipline_mods({"bleach_discipline": "kido"}) == {"kido": 0.12}
    assert discipline_mods({"bleach_discipline": "hakuda"}) == {"hp": 0.10, "def": 0.03}
    assert discipline_mods({"bleach_discipline": "hoho"}) == {"dodge": 0.06}
    assert discipline_mods({"bleach_discipline": "reiatsu"}) == {"reiatsu": 0.10}
    assert discipline_mods({}) == {}


def test_bleach_discipline_unlock_gate():
    assert not discipline_available({"level": 24})
    assert discipline_available({"level": 25})


from data_bleach_frontier import (
    frontier_combat_bonus, frontier_enemy_mult, frontier_forge_bonus,
    frontier_market_discount, frontier_tier, realm_for_location, realm_for_dungeon, convergence_bonus,
)


def test_bleach_realm_mastery_is_location_specific_and_bounded():
    ch = {"location": "seireitei", "frontier": {"soul_society": {"points": 280}, "hueco_mundo": {"points": 60}}}
    assert realm_for_location("seireitei") == "soul_society"
    assert realm_for_location("las_noches") == "hueco_mundo"
    assert realm_for_dungeon("quincy_fort") == "wandenreich"
    assert realm_for_dungeon("hueco_sands") == "hueco_mundo"
    assert realm_for_dungeon("dangai_rift") == "dangai"
    assert realm_for_dungeon("palace_trial") == "royal_palace"
    assert frontier_tier(ch, "soul_society") == 4
    assert frontier_tier(ch, "hueco_mundo") == 2
    assert frontier_combat_bonus(ch) == {"dmg": 0.06, "def": 0.04, "tier": 4, "realm": "soul_society"}
    assert frontier_combat_bonus(ch, "hueco_mundo") == {"dmg": 0.03, "def": 0.02, "tier": 2, "realm": "hueco_mundo"}
    assert frontier_enemy_mult(ch) == 0.90
    assert frontier_market_discount(ch) == 0.04
    assert frontier_forge_bonus(ch) == 0.06


def test_bleach_rift_affixes_are_complete_and_persistent_data():
    from data_bleach_frontier import RIFT_AFFIXES, rift_affix
    assert set(RIFT_AFFIXES) == {"garganta", "reishi_storm", "hollow_tide", "quincy_seal", "zanpakuto_echo"}
    for key in RIFT_AFFIXES:
        affix = rift_affix(key)
        assert affix["enemy"] >= 1.0
        assert affix["drop"] >= 1.0
        assert affix["xp"] >= 1.0
    assert rift_affix("missing") == {}


def test_bleach_convergence_is_permanent_and_opt_in():
    assert convergence_bonus({"bleach_convergence": True}) == {"dmg": 0.05, "reiatsu": 0.05}
    assert convergence_bonus({}) == {}
