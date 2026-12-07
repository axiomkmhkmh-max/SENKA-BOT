"""Pure SENKA 3.0 rules. Additive only: no player or legacy world fields are replaced."""
from __future__ import annotations

from dataclasses import dataclass

WORLD_VERSION = 3
DANGER_MIN, DANGER_MAX = 0, 100
RESOURCE_MIN, RESOURCE_MAX = 0, 100
REGION_LINKS = {
    "karakura": ("rukongai", "dangai", "urahara_training"),
    "rukongai": ("karakura", "seireitei", "zaraki_district"),
    "seireitei": ("rukongai", "shinigami_academy", "seireitei_ruins"),
    "hueco_mundo": ("las_noches", "forest_menos", "garganta_tunnel"),
    "las_noches": ("hueco_mundo", "orihime_chamber", "garganta_tunnel"),
    "dangai": ("karakura", "precipice_world", "valley_screams"),
}
REGIONAL_MATERIALS = {
    "karakura": "mat_spirit_glass", "rukongai": "mat_soul_wood", "seireitei": "mat_sekki_stone",
    "hueco_mundo": "mat_hollow_quartz", "las_noches": "mat_white_steel", "dangai": "mat_time_sand",
}
ARCHETYPES = {
    "hunter": {"repeat_resist": 0.08, "guard_at": 0.30, "skill": "pierce"},
    "bulwark": {"repeat_resist": 0.05, "guard_at": 0.55, "skill": "guard"},
    "predator": {"repeat_resist": 0.10, "guard_at": 0.20, "skill": "execute"},
    "trickster": {"repeat_resist": 0.07, "guard_at": 0.35, "skill": "feint"},
}
FACILITIES = {
    "training": {"max": 10, "base": 25000, "material": "mat_soul_wood", "effect": "mastery", "per": 0.01},
    "research": {"max": 10, "base": 30000, "material": "mat_spirit_glass", "effect": "kido", "per": 0.01},
    "recovery": {"max": 10, "base": 22000, "material": "mat_hollow_quartz", "effect": "recovery", "per": 0.03},
    "workshop": {"max": 10, "base": 40000, "material": "mat_white_steel", "effect": "craft_save", "per": 0.02},
    "storage": {"max": 10, "base": 18000, "material": "mat_sekki_stone", "effect": "storage", "per": 10},
    "spiritual": {"max": 10, "base": 45000, "material": "mat_time_sand", "effect": "reiatsu", "per": 0.01},
    "tactical": {"max": 10, "base": 35000, "material": "mat_spirit_glass", "effect": "nemesis", "per": 0.015},
}
SPECIALIZATIONS = {
    "vanguard": {"damage": 0.04, "defense": 0.02},
    "reishi_sage": {"kido": 0.05, "reiatsu": 0.03},
    "shadow_step": {"crit": 0.03, "dodge": 0.02},
    "warden": {"defense": 0.05, "regen": 0.02},
}
RAID_ROLES = ("striker", "warden", "support")
RAID_PHASES = (
    {"hp": 1.00, "telegraph": "spiritual_storm", "need": "support"},
    {"hp": 0.70, "telegraph": "armor_break", "need": "warden"},
    {"hp": 0.35, "telegraph": "annihilation", "need": "striker"},
)


def clamp(v, lo=0.0, hi=100.0): return max(lo, min(hi, v))

def danger_scale(danger: float, corruption: float = 0.0) -> float:
    return round(1.0 + clamp(danger) / 250.0 + clamp(corruption) / 500.0, 4)

def resource_yield(stock: float, danger: float) -> int:
    return max(1, int(1 + clamp(stock) / 30.0 + clamp(danger) / 50.0))

def migration_share(source_danger: float, target_danger: float) -> float:
    return round(clamp((source_danger - target_danger) / 200.0, 0.0, 0.20), 4)

def facility_cost(kind: str, level: int) -> tuple[int, int]:
    f = FACILITIES[kind]; nxt = max(1, level + 1)
    return int(f["base"] * (1.55 ** (nxt - 1))), 2 + nxt * 2

def domain_bonus(facilities: dict) -> dict:
    out = {}
    for k, lv in (facilities or {}).items():
        f = FACILITIES.get(k)
        if f: out[f["effect"]] = out.get(f["effect"], 0) + min(int(lv), f["max"]) * f["per"]
    return out

def adaptive_profile(history: list[str], archetype: str) -> dict:
    """Bounded adaptation from legitimate action names only; never reads private data."""
    last = [str(x)[:16] for x in (history or [])[-20:]]
    top, count = None, 0
    for x in set(last):
        c = last.count(x)
        if c > count: top, count = x, c
    base = ARCHETYPES.get(archetype, ARCHETYPES["hunter"])
    return {"counter": top if count >= 5 else None, "resist": min(0.24, base["repeat_resist"] * max(0, count - 3)),
            "guard_at": base["guard_at"], "skill": base["skill"]}

def raid_phase(hp: int, maximum: int) -> int:
    share = max(0.0, hp / max(1, maximum))
    return 3 if share <= .35 else 2 if share <= .70 else 1
