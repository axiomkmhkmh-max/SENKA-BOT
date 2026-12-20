"""Contract tests for the complete SENKA ability catalogue.

These tests deliberately stay pure: they validate every registered ability type,
its card, bilingual description and the spec vocabulary consumed by engine._ab_run.
They catch silent data additions that the combat engine does not understand.
"""
import math

import data_abilities as AB


# Keep in sync with engine._ab_run, _ab_can and the ability-spec documentation
# at the top of data_abilities.py. These are the only supported per-type keys.
SUPPORTED_SPEC_KEYS = {
    "m", "hits", "hits_rand", "pierce", "charge", "gather", "anyrange",
    "fx", "fx_p", "ls", "recoil", "hpcost", "heal", "cleanse", "shield",
    "hot", "sot", "re", "steal_re", "buff", "debuff", "evade", "shadow",
    "reflect", "dist", "brk", "delay", "trap", "stack", "perm", "low_foe",
    "low_self", "rand_m", "curhp", "miss_self", "combo", "crit_add",
    "cdmg_add", "noguard", "once", "fatigue", "after", "absorb", "copy",
    "rewind", "mask_full", "rel_m", "wpn2", "arr",
}


def _all_types():
    for family, spec in AB.FAMILIES.items():
        for ability in spec.get("types", []):
            yield family, ability


def test_every_family_has_types_and_unique_ids():
    assert AB.FAMILIES
    for family, spec in AB.FAMILIES.items():
        types = spec.get("types") or []
        assert types, family
        ids = [t["id"] for t in types]
        assert len(ids) == len(set(ids)), family


def test_every_type_uses_only_engine_supported_spec_keys():
    unknown = []
    for family, ability in _all_types():
        keys = set((ability.get("spec") or {}).keys())
        for key in sorted(keys - SUPPORTED_SPEC_KEYS):
            unknown.append((family, ability.get("id"), key))
    assert not unknown, f"Ability fields with no combat-engine handler: {unknown}"


def test_every_type_has_valid_card_and_bilingual_description():
    cards = {item["_id"] for item in AB.ABILITY_CARD_ITEMS}
    for family, ability in _all_types():
        assert ability.get("fa") and ability.get("en"), (family, ability.get("id"))
        assert len(ability.get("src") or ()) == 2, (family, ability.get("id"))
        assert AB.card_id(family, ability["id"]) in cards, (family, ability["id"])
        for level in (1, 5, AB.LV_MAX):
            assert AB.describe(ability, level, "fa"), (family, ability["id"], level, "fa")
            assert AB.describe(ability, level, "en"), (family, ability["id"], level, "en")


def test_all_card_ids_are_unique():
    ids = [item["_id"] for item in AB.ABILITY_CARD_ITEMS]
    assert len(ids) == len(set(ids))


def test_type_cost_cooldown_and_rarity_are_in_range():
    for family, ability in _all_types():
        assert 0.0 <= float(ability["cost"]) <= 1.0, (family, ability["id"], "cost")
        assert ability["cd"] is None or int(ability["cd"]) >= 0, (family, ability["id"], "cd")
        assert 0 <= int(ability["rar"]) < len(AB.RARITIES), (family, ability["id"], "rar")


def test_numeric_spec_values_are_finite():
    def walk(value, path):
        if isinstance(value, dict):
            for key, child in value.items():
                walk(child, path + (str(key),))
        elif isinstance(value, (tuple, list)):
            for index, child in enumerate(value):
                walk(child, path + (str(index),))
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            assert math.isfinite(float(value)), path

    for family, ability in _all_types():
        walk(ability.get("spec") or {}, (family, ability["id"]))


def test_core_bleach_families_keep_their_signature_mechanics():
    # A regression guard for the defining mechanics, not a balance assertion.
    assert AB.type_of("cero", "cero")["spec"].get("charge")
    assert AB.type_of("getsuga", "tensho")["spec"].get("gather")
    assert AB.type_of("shunpo", "shunpo")["spec"].get("evade")
    assert AB.type_of("hiren", "hiren")["spec"].get("buff")
    assert AB.type_of("regen", "fast_regen")["spec"].get("heal")
    assert AB.type_of("hierro", "hierro")["spec"].get("buff")
    assert AB.type_of("ginto", "ginto_heal")["spec"].get("heal")
