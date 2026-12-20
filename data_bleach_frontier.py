"""Bleach-native progression and frontier modifiers layered onto SENKA's existing world/combat systems."""
DISCIPLINES = {
    "zanjutsu": {"fa": "راه شمشیر — زانجوتسو", "en": "Blade Path — Zanjutsu", "desc_fa": "قدرت ضربات تیغه را افزایش می‌دهد.", "desc_en": "Strengthens direct blade damage.", "mods": {"dmg": 0.08}},
    "kido": {"fa": "راه کیدو", "en": "Kidō Path", "desc_fa": "قدرت تکنیک‌های کیدو را افزایش می‌دهد.", "desc_en": "Strengthens Kidō techniques.", "mods": {"kido": 0.12}},
    "hakuda": {"fa": "راه مبارزه تن‌به‌تن — هاکودا", "en": "Hand-to-Hand Path — Hakuda", "desc_fa": "سلامتی و دفاع را تقویت می‌کند.", "desc_en": "Improves health and defence.", "mods": {"hp": 0.10, "def": 0.03}},
    "hoho": {"fa": "راه گام — هوهو", "en": "Flash-Step Path — Hohō", "desc_fa": "احتمال جاخالی‌دادن را افزایش می‌دهد.", "desc_en": "Improves the chance to evade.", "mods": {"dodge": 0.06}},
    "reiatsu": {"fa": "راه ریهاتسو — فشار روحی", "en": "Reiatsu Path — Spiritual Pressure", "desc_fa": "ذخیره ریهاتسو را افزایش می‌دهد.", "desc_en": "Increases the Reiatsu pool.", "mods": {"reiatsu": 0.10}},
}
DISCIPLINE_LEVEL = 25
DISCIPLINE_CHANGE_COST = 25000

REGION_BY_LOCATION = {
    "soul_society": "soul_society", "seireitei": "soul_society", "rukongai": "soul_society",
    "zaraki_district": "soul_society", "kusajishi_district": "soul_society", "sokyoku_hill": "soul_society",
    "shinigami_academy": "soul_society", "inuzuri": "soul_society", "senzaikyu": "soul_society",
    "maggot_nest": "soul_society", "seireitei_gate": "soul_society", "kuchiki_manor": "soul_society",
    "research_institute": "soul_society", "relief_station": "soul_society", "captains_hall": "soul_society",
    "seireitei_ruins": "soul_society", "urahara_training": "soul_society", "muken": "soul_society",
    "hueco_mundo": "hueco_mundo", "las_noches": "hueco_mundo", "forest_menos": "hueco_mundo",
    "valley_screams": "hueco_mundo", "garganta_tunnel": "hueco_mundo", "las_noches_throne": "hueco_mundo",
    "jigoku": "hueco_mundo", "orihime_chamber": "hueco_mundo", "hogyoku_chamber": "hueco_mundo",
    "bount_mansion": "hueco_mundo", "visored_warehouse": "hueco_mundo",
    "wandenreich": "wandenreich", "silbern_palace": "wandenreich", "schatten_bereich": "wandenreich",
    "sternritter_hall": "wandenreich",
    "karakura": "human_world", "fake_karakura": "human_world", "riverbank": "human_world",
    "kurosaki_clinic": "human_world", "karakura_high": "human_world", "urahara_shop": "human_world",
    "shiba_estate": "human_world", "junrinan": "human_world", "xcution_hideout": "human_world",
    "dangai": "dangai", "precipice_world": "dangai",
    "royal_palace": "royal_palace", "soul_king": "royal_palace", "zero_division_hall": "royal_palace",
}
REALMS = {
    "soul_society": {"fa": "سول‌سوسایتی", "en": "Soul Society", "thresholds": (0, 20, 60, 140, 280)},
    "hueco_mundo": {"fa": "هوئکو موندو", "en": "Hueco Mundo", "thresholds": (0, 20, 60, 140, 280)},
    "wandenreich": {"fa": "وندن‌رایش", "en": "Wandenreich", "thresholds": (0, 20, 60, 140, 280)},
    "human_world": {"fa": "دنیای زندگان", "en": "World of the Living", "thresholds": (0, 20, 60, 140, 280)},
    "dangai": {"fa": "دنگای", "en": "Dangai", "thresholds": (0, 20, 60, 140, 280)},
    "royal_palace": {"fa": "قلمرو سلطنتی", "en": "Royal Realm", "thresholds": (0, 20, 60, 140, 280)},
}
FRONTIER_POINTS = {"explore": 1, "pve_win": 1, "elite_win": 2, "dungeon_clear": 4, "boss_hit": 1}
FRONTIER_DAILY_CAP = 30
RIFT_AFFIXES = {
    "garganta": {"fa": "ناپایداری گارگانتا", "en": "Garganta Instability", "enemy": 1.18, "drop": 1.25, "xp": 1.08},
    "reishi_storm": {"fa": "طوفان ریشی", "en": "Reishi Storm", "enemy": 1.12, "drop": 1.12, "xp": 1.22},
    "hollow_tide": {"fa": "موج هالوها", "en": "Hollow Tide", "enemy": 1.20, "drop": 1.30, "xp": 1.10},
    "quincy_seal": {"fa": "مهر کوئینسی", "en": "Quincy Seal", "enemy": 1.15, "drop": 1.18, "xp": 1.16},
    "zanpakuto_echo": {"fa": "پژواک زانپاکتو", "en": "Zanpakutō Echo", "enemy": 1.22, "drop": 1.22, "xp": 1.14},
}
RIFT_DAILY_RUNS = 2
CONVERGENCE_LEVEL = 190
CONVERGENCE_COST = 1_500_000


