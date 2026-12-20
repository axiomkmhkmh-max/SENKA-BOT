"""Adaptive Bleach encounter director and loot tuning.

This is a deterministic, local AI-style director: no external model or API key is
required, and the game remains playable if every third-party AI service is down.
It adapts encounter pressure and loot quality from a player's recent PvE results.
"""
from __future__ import annotations

from datetime import datetime, timezone

from database import col
from data_bleach_frontier import frontier_tier, realm_for_location

STYLE_BY_REALM = {
    "seireitei_core": "guardian",
    "rukongai_frontier": "ambusher",
    "academy_grounds": "caster",
    "hueco_desert": "predator",
    "las_noches": "duelist",
    "karakura": "skirmisher",
    "xcution_hideout": "trickster",
    "silbern": "marksman",
    "shadow_territory": "trickster",
    "dangai_precipice": "distorter",
    "muken": "relentless",
    "hell": "tormentor",
    "soul_society": "guardian",
    "hueco_mundo": "predator",
    "wandenreich": "marksman",
    "human_world": "skirmisher",
    "dangai": "distorter",
    "royal_palace": "duelist",
}

STYLE_MODS = {
    "guardian": {"def": 1.10, "dmg": 0.97},
    "ambusher": {"dmg": 1.04, "hoho": 1.12},
    "caster": {"kido": 1.10, "reiatsu": 1.08},
    "predator": {"dmg": 1.07, "crit": 0.02},
    "duelist": {"dmg": 1.04, "def": 1.04},
    "skirmisher": {"hoho": 1.10, "dmg": 1.02},
    "trickster": {"hoho": 1.08, "crit": 0.015},
    "marksman": {"kido": 1.08, "dmg": 1.03},
    "distorter": {"def": 1.05, "kido": 1.05},
    "relentless": {"dmg": 1.08, "hp": 1.08},
    "tormentor": {"dmg": 1.06, "hp": 1.10},
}


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, float(value)))


DAILY_CONDITIONS = (
    {"id": "reishi_bloom", "enemy": 0.98, "loot": 1.12, "xp": 1.05},
    {"id": "hollow_surge", "enemy": 1.05, "loot": 1.05, "xp": 1.08},
    {"id": "spirit_tide", "enemy": 0.97, "loot": 1.05, "xp": 1.10},
    {"id": "quincy_eclipse", "enemy": 1.03, "loot": 1.10, "xp": 1.00},
    {"id": "quiet_reishi", "enemy": 1.00, "loot": 0.98, "xp": 1.02},
)


def realm_condition(realm: str, day: int = None) -> dict:
    """A deterministic realm weather cycle: all players see the same daily condition."""
    if day is None:
        day = datetime.now(timezone.utc).date().toordinal()
    seed = sum((i + 1) * ord(ch) for i, ch in enumerate(str(realm)))
    return dict(DAILY_CONDITIONS[(int(day) + seed) % len(DAILY_CONDITIONS)])


def encounter_director(ch: dict, location: str = None, dungeon: dict = None,
                       rift_affix: str = None) -> dict:
    """Build a bounded encounter profile from recent wins/losses and realm mastery."""
    realm = realm_for_location(location or (ch or {}).get("location"))
    profile = (ch or {}).get("frontier_ai") or {}
    wins = max(0, min(8, int(profile.get("win_streak", 0) or 0)))
    losses = max(0, min(5, int(profile.get("loss_streak", 0) or 0)))
    tier = frontier_tier(ch or {}, realm)
    pressure = _clamp(1.0 + max(0, wins - 2) * 0.012 - losses * 0.018, 0.92, 1.10)
    style = STYLE_BY_REALM.get(realm, "duelist")
    condition = realm_condition(realm)
    loot = _clamp((1.0 + min(0.10, wins * 0.012) + tier * 0.008
                   + (0.035 if rift_affix else 0.0)) * condition["loot"], 0.95, 1.25)
    return {
        "realm": realm, "style": style,
        "enemy_mult": _clamp(pressure * condition["enemy"], 0.90, 1.14),
        "enemy_dmg": _clamp(pressure * condition["enemy"], 0.90, 1.14),
        "loot_mult": loot,
        "xp_mult": float(condition["xp"]),
        "condition": condition["id"],
        "mastery_tier": tier,
        "signal": "recovery" if losses >= 2 else "challenge" if wins >= 4 else "steady",
    }


def apply_enemy_profile(foe: dict, profile: dict) -> dict:
    """Apply the director's realm archetype to the real enemy fighter."""
    style = str((profile or {}).get("style") or "duelist")
    mods = STYLE_MODS.get(style, STYLE_MODS["duelist"])
    foe.setdefault("mods", {})
    foe.setdefault("stats", {})
    for key, value in mods.items():
        if key == "hoho":
            foe["stats"]["hoho"] = float(foe["stats"].get("hoho", 0)) * float(value)
        elif key == "hp":
            foe["max_hp"] = int(foe.get("max_hp", foe.get("hp", 1)) * float(value))
            foe["hp"] = min(int(foe.get("hp", foe["max_hp"]) * float(value)), foe["max_hp"])
        elif key == "crit":
            foe["mods"]["crit"] = float(foe["mods"].get("crit", 0.0)) + float(value)
        else:
            foe["mods"][key] = float(foe["mods"].get(key, 1.0)) * float(value)
    foe["mods"]["dmg"] = float(foe["mods"].get("dmg", 1.0)) * float((profile or {}).get("enemy_dmg", 1.0))
    foe["ai_style"] = style
    return foe


async def record_outcome(uid: int, won: bool) -> None:
    """Persist short outcome streaks; only bounded values influence the director."""
    if won:
        await col("characters").update_one(
            {"user_id": int(uid)},
            {"$inc": {"frontier_ai.win_streak": 1},
             "$set": {"frontier_ai.loss_streak": 0}},
        )
    else:
        await col("characters").update_one(
            {"user_id": int(uid)},
            {"$inc": {"frontier_ai.loss_streak": 1},
             "$set": {"frontier_ai.win_streak": 0}},
        )
