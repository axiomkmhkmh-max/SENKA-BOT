from data_divine import CATEGORIES, DIVINE_ITEMS, DIVINE_BY_ID
from data_divine import _make as _make_divine

def test_divine_catalog_has_twenty_items_per_family():
    assert len(DIVINE_ITEMS) == 260
    for category, _fa, _en in CATEGORIES:
        assert sum((x["subtype"] == category) if category in ("ring", "necklace") else (x["category"] == category) for x in DIVINE_ITEMS) == 20

def test_divine_ids_are_unique_and_not_tradeable():
    ids = [x["_id"] for x in DIVINE_ITEMS]
    assert len(ids) == len(set(ids))
    assert all(x["rarity"] == "Divine" and x["tradeable"] is False for x in DIVINE_ITEMS)

def test_divine_item_has_real_native_effect_and_power_metadata():
    assert all(x.get("effect") and x.get("divine_power") and x.get("desc_fa") and x.get("desc_en") for x in DIVINE_ITEMS)

def test_divine_forge_requirements_scale_with_item_rank():
    from service_divine import requirements
    low = requirements(DIVINE_ITEMS[0])
    high = requirements(DIVINE_ITEMS[-1])
    assert high["level"] > low["level"]
    assert high["wins"] > low["wins"]
    assert high["coins"] > low["coins"]


def test_divine_weapon_family_has_twenty_unique_blades():
    from data_weapons import DIVINE_WEAPONS
    assert len(DIVINE_WEAPONS) == 20
    assert len({x["_id"] for x in DIVINE_WEAPONS}) == 20
    assert all(x["rarity"] == "Divine" and x["tradeable"] is False for x in DIVINE_WEAPONS)