def discipline_mods(ch: dict) -> dict:
    spec = DISCIPLINES.get((ch or {}).get("bleach_discipline"))
    return dict(spec["mods"]) if spec else {}


def discipline_available(ch: dict) -> bool:
    return bool(ch) and int(ch.get("level", 1)) >= DISCIPLINE_LEVEL


def realm_for_location(location: str) -> str:
    key = str(location or "")
    if key in REALMS:
        return key
    return REGION_BY_LOCATION.get(key, "soul_society")


def realm_for_dungeon(dungeon_id: str) -> str:
    key = str(dungeon_id or "").lower()
    if any(x in key for x in ("quincy", "silbern", "schatten", "sternritter")):
        return "wandenreich"
    if any(x in key for x in ("hollow", "menos", "noches", "espada", "vasto", "hueco", "valley", "jigoku", "hogyoku", "bount")):
        return "hueco_mundo"
    if any(x in key for x in ("karakura", "riverbank", "clinic", "fullbring")):
        return "human_world"
    if any(x in key for x in ("dangai", "precipice", "garganta")):
        return "dangai"
    if any(x in key for x in ("palace", "zero", "soulking", "reioukyuu")):
        return "royal_palace"
    return "soul_society"


def frontier_points(ch: dict, realm: str) -> int:
    return max(0, int((((ch or {}).get("frontier") or {}).get(realm) or {}).get("points", 0)))


def frontier_tier(ch: dict, realm: str) -> int:
    points = frontier_points(ch, realm)
    return max(i for i, gate in enumerate(REALMS.get(realm, REALMS["soul_society"])["thresholds"]) if points >= gate)


def frontier_combat_bonus(ch: dict, realm_override: str = None) -> dict:
    realm = realm_for_location(realm_override or (ch or {}).get("location"))
    tier = frontier_tier(ch, realm)
    return {"dmg": tier * 0.015, "def": tier * 0.01, "tier": tier, "realm": realm}


def frontier_enemy_mult(ch: dict, location: str = None) -> float:
    realm = realm_for_location(location or (ch or {}).get("location"))
    return max(0.90, 1.0 - frontier_tier(ch, realm) * 0.025)


def frontier_market_discount(ch: dict) -> float:
    realm = realm_for_location((ch or {}).get("location"))
    return min(0.04, frontier_tier(ch, realm) * 0.01)


def frontier_forge_bonus(ch: dict) -> float:
    realm = realm_for_location((ch or {}).get("location"))
    return min(0.06, frontier_tier(ch, realm) * 0.015)


def convergence_bonus(ch: dict) -> dict:
    return {"dmg": 0.05, "reiatsu": 0.05} if (ch or {}).get("bleach_convergence") else {}


def rift_affix(key: str) -> dict:
    return dict(RIFT_AFFIXES.get(key) or {})
