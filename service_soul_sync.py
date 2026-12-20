"""Blade-specific Soul Synchronization: progression, tiers and combat passives.

Progress is earned only after completed victories and is stored on the character,
per selected Zanpakuto. Existing bond, Mastery and Bankai gates remain unchanged.
"""
from database import bump_counter, col
from data_world import day_id

# Cumulative synchronization XP required for tiers 1..5.
SYNC_THRESHOLDS = (0, 100, 300, 700, 1400, 2400)
SYNC_DAILY_CAP = 80
SYNC_ACTION_POINTS = {
    "pve_win": 5,
    "elite_win": 10,
    "dungeon_clear": 16,
    "pvp_win": 12,
    "boss_hit": 8,
}
TIER_NAMES = (
    ("Dormant", "خفته"),
    ("Whisper", "نجوا"),
    ("Resonance", "هم‌آوایی"),
    ("True Name", "نام حقیقی"),
    ("Manifestation", "تجلی"),
    ("Perfect Sync", "همگامی کامل"),
)


def tier_for_xp(xp: int) -> int:
    xp = max(0, int(xp or 0))
    return max(i for i, need in enumerate(SYNC_THRESHOLDS) if xp >= need)


def sync_state(ch: dict) -> dict:
    z = (ch or {}).get("zanpakuto") or {}
    bid = z.get("blade_id")
    record = ((z.get("sync") or {}).get(bid) or {}) if bid else {}
    xp = int(record.get("xp", 0)) if isinstance(record, dict) else int(record or 0)
    tier = tier_for_xp(xp)
    next_xp = SYNC_THRESHOLDS[tier + 1] if tier < 5 else SYNC_THRESHOLDS[-1]
    awakened = bool(record.get("awakened", False)) if isinstance(record, dict) else False
    return {"blade_id": bid, "xp": xp, "tier": tier, "next_xp": next_xp, "awakened": awakened,
            "progress": 100 if tier >= 5 else int((xp - SYNC_THRESHOLDS[tier]) * 100 /
                max(1, next_xp - SYNC_THRESHOLDS[tier]))}


def combat_bonus(tier: int, awakened: bool = False) -> dict:
    """Bounded Soul Sync passives plus the permanent 40% blade awakening bonus."""
    t = max(0, min(5, int(tier)))
    return {"dmg": 0.01 * t + (0.40 if awakened else 0.0), "def": 0.01 * max(0, t - 2),
            "crit": 0.005 * max(0, t - 1),
            "pierce": 0.01 if t >= 5 else 0.0,
            "hidden_unlocked": t >= 3, "awakened": bool(awakened)}


async def awaken_blade(uid: int) -> str:
    """Permanently awaken the selected blade after Bankai and Perfect Sync (Lv.80+)."""
    ch = await col("characters").find_one({"user_id": int(uid)})
    if not ch or ch.get("race") not in ("shinigami", "visored"):
        return "race"
    z = ch.get("zanpakuto") or {}
    bid = z.get("blade_id")
    if not bid or not z.get("bankai") or int(ch.get("level", 0)) < 80:
        return "locked"
    state = sync_state(ch)
    if state["tier"] < 5:
        return "sync"
    path = f"zanpakuto.sync.{bid}.awakened"
    result = await col("characters").update_one(
        {"user_id": int(uid), "zanpakuto.bankai": True, path: {"$ne": True}},
        {"$set": {path: True}})
    if result.modified_count:
        return "ok"
    fresh = await col("characters").find_one({"user_id": int(uid)}, {"zanpakuto": 1}) or {}
    return "already" if sync_state(fresh)["awakened"] else "locked"


def apply_to_fighter(fighter: dict, ch: dict) -> dict:
    state = sync_state(ch)
    z = (ch or {}).get("zanpakuto") or {}
    if (ch or {}).get("race") not in ("shinigami", "visored") or not z.get("shikai") or not state["blade_id"]:
        return fighter
    bonus = combat_bonus(state["tier"], state.get("awakened", False))
    mods = fighter.setdefault("mods", {})
    mods["dmg"] = float(mods.get("dmg", 1.0)) * (1.0 + bonus["dmg"])
    mods["def"] = float(mods.get("def", 1.0)) * (1.0 + bonus["def"])
    mods["crit"] = float(mods.get("crit", 0.0)) + bonus["crit"]
    mods["pierce"] = float(mods.get("pierce", 0.0)) + bonus["pierce"]
    fighter["soul_sync"] = {**state, "hidden_unlocked": bonus["hidden_unlocked"],
                            "awakening_bonus": 0.40 if state.get("awakened") else 0.0}
    return fighter


async def award_for_action(uid: int, action: str) -> dict:
    """Award capped, blade-specific progress for a qualified combat victory."""
    ch = await col("characters").find_one({"user_id": int(uid)})
    if not ch or ch.get("race") not in ("shinigami", "visored"):
        return {"awarded": 0, "tier": 0}
    z = ch.get("zanpakuto") or {}
    bid = z.get("blade_id")
    if not bid or not z.get("shikai"):
        return {"awarded": 0, "tier": 0}
    points = SYNC_ACTION_POINTS.get(action, 0)
    if not points:
        return {"awarded": 0, "tier": sync_state(ch)["tier"]}
    if not await bump_counter(f"soul_sync:{uid}:{day_id()}", points, SYNC_DAILY_CAP):
        return {"awarded": 0, "tier": sync_state(ch)["tier"]}
    path = f"zanpakuto.sync.{bid}.xp"
    await col("characters").update_one({"user_id": int(uid)}, {"$inc": {path: points}})
    fresh = await col("characters").find_one({"user_id": int(uid)}, {"zanpakuto": 1})
    state = sync_state(fresh or {})
    return {"awarded": points, "tier": state["tier"], "xp": state["xp"], "blade_id": bid}


async def award_for_victory(uid: int, doc: dict, outcome: dict = None) -> dict:
    """Translate a settled PvE victory into its progression action."""
    d = (doc or {}).get("dungeon") or {}
    if d.get("war") or d.get("gq") or d.get("tower") or d.get("hog"):
        ch = await col("characters").find_one({"user_id": int(uid)}, {"zanpakuto": 1})
        return {"awarded": 0, "tier": sync_state(ch or {})["tier"]}
    action = "dungeon_clear" if d and int(d.get("stage", 1)) >= int(d.get("total", 1)) else (
        "elite_win" if (doc or {}).get("elite") else "pve_win")
    return await award_for_action(uid, action)
