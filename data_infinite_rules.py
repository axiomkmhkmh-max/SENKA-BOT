"""Pure rules shared by SENKA 3.0 services. No I/O and no schema ownership.
These helpers extend the existing combat, guild, world-event and economy systems.

Schema and bonus tables are owned by ``data_infinite_world``. Nothing in this module
defines a second copy of them: specialization bonuses are read from there, so a value
can never drift between the rules layer and the service layer.
"""
from __future__ import annotations
from collections import Counter

from data_infinite_world import SPECIALIZATIONS, specialization_mods

AI_REPEAT_CAP = 0.24
INFLATION_TARGET = 1_000_000
RAID_ROLE_MULT = {"striker": 1.00, "guardian": 0.82, "warden": 0.82, "support": 0.72}
RAID_ACTION_ROLE = {"strike": "striker", "guard": "guardian", "support": "support"}


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def ai_profile(history, archetype="hunter", hp_share=1.0, telegraph=False):
    """Server-authoritative, bounded adaptation from legitimate action history only."""
    hist = [str(x) for x in (history or [])[-12:] if x]
    common, count = (Counter(hist).most_common(1)[0] if hist else (None, 0))
    repeat = clamp(max(0, count - 2) * 0.04, 0.0, AI_REPEAT_CAP)
    if telegraph:
        action = "guard"
    elif hp_share <= 0.25 and archetype in ("hunter", "trickster"):
        action = "guard"
    elif archetype == "bulwark" and hp_share <= 0.55:
        action = "guard"
    elif archetype == "predator" and hp_share <= 0.35:
        action = "execute"
    else:
        action = "pierce" if common in ("df", "guard") else "strike"
    return {"action": action, "counter": common, "resist": repeat}


def regional_price_multiplier(stock, danger, minted=0, burned=0):
    """Bounded scarcity/inflation signal; never rewrites existing market prices."""
    scarcity = (50.0 - clamp(float(stock), 0.0, 100.0)) / 250.0
    danger_part = clamp(float(danger), 0.0, 100.0) / 500.0
    net = max(0, int(minted) - int(burned))
    inflation = min(0.15, net / max(1, INFLATION_TARGET) * 0.05)
    return round(clamp(1.0 + scarcity + danger_part + inflation, 0.80, 1.50), 3)


def raid_contribution(action, amount, role):
    amount = max(0, int(amount))
    expected = RAID_ACTION_ROLE.get(action)
    role_mult = RAID_ROLE_MULT.get(role, 0.65)
    synergy = 1.15 if expected == role else 0.90
    return max(0, int(amount * role_mult * synergy))


def raid_reward_pool(total_contribution, phase, difficulty=1):
    total = max(0, int(total_contribution))
    diff = clamp(int(difficulty), 1, 5)
    phase = clamp(int(phase), 1, 3)
    return min(2_000_000, 5_000 * diff * phase + total // 5)


def specialization_bonus(key):
    """The ONE specialization table (data_infinite_world.SPECIALIZATIONS), copied per call."""
    return specialization_mods(key)


def specialization_names():
    return tuple(SPECIALIZATIONS)


def guild_contract_goal(kind, tier):
    base = {"expedition": 20, "raid": 40, "purify": 30}.get(kind, 20)
    return base * clamp(int(tier), 1, 5)


def guild_contract_reward(kind, tier):
    tier = clamp(int(tier), 1, 5)
    return {"gxp": 250 * tier, "coins": 2_500 * tier,
            "material": 1 + tier // 2, "kind": kind}


def endgame_tier(level, nemesis_evo=0, raid_clears=0):
    score = max(0, int(level) - 250) // 25 + int(nemesis_evo) + int(raid_clears) // 3
    return clamp(1 + score // 3, 1, 10)
