"""SENKA 4.0 pure rules.

This module contains only verified identifiers imported from the authoritative game
catalogues. Player-facing text belongs to locale modules. Persistent logic belongs
to services. Keeping this layer pure makes balance rules deterministic and testable.
"""
from __future__ import annotations

from data_infinite_world import COMBAT_MOD_CAP, SPECIALIZATIONS
from data_zanpakuto import BLADE_STAGES

# Reiatsu Mastery extends the existing permanent specialization, rather than
# introducing a second specialization system. Existing ids remain unchanged.
MASTERY_PATH_BY_SPECIALIZATION = {
    "vanguard": "destruction",
    "warden": "suppression",
    "shadow_step": "perception",
    "reishi_sage": "domination",
}
MASTERY_SPECIALIZATION_BY_PATH = {v: k for k, v in MASTERY_PATH_BY_SPECIALIZATION.items()}
MASTERY_PATHS = tuple(MASTERY_SPECIALIZATION_BY_PATH)
MASTERY_MAX_TIER = 5
MASTERY_TIER_XP = (0, 100, 300, 700, 1500, 3000)
MASTERY_UPGRADE_COINS = (0, 5_000, 15_000, 40_000, 90_000, 180_000)
MASTERY_MOD_CAP = min(0.12, COMBAT_MOD_CAP)

# Each path has a different tactical identity. Values are cumulative at a tier
# and are merged through data_infinite_world.cap_combat_mods.
MASTERY_MODS = {
    "destruction": (
        {}, {"damage": .02}, {"damage": .04, "crit": .01},
        {"damage": .06, "crit": .02}, {"damage": .09, "crit": .02},
        {"damage": .12, "crit": .03},
    ),
    "suppression": (
        {}, {"defense": .02}, {"defense": .04, "debuff": .01},
        {"defense": .06, "debuff": .02}, {"defense": .09, "debuff": .03},
        {"defense": .12, "debuff": .04},
    ),
    "perception": (
        {}, {"dodge": .01}, {"dodge": .02, "crit": .01},
        {"dodge": .04, "crit": .02}, {"dodge": .06, "crit": .03},
        {"dodge": .08, "crit": .04},
    ),
    "domination": (
        {}, {"kido": .02}, {"kido": .04, "reiatsu": .01},
        {"kido": .06, "reiatsu": .02}, {"kido": .09, "reiatsu": .03},
        {"kido": .12, "reiatsu": .04},
    ),
}

# Resonance may only address blades already present in the authoritative roster.
RESONANCE_BLADE_IDS = frozenset(BLADE_STAGES)


def mastery_tier(xp: int) -> int:
    xp = max(0, int(xp or 0))
    return max(i for i, threshold in enumerate(MASTERY_TIER_XP) if xp >= threshold)


def mastery_path(specialization: str | None) -> str | None:
    return MASTERY_PATH_BY_SPECIALIZATION.get(specialization)


def mastery_mods(specialization: str | None, tier: int) -> dict:
    path = mastery_path(specialization)
    if not path:
        return {}
    tier = max(0, min(MASTERY_MAX_TIER, int(tier or 0)))
    return {k: round(max(-MASTERY_MOD_CAP, min(MASTERY_MOD_CAP, float(v))), 4)
            for k, v in MASTERY_MODS[path][tier].items()}


def mastery_upgrade_cost(tier: int) -> int | None:
    tier = max(0, int(tier or 0))
    return None if tier >= MASTERY_MAX_TIER else MASTERY_UPGRADE_COINS[tier + 1]


def mastery_can_upgrade(xp: int, tier: int) -> bool:
    tier = max(0, int(tier or 0))
    return tier < MASTERY_MAX_TIER and max(0, int(xp or 0)) >= MASTERY_TIER_XP[tier + 1]


def validate_catalog_ids() -> bool:
    """Import-time/test invariant: every configured id exists upstream."""
    return (set(MASTERY_PATH_BY_SPECIALIZATION) <= set(SPECIALIZATIONS)
            and RESONANCE_BLADE_IDS == frozenset(BLADE_STAGES))
