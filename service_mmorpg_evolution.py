"""Deterministic, bounded rules shared by SENKA's MMORPG systems.
No database writes or player-data migrations belong here.
"""
from __future__ import annotations
import hashlib
import random

ROLE_RULES = {
    "vanguard": {"hp": 1.10, "damage": 0.96, "guard": 1.12},
    "striker": {"hp": 0.97, "damage": 1.06, "guard": 0.96},
    "support": {"hp": 1.02, "damage": 0.96, "guard": 1.04},
    "controller": {"hp": 1.00, "damage": 1.00, "guard": 1.00},
}
ROLE_ALIASES = {"tank": "vanguard", "dps": "striker", "attacker": "striker", "healer": "support", "cc": "controller", "caster": "controller"}
MAX_PARTY_SIZE = 5


def _clamp(value, low, high):
    return max(low, min(high, float(value)))


def stable_seed(*parts):
    raw = "|".join(str(part) for part in parts).encode("utf-8")
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")


def normalize_role(role):
    key = str(role or "").strip().lower()
    key = ROLE_ALIASES.get(key, key)
    return key if key in ROLE_RULES else None


# Party / raid: bounded composition and contribution scoring.
def party_composition(members):
    members = list(members or [])[:MAX_PARTY_SIZE]
    roles = [normalize_role(member.get("role")) for member in members]
    counts = {role: roles.count(role) for role in ROLE_RULES}
    unique = sum(count > 0 for count in counts.values())
    synergy = 1.0 + min(0.06, max(0, unique - 1) * 0.02)
    if counts["vanguard"] and counts["support"]:
        synergy += 0.02
    return {"size": len(members), "roles": counts, "synergy": round(min(1.10, synergy), 4)}


def role_modifiers(role):
    return dict(ROLE_RULES[normalize_role(role) or "controller"])


def contribution_score(stats):
    stats = stats or {}
    return round(
        max(0, float(stats.get("damage", 0)))
        + max(0, float(stats.get("healing", 0))) * 0.75
        + max(0, float(stats.get("mitigation", 0))) * 0.65
        + max(0, float(stats.get("control", 0))) * 0.55
        + max(0, float(stats.get("objectives", 0))) * 1.5, 4,
    )


def contribution_share(all_stats, uid):
    scores = {str(key): contribution_score(value) for key, value in (all_stats or {}).items()}
    total = sum(scores.values())
    return round(scores.get(str(uid), 0) / total, 6) if total else 0.0


def reward_multiplier(share, cleared=True):
    if not cleared:
        return 0.0
    return round(_clamp(0.85 + _clamp(share, 0, 1) * 0.30, 0.85, 1.15), 4)


# Dungeon encounter director. Existing dungeon difficulty remains authoritative;
# this adds only a small, capped pressure modifier and deterministic objectives.
DIFFICULTY_PRESSURE = {"normal": 1.0, "hard": 1.015, "nightmare": 1.03, "abyss": 1.045}
AFFIX_PRESSURE = {"volatile": 0.01, "reinforced": 0.015, "unstable": 0.01,
                  "corrupted": 0.02, "frozen": 0.01, "hungry": 0.015}


def dungeon_profile(dungeon, seed=None):
    data = dungeon or {}
    stage = max(1, int(data.get("stage", 1)))
    total = max(stage, int(data.get("total", stage)))
    difficulty = str(data.get("diff", "normal"))
    pressure = DIFFICULTY_PRESSURE.get(difficulty, 1.0)
    pressure += AFFIX_PRESSURE.get(str(data.get("rift_affix") or ""), 0.0)
    pressure += 0.01 if data.get("elite") else 0.0
    actual_seed = seed if seed is not None else stable_seed(
        data.get("id", "unknown"), stage, total, difficulty, bool(data.get("elite")),
        data.get("rift_affix", ""),
    )
    objective = "boss" if stage == total else random.Random(actual_seed).choice(
        ("purge", "survive", "seal", "hunt_elite")
    )
    return {
        "version": 2, "stage": stage, "total": total, "objective": objective,
        "phase_count": 3 if stage == total else 2,
        "enemy_mult": round(_clamp(pressure, 1.0, 1.05), 4),
        "elite": bool(data.get("elite")), "affix": data.get("rift_affix") or None,
        "seed": int(actual_seed),
    }


def boss_phase(hp_share, phase_count=3):
    hp = _clamp(hp_share, 0, 1)
    count = max(1, min(3, int(phase_count)))
    if count == 1:
        return 1
    if count == 2:
        return 1 if hp > 0.5 else 2
    return 1 if hp > 0.66 else 2 if hp > 0.33 else 3


# Living world / exploration pressure.
def exploration_pressure(threat, stability, region_mastery=0):
    threat = _clamp(threat, 0, 100)
    stability = _clamp(stability, 0, 100)
    mastery = _clamp(region_mastery, 0, 100)
    return {
        "risk_mult": round(_clamp(0.90 + threat / 300 - stability / 700 - mastery / 1200, 0.75, 1.15), 4),
        "discovery_chance": round(_clamp(0.06 + stability / 1200 + mastery / 600 - threat / 2500, 0.03, 0.18), 4),
    }


# Gear / build identity.
def equipment_synergy(tags):
    tags = {str(tag).strip().lower() for tag in (tags or []) if tag}
    rules = {
        "reishi_conductor": ({"reishi", "kido"}, "kido"),
        "blade_dancer": ({"zanpakuto", "speed"}, "dmg"),
        "iron_wall": ({"armor", "guard"}, "def"),
        "hollow_hunter": ({"hollow", "pierce"}, "pierce"),
    }
    active = sorted(name for name, (required, _) in rules.items() if required.issubset(tags))
    bonuses = {"dmg": 0.0, "def": 0.0, "kido": 0.0, "pierce": 0.0}
    for name in active:
        stat = rules[name][1]
        bonuses[stat] = min(0.06, bonuses[stat] + 0.02)
    return {
        "active": active, "count": len(active),
        "bonus": round(sum(bonuses.values()), 4),
        "bonuses": {key: round(value, 4) for key, value in bonuses.items() if value},
    }


# Economy: a small bounded signal, not a direct currency mutation.
def market_pressure(supply, demand):
    supply = max(0, int(supply))
    demand = max(0, int(demand))
    ratio = (demand + 1) / (supply + 1)
    return round(_clamp(1 + (ratio - 1) * 0.08, 0.90, 1.10), 4)


# Guild endgame project aggregation.
def guild_project_progress(contributions, target=10000):
    clean = {str(key): max(0, int(value)) for key, value in (contributions or {}).items()}
    ranked = sorted(clean.items(), key=lambda item: (-item[1], item[0]))
    total = sum(clean.values())
    target = max(1, int(target))
    return {
        "total": total, "contributors": sum(value > 0 for value in clean.values()),
        "top": ranked[:5], "progress": round(min(1.0, total / target), 6),
    }
