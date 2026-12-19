"""Dec 26, batch 5: the counterplay ability types. Pure data tests: nothing here touches Mongo, Telegram or the engine loop."""
import data_abilities as AB
import data_abilities_pack2 as P2

NEW = [(fam, t["id"]) for fam, lst in P2.COUNTER_TYPES.items() for t in lst]


def test_new_types_are_in_their_families():
    assert NEW, "batch 5 must add at least one type"
    for fam, tid in NEW:
        assert AB.type_of(fam, tid) is not None, (fam, tid)


def test_ids_unique_inside_every_family():
    for fam, F in AB.FAMILIES.items():
        ids = [t["id"] for t in F["types"]]
        assert len(ids) == len(set(ids)), fam


def test_every_new_type_has_a_card():
    cards = {c["_id"] for c in AB.ABILITY_CARD_ITEMS}
    for fam, tid in NEW:
        assert AB.card_id(fam, tid) in cards
    assert len(cards) == len(AB.ABILITY_CARD_ITEMS)   # no id clash with an old card


def test_cards_are_race_locked_to_the_family_races():
    for fam, tid in NEW:
        card = next(c for c in AB.ABILITY_CARD_ITEMS if c["_id"] == AB.card_id(fam, tid))
        assert card["races"] == AB.races_of_family(fam)
        assert card["races"]


def test_shape_and_ranges():
    for fam, tid in NEW:
        t = AB.type_of(fam, tid)
        assert set(t) >= {"id", "fa", "en", "src", "rar", "cost", "cd", "gate", "spec"}
        assert 0 <= t["rar"] < len(AB.RARITIES)
        assert 0.05 <= t["cost"] <= 0.25 and 3 <= t["cd"] <= 7
        assert len(t["src"]) == 2 and all(isinstance(s, str) and s for s in t["src"])


def test_behind_moves_only_answer_plain_strikes():
    for fam, tid in ("shunpo", "ura_step"), ("hiren", "hiren_behind"):
        e = AB.type_of(fam, tid)["spec"]["evade"]
        assert not e.get("all"), "abilities must get through: that is the answer to this move"
        assert e["n"] == 1 and e["p"] == 1.0 and e["c"] > 1.6   # a bigger counter than Kageuchi, which stops everything


def test_mines_are_plain_traps_with_no_gate_and_weaker_than_sprenger():
    sprenger = AB.type_of("lblade", "sprenger")["spec"]["trap"]
    for fam, tid in ("shunpo", "bakudo_mine"), ("lblade", "reishi_mine"):
        t = AB.type_of(fam, tid)
        assert t["gate"] is None
        assert 0 < t["spec"]["trap"] < sprenger
        assert not t["spec"].get("root") and not t["spec"].get("fx"), "nothing may lock the gap: that is the answer to a mine"


def test_the_answer_is_written_on_the_card():
    for fam, tid in NEW:
        fa, en = AB.type_of(fam, tid)["src"]
        assert "جواب" in fa and "answer" in en


def test_descriptions_render_in_both_languages():
    for fam, tid in NEW:
        t = AB.type_of(fam, tid)
        for lv in (1, 5, 10):
            for lang in ("fa", "en"):
                assert AB.describe(t, lv, lang)


def test_old_types_are_untouched():
    for fam, tid in (("shunpo", "shunpo"), ("shunpo", "kageuchi"), ("shunpo", "reiatsu_clash"), ("lblade", "sprenger"),
                     ("arrow", "sch_explode"), ("hierro", "segunda_rend")):
        assert AB.type_of(fam, tid) is not None, (fam, tid)
