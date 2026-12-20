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
