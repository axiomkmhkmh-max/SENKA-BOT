"""SENKA 4.0 — The Living Souls: pure rules (no I/O, no DB, no aiogram).
Additive only: extends existing stat structures, existing collections and existing
combat modifiers. No field or collection defined here duplicates anything in
data_infinite_world.py, data_world.py or data_races.py.
"""
from __future__ import annotations
import math
from typing import Optional

# ===========================================================================
# 1. REIATSU MASTERY  (Section 6)
# Stored on characters as reiatsu_mastery: {path: str, tier: int, xp: int}
# 4 paths, each with 5 tiers, each tier has passives that stack additively.
# Hard cap: no single bonus from this system > REIATSU_MOD_CAP.
# ===========================================================================
REIATSU_MOD_CAP = 0.12   # max per modifier from this system

# Tier XP thresholds (cumulative mastery XP per path level)
REIATSU_TIER_XP = [0, 100, 300, 700, 1500, 3000]

REIATSU_PATHS = {
    "destruction": {
        "name_fa": "تخریب",
        "name_en": "Destruction",
        "desc_fa": "مسیر آفند؛ آسیب انفجاری و تعامل با ضربات ویژه.",
        "desc_en": "Offensive path; burst damage and special-attack interactions.",
        "tiers": [
            {"name_fa": "جرقه",     "name_en": "Spark",    "dmg": 0.02, "crit": 0.01},
            {"name_fa": "شعله",     "name_en": "Flame",    "dmg": 0.03, "crit": 0.02},
            {"name_fa": "انفجار",   "name_en": "Burst",    "dmg": 0.04, "crit": 0.02, "pierce": 0.02},
            {"name_fa": "طوفان",    "name_en": "Storm",    "dmg": 0.05, "crit": 0.03, "pierce": 0.03},
            {"name_fa": "نابودگر",  "name_en": "Annihilate","dmg": 0.06, "crit": 0.04, "pierce": 0.04, "overdrive_boost": 0.10},
        ],
    },
    "suppression": {
        "name_fa": "فشار",
        "name_en": "Suppression",
        "desc_fa": "دبافی دشمن، اختلال در ریاتسو و فشار دفاعی.",
        "desc_en": "Enemy debuffs, reiatsu disruption, defensive pressure.",
        "tiers": [
            {"name_fa": "وزن",     "name_en": "Weight",    "debuff_p": 0.05},
            {"name_fa": "خفگی",   "name_en": "Suppress",  "debuff_p": 0.08, "re_drain": 0.02},
            {"name_fa": "سرکوب",  "name_en": "Dominate",  "debuff_p": 0.10, "re_drain": 0.03, "def": 0.02},
            {"name_fa": "سلطه",   "name_en": "Authority", "debuff_p": 0.12, "re_drain": 0.04, "def": 0.03},
            {"name_fa": "سکوت",   "name_en": "Silence",   "debuff_p": 0.15, "re_drain": 0.05, "def": 0.04, "seal_p": 0.08},
        ],
    },
    "perception": {
        "name_fa": "ادراک",
        "name_en": "Perception",
        "desc_fa": "آگاهی رزمی، شناسایی و پاسخ بهتر به حملات.",
        "desc_en": "Combat awareness, detection, improved counter windows.",
        "tiers": [
            {"name_fa": "چشم",    "name_en": "Eye",         "crit": 0.02, "dodge": 0.01},
            {"name_fa": "دید",    "name_en": "Sight",       "crit": 0.03, "dodge": 0.02, "counter_p": 0.05},
            {"name_fa": "درک",    "name_en": "Insight",     "crit": 0.03, "dodge": 0.02, "counter_p": 0.08},
            {"name_fa": "احساس",  "name_en": "Sense",       "crit": 0.04, "dodge": 0.03, "counter_p": 0.10},
            {"name_fa": "آگاهی",  "name_en": "Awareness",   "crit": 0.05, "dodge": 0.04, "counter_p": 0.12, "read_boss": True},
        ],
    },
    "domination": {
        "name_fa": "تسلط",
        "name_en": "Domination",
        "desc_fa": "فشار بر اساس حضور، بررسی مقاومت دشمن، تعامل با دشمنان ضعیف‌تر.",
        "desc_en": "Pressure presence, resistance checks, specials vs weaker enemies.",
        "tiers": [
            {"name_fa": "اقتدار",  "name_en": "Presence",   "aura_dmg": 0.02},
            {"name_fa": "وقار",    "name_en": "Gravity",    "aura_dmg": 0.03, "weak_bonus": 0.05},
            {"name_fa": "نفوذ",    "name_en": "Influence",  "aura_dmg": 0.04, "weak_bonus": 0.08, "intimidate_p": 0.05},
            {"name_fa": "هیمنه",   "name_en": "Majesty",   "aura_dmg": 0.05, "weak_bonus": 0.10, "intimidate_p": 0.08},
            {"name_fa": "فرمان",   "name_en": "Command",   "aura_dmg": 0.06, "weak_bonus": 0.12, "intimidate_p": 0.10, "dominate_check": True},
        ],
    },
}


def reiatsu_tier(mastery_xp: int) -> int:
    """0-based tier index (0 = not yet started tier 1)."""
    for i in range(len(REIATSU_TIER_XP) - 1, 0, -1):
        if mastery_xp >= REIATSU_TIER_XP[i]:
            return i
    return 0


def reiatsu_xp_to_next(tier: int) -> int:
    if tier >= len(REIATSU_TIER_XP) - 1:
        return 0
    return REIATSU_TIER_XP[tier + 1] - REIATSU_TIER_XP[tier]


def reiatsu_passives(path: str, tier: int) -> dict:
    """Cumulative passives from tier 0 up to and including `tier` (1-indexed)."""
    p = REIATSU_PATHS.get(path)
    if not p:
        return {}
    out: dict = {}
    for i, t in enumerate(p["tiers"][:max(0, tier)], 1):
        for k, v in t.items():
            if k.startswith("name_") or k == "overdrive_boost" or k == "read_boss" or k == "dominate_check":
                continue
            if isinstance(v, bool):
                out[k] = True
            else:
                out[k] = round(out.get(k, 0.0) + float(v), 4)
    # Cap every numeric bonus
    return {k: (min(REIATSU_MOD_CAP, v) if isinstance(v, float) else v) for k, v in out.items()}


def reiatsu_overdrive_boost(path: str, tier: int) -> float:
    """The Awakening Overdrive bonus this path unlocks (0.0 if not unlocked yet)."""
    p = REIATSU_PATHS.get(path)
    if not p:
        return 0.0
    for t in p["tiers"][:max(0, tier)]:
        if t.get("overdrive_boost"):
            return float(t["overdrive_boost"])
    return 0.0


# ===========================================================================
# 2. ZANPAKUTŌ RESONANCE  (Section 7)
# Stored on characters as zanp_resonance: {blade_id: {xp: int, tier: int}}
# ===========================================================================
ZANP_RESONANCE_TIERS = [0, 200, 600, 1400, 3000, 6000]   # cumulative bond XP per tier
ZANP_MAX_TIER = len(ZANP_RESONANCE_TIERS) - 1  # 5

# Per-blade overrides for unique bonuses. If a blade is not listed the defaults apply.
# Keys that exist in BLADE_GENERIC_BONUS provide the base; blade overrides are added on top.
BLADE_GENERIC_BONUS = {   # tier 1 through 5 stacked, capped by REIATSU_MOD_CAP
    1: {"dmg": 0.015},
    2: {"dmg": 0.020, "crit": 0.010},
    3: {"dmg": 0.025, "crit": 0.015, "re": 0.02},
    4: {"dmg": 0.030, "crit": 0.020, "re": 0.03},
    5: {"dmg": 0.035, "crit": 0.025, "re": 0.04, "blade_overdrive": True},
}

BLADE_UNIQUE_BONUS = {
    "zangetsu":   {3: {"pierce": 0.05}, 5: {"getsu_overdrive": True}},
    "senbonzakura": {3: {"aoe_p": 0.08}, 5: {"petal_storm": True}},
    "hyorinmaru":  {3: {"freeze_p": 0.10}, 5: {"dragon_ice": True}},
    "ryujin jakka": {3: {"burn_p": 0.12}, 5: {"true_flame": True}},
    "wabisuke":    {3: {"weaken_p": 0.10}, 5: {"triple_weight": True}},
    "minazuki":    {3: {"regen": 0.03},   5: {"full_heal_p": 0.05}},
    "zabimaru":    {3: {"bleed_p": 0.10}, 5: {"snake_bone_rage": True}},
    "tenken":      {3: {"aura_dmg": 0.03}, 5: {"flash_cut_p": 0.10}},
    "gonryomaru":  {3: {"pierce": 0.03}, 5: {"thunder_step": True}},
    "kazeshini":   {3: {"bleed_p": 0.08, "crit": 0.015}, 5: {"twin_scythe": True}},
    "hozukimaru":  {3: {"aura_dmg": 0.03, "dmg": 0.01}, 5: {"three_part": True}},
    "suzumushi":   {3: {"daze_p": 0.10}, 5: {"final_note": True}},
    "gegetsuburi": {3: {"stun_p": 0.08}, 5: {"crushing_blow": True}},
    "nejibana":    {3: {"bind_p": 0.08}, 5: {"twin_root": True}},
    "haguro tonbo":{3: {"def": 0.03}, 5: {"iron_dragonfly": True}},
    "katen kyokotsu": {3: {"random_fx": True}, 5: {"full_chaos": True}},
    "kinshara":    {3: {"poison_p": 0.08}, 5: {"beautiful_death": True}},
    "raika":       {3: {"pierce": 0.03, "crit": 0.015}, 5: {"lightning_step": True}},
    "narukami":    {3: {"stun_p": 0.08}, 5: {"divine_thunder": True}},
    "pantera":     {3: {"crit": 0.03},  5: {"blood_claw": True}},
    "zangetsu_hollow": {3: {"dmg": 0.03, "pierce": 0.03}, 5: {"hollow_overdrive": True}},
}


def zanp_tier(bond_xp: int) -> int:
    """0-based resonance tier (0 = none)."""
    for i in range(ZANP_MAX_TIER, 0, -1):
        if bond_xp >= ZANP_RESONANCE_TIERS[i]:
            return i
    return 0


def zanp_xp_to_next(tier: int) -> int:
    if tier >= ZANP_MAX_TIER:
        return 0
    return ZANP_RESONANCE_TIERS[tier + 1] - ZANP_RESONANCE_TIERS[tier]


def zanp_bonus(blade_id: Optional[str], tier: int) -> dict:
    """Returns stacked bonus dict for a given resonance tier (capped)."""
    out: dict = {}
    for t in range(1, min(tier, ZANP_MAX_TIER) + 1):
        generic = BLADE_GENERIC_BONUS.get(t, {})
        specific = (BLADE_UNIQUE_BONUS.get(blade_id or "") or {}).get(t, {})
        for d in (generic, specific):
            for k, v in d.items():
                if isinstance(v, bool):
                    out[k] = True
                else:
                    out[k] = round(out.get(k, 0.0) + float(v), 4)
    # Cap numeric bonuses to REIATSU_MOD_CAP
    return {k: (min(REIATSU_MOD_CAP, v) if isinstance(v, float) else v) for k, v in out.items()}


# ===========================================================================
# 3. AWAKENING OVERDRIVE  (Section 8)
# Stored on battles doc as overdrive: {active: bool, turns_left: int, used: bool}
# Activation requirements, duration, drawback constants.
# ===========================================================================
OVERDRIVE_HP_REQ      = 0.40   # player must be below 40% HP to activate
OVERDRIVE_RE_COST     = 0.35   # consumes 35% of current reiatsu on activation
OVERDRIVE_TURNS       = 3      # active for 3 turns
OVERDRIVE_DMG_BONUS   = 0.30   # +30% damage while active
OVERDRIVE_CRIT_BONUS  = 0.15   # +15% crit chance while active
OVERDRIVE_DRAWBACK_TURNS = 2   # 2 turns of reduced damage after expiry
OVERDRIVE_DRAWBACK_DMG = -0.15 # -15% damage in drawback phase
OVERDRIVE_COOLDOWN_TURNS = 8   # cannot reactivate for 8 turns after use


def overdrive_activation_check(hp: int, max_hp: int, reiatsu: int, used_this_fight: bool) -> str:
    """Returns 'ok' or a reason code."""
    if used_this_fight:
        return "cooldown"
    if max_hp <= 0 or hp / max_hp > OVERDRIVE_HP_REQ:
        return "hp_too_high"
    if reiatsu <= 0:
        return "no_reiatsu"
    return "ok"


def overdrive_re_cost(reiatsu: int) -> int:
    return max(1, int(reiatsu * OVERDRIVE_RE_COST))


def overdrive_mods(turns_left: int, drawback_turns: int, path: str = "", resonance_tier: int = 0) -> dict:
    """Real-time modifier snapshot for the engine. All values are fractional multiplier deltas."""
    if turns_left > 0:
        boost = round(OVERDRIVE_DMG_BONUS + reiatsu_overdrive_boost(path, resonance_tier), 4)
        return {"dmg": boost, "crit": OVERDRIVE_CRIT_BONUS, "active": True}
    if drawback_turns > 0:
        return {"dmg": OVERDRIVE_DRAWBACK_DMG, "active": False}
    return {"active": False}


# ===========================================================================
# 4. COUNTER / DEFENSIVE RESPONSE  (Section 8)
# ===========================================================================
COUNTER_WINDOW_TURNS  = 1    # the turn immediately after a heavy enemy hit
COUNTER_DMG_BONUS     = 0.25 # 25% damage bonus on successful counter
COUNTER_P_BASE        = 0.25 # base probability of opening a counter window after enemy heavy hit
GUARD_BREAK_THRESHOLD = 2    # consecutive guard actions before guard-break risk
GUARD_BREAK_P         = 0.30 # 30% chance the enemy triggers a guard-break on stacked guards


def counter_check(enemy_last_action: str, player_path: str = "", player_mastery_tier: int = 0) -> bool:
    """Returns True if a counter window should open (server-side determination)."""
    import random
    if enemy_last_action not in ("heavy", "hvy", "charge", "rush"):
        return False
    passives = reiatsu_passives(player_path, player_mastery_tier)
    p = COUNTER_P_BASE + passives.get("counter_p", 0.0)
    return random.random() < p


# ===========================================================================
# 5. TEAM SYNERGY  (Section 8)
# Two players in a co-op fight may trigger a synergy combo when ability families
# are compatible. Synergy fires at most once per 5 turns (shared cooldown).
# ===========================================================================
SYNERGY_COOLDOWN_TURNS = 5
SYNERGY_BONUS          = 0.20   # 20% damage bonus on the synergy turn

SYNERGY_PAIRS = {
    # (family_a, family_b) -> synergy name
    ("getsuga",   "cero"):        "spirit_clash",
    ("shunpo",    "sonido"):      "twin_step",
    ("bakudo",    "kido"):        "double_barrier",
    ("fullbring", "cero"):        "hollow_surge",
    ("quincy",    "kido"):        "dual_sanctum",
    ("fullbring", "getsuga"):     "hybrid_burst",
}


def synergy_check(fam_a: str, fam_b: str) -> Optional[str]:
    """Returns synergy name if the two families are compatible, else None."""
    return SYNERGY_PAIRS.get((fam_a, fam_b)) or SYNERGY_PAIRS.get((fam_b, fam_a))


# ===========================================================================
# 6. DIMENSIONAL RIFT  (Section 4)
# Stored in col("rifts"). A rift is an independent combat sequence.
# ===========================================================================
RIFT_TYPES = {
    "senkaimon": {
        "name_fa": "دروازه‌ی سنکایمون",
        "name_en": "Senkaimon Gate",
        "min_level": 10,
        "floors": 3,
        "elite_floor": 2,
        "boss_floor": 3,
        "env_fx": "temporal_distortion",   # +10% speed, -10% reiatsu regen
        "env_dmg_mod": 0.10,
        "env_re_mod": -0.10,
        "rewards": {"coins_base": 2000,  "xp_base": 500,  "mat": "mat_time_sand"},
    },
    "garganta": {
        "name_fa": "درگانتا",
        "name_en": "Garganta Void",
        "min_level": 25,
        "floors": 4,
        "elite_floor": 3,
        "boss_floor": 4,
        "env_fx": "void_pressure",         # attacks randomly miss 10%
        "env_miss_p": 0.10,
        "rewards": {"coins_base": 3500,  "xp_base": 900,  "mat": "mat_hollow_quartz"},
    },
    "precipice_world": {
        "name_fa": "دنیای پرتگاه",
        "name_en": "Precipice World",
        "min_level": 50,
        "floors": 5,
        "elite_floor": 4,
        "boss_floor": 5,
        "env_fx": "spiritual_erosion",     # HP slowly drains 2% per turn
        "env_hp_drain": 0.02,
        "rewards": {"coins_base": 6000,  "xp_base": 1800, "mat": "mat_spirit_glass"},
    },
    "huecos_hollow": {
        "name_fa": "تهلوی هوئکو موندو",
        "name_en": "Hueco Hollow Depths",
        "min_level": 70,
        "floors": 5,
        "elite_floor": 4,
        "boss_floor": 5,
        "env_fx": "hollow_resonance",      # Hollow-race enemies +15% power
        "env_hollow_boost": 0.15,
        "rewards": {"coins_base": 9000,  "xp_base": 2500, "mat": "mat_white_steel"},
    },
    "royal_palace": {
        "name_fa": "کاخ ملکوت",
        "name_en": "Royal Palace Shard",
        "min_level": 100,
        "floors": 6,
        "elite_floor": 5,
        "boss_floor": 6,
        "env_fx": "divine_pressure",       # all enemy resistances +20%
        "env_resist_boost": 0.20,
        "rewards": {"coins_base": 15000, "xp_base": 4000, "mat": "mat_sekki_stone"},
    },
}

RIFT_DIFFICULTY = {"normal": 1.0, "hard": 1.35, "nightmare": 1.75}
RIFT_COOLDOWN   = 7200   # 2 hours between rifts for the same player


def rift_reward(rift_type: str, difficulty: str, floor: int, is_boss: bool) -> dict:
    r   = RIFT_TYPES.get(rift_type, {})
    rw  = r.get("rewards", {})
    dm  = RIFT_DIFFICULTY.get(difficulty, 1.0)
    mul = 1 + (floor - 1) * 0.3 + (1.5 if is_boss else 0)
    return {
        "coins": int(rw.get("coins_base", 1000) * dm * mul),
        "xp":    int(rw.get("xp_base",   200)  * dm * mul),
        "mat":   rw.get("mat", "mat_spirit_glass"),
        "qty":   max(1, int(mul)),
    }


# ===========================================================================
# 7. ENDLESS EXPEDITION FLOORS  (Section 5 — extends Tower)
# Extends the existing tower, never replaces it.
# ===========================================================================
ENDLESS_ENERGY_COST = 2       # energy per floor attempt
ENDLESS_REST_WINDOW = 1800    # 30 min cooldown between floor sessions
ENDLESS_MOD_STEP    = 0.04    # +4% enemy power per floor above 1
ENDLESS_EVENTS = [
    "ambush",       # an extra enemy spawns
    "bounty",       # bonus coin reward on win
    "weakened",     # enemy -20% HP (easier floor)
    "empowered",    # enemy +30% damage (harder floor)
    "elite_shift",  # regular enemy becomes elite
    "calm",         # no event (most common)
    "calm",
    "calm",
    "calm",
    "calm",
]


def floor_scale(floor: int) -> float:
    return round(1.0 + max(0, floor - 1) * ENDLESS_MOD_STEP, 3)


def endless_event(floor: int, seed: int) -> str:
    import random
    rng = random.Random(seed * 1000 + floor)
    return rng.choice(ENDLESS_EVENTS)


# ===========================================================================
# 8. WORLD INVASION  (Section 10)
# Invasions spawn in col("invasions"). Each location can have one at a time.
# ===========================================================================
INVASION_LOCATIONS = {
    "soul_society": {"name_fa": "جامعه‌ی روح",    "name_en": "Soul Society",    "min_stage": 1, "max_stage": 4},
    "hueco_mundo":  {"name_fa": "هوئکو موندو",   "name_en": "Hueco Mundo",    "min_stage": 1, "max_stage": 4},
    "karakura":     {"name_fa": "کاراکورا",       "name_en": "Human World",    "min_stage": 1, "max_stage": 3},
}

INVASION_STAGE_POWER  = {1: 1.0, 2: 1.3, 3: 1.7, 4: 2.2}   # enemy power multiplier per stage
INVASION_WARN_SECONDS = 300    # 5 minutes warning before first wave
INVASION_WAVE_GAP     = 180    # 3 minutes between waves
INVASION_COOLDOWN     = 14400  # 4 hours before the same location can be invaded again
INVASION_MAX_ACTIVE   = 2      # max simultaneous invasions across all locations

INVASION_CONSEQUENCES = {
    "success": {"stability_boost": 8.0,  "xp_bonus": 0.10, "coins_bonus": 500,  "season_pts": 5},
    "failure": {"stability_drain": 15.0, "danger_boost": 10.0, "resource_drain": 20.0},
}


def invasion_reward(stage: int, contribution: int, total_hits: int) -> dict:
    share = contribution / max(1, total_hits)
    coins = int(1000 * stage * (1 + share * 2))
    xp    = int(200  * stage * (1 + share))
    return {"coins": coins, "xp": xp, "season_pts": max(1, stage), "is_mvp": share >= 0.25}


# ===========================================================================
# 9. ADAPTIVE BOSS AI  (Section 9)
# ===========================================================================
BOSS_PHASE_THRESHOLDS = [1.0, 0.70, 0.40, 0.15]  # HP share entering each phase
BOSS_ENRAGE_HP        = 0.15   # boss enters enrage below 15% HP
BOSS_ADAPT_THRESHOLD  = 3      # consecutive same player action before boss adapts

BOSS_PHASES = {
    1: {"power": 1.0,  "special_p": 0.10, "telegraph_p": 0.0},
    2: {"power": 1.15, "special_p": 0.18, "telegraph_p": 0.10},
    3: {"power": 1.30, "special_p": 0.28, "telegraph_p": 0.20, "aoe": True},
    4: {"power": 1.50, "special_p": 0.40, "telegraph_p": 0.35, "aoe": True, "enrage": True},
}


def boss_phase(hp: int, max_hp: int) -> int:
    share = max(0.0, hp / max(1, max_hp))
    for i, threshold in enumerate(BOSS_PHASE_THRESHOLDS[1:], 2):
        if share > threshold:
            return i - 1
    return len(BOSS_PHASE_THRESHOLDS)


def boss_adapt(action_history: list, threshold: int = BOSS_ADAPT_THRESHOLD) -> Optional[str]:
    """If the player has used the same action consecutively, return that action (boss adapts to resist it)."""
    if len(action_history) < threshold:
        return None
    tail = action_history[-threshold:]
    if len(set(tail)) == 1:
        return tail[0]
    return None


# ===========================================================================
# 10. LEGENDARY WEAPON AWAKENING  (Section 12)
# Stored on characters as legendary_awaken: {weapon_id: {tier: int, xp: int}}
# ===========================================================================
LEGENDARY_AWAKEN_TIERS = [0, 300, 800, 2000, 5000]
LEGENDARY_MAX_TIER     = len(LEGENDARY_AWAKEN_TIERS) - 1  # 4

LEGENDARY_EFFECTS = {
    # weapon_id: {tier: effect_dict}
    "zangetsu_true": {
        1: {"name_fa": "موج روح",          "name_en": "Soul Wave",      "getsuga_boost": 0.10},
        2: {"name_fa": "پیوند دوگانه",      "name_en": "Dual Bond",     "dual_getsuga": True},
        3: {"name_fa": "امواج نهایی",       "name_en": "Final Waves",   "getsuga_boost": 0.20, "no_reiatsu_cost": True},
        4: {"name_fa": "تنسا روح",          "name_en": "Tensa Soul",    "true_zangetsu": True, "pierce": 0.15},
    },
    "ryoka_fullbring": {
        1: {"name_fa": "پیوند جهان",        "name_en": "World Bond",    "fullbring_boost": 0.08},
        2: {"name_fa": "درگیری کامل",       "name_en": "Full Engage",   "true_fullbring": True},
        3: {"name_fa": "بیداری کامل",       "name_en": "Full Awaken",   "dmg": 0.15},
        4: {"name_fa": "پیوند نهایی",        "name_en": "Final Bond",    "dmg": 0.20, "crit": 0.10},
    },
    "hōgyoku_fragment": {
        1: {"name_fa": "جذب قدرت",          "name_en": "Power Absorb",  "hog_drain": 0.05},
        2: {"name_fa": "تکامل اجباری",       "name_en": "Forced Evo",    "hog_drain": 0.10, "forced_evo_p": 0.05},
        3: {"name_fa": "آستانه‌ی تبدیل",     "name_en": "Threshold",     "hog_drain": 0.15, "forced_evo_p": 0.10},
        4: {"name_fa": "فراتر از مرگ",       "name_en": "Beyond Death",  "revive_p": 0.30, "hog_drain": 0.20},
    },
}


def legendary_tier(awaken_xp: int) -> int:
    for i in range(LEGENDARY_MAX_TIER, 0, -1):
        if awaken_xp >= LEGENDARY_AWAKEN_TIERS[i]:
            return i
    return 0


def legendary_effect(weapon_id: str, tier: int) -> dict:
    """Stacked effect dict up to tier (1-indexed)."""
    out: dict = {}
    for t in range(1, min(tier, LEGENDARY_MAX_TIER) + 1):
        step = (LEGENDARY_EFFECTS.get(weapon_id) or {}).get(t, {})
        for k, v in step.items():
            if k.startswith("name_"):
                continue
            if isinstance(v, bool):
                out[k] = True
            else:
                out[k] = round(out.get(k, 0.0) + float(v), 4)
    return out


# ===========================================================================
# 11. COMPETITIVE SOCIAL  (Section 11)
# ===========================================================================
SPECTATOR_TIMEOUT = 300   # seconds a spectator link stays valid
RIVAL_CONTRACT_DURATION = 604800  # 7 days
RIVAL_WIN_COINS         = 2000
RIVAL_WIN_CAP           = 20000
SQUAD_MISSION_MAX_MEMBERS = 4

SQUAD_MISSION_TYPES = {
    "dungeon_clear":  {"goal": 5,  "coins": 3000,  "xp": 800},
    "pve_wins":       {"goal": 20, "coins": 2000,  "xp": 400},
    "boss_hits":      {"goal": 50, "coins": 5000,  "xp": 1200},
    "rift_clear":     {"goal": 3,  "coins": 7000,  "xp": 2000},
}


# ===========================================================================
# 12. SENKA 4.0 PANEL ARTWORK ADDITIONS
# New panel codes and their scene descriptions for service_visual.PANELS.
# ===========================================================================
SENKA4_PANELS = [
    ("rift",        "a swirling dimensional rift tearing open in mid-air, crimson and obsidian energy",                     ["rft"]),
    ("endless_exp", "a lone warrior descending endless stone steps into a bottomless abyss, lantern fading",                ["eex"]),
    ("invasion",    "a massive Hollow army flooding a burning Soul Society gate under a blood moon",                         ["inv"]),
    ("reiatsu",     "a warrior surrounded by four distinct spiritual auras — crimson, silver, grey, black",                  ["rms"]),
    ("zanp_res",    "a zanpakuto pulsing with resonant spiritual light in a moonlit stone shrine",                           ["znr"]),
    ("legendary",   "an ancient legendary zanpakuto floating above a stone altar, radiating dark spiritual energy",          ["lwa"]),
    ("boss_fight",  "a colossal boss in the final phase, cracked armor and berserk spiritual aura",                         ["bfp"]),
    ("overdrive",   "a warrior in Awakening Overdrive: jet-black spiritual pressure tearing the ground around them",         ["ovd"]),
    ("rival",       "two soul reapers facing each other on a ruined bridge, rival contract burning between them",            ["rvc"]),
    ("squad",       "a four-person squad of soul reapers silhouetted against a ruined cityscape",                            ["sqd"]),
    ("main_menu",   "a wide cinematic banner: obsidian spirit world with moonlight, the SENKA title in silver",             ["home", "menu"]),
    ("char_profile","a close portrait of an armored soul reaper, silver moonlight, calm menace",                            ["prf"]),
    ("soul_society","Soul Society exterior at dawn: white buildings, crimson sky, Sokyoku Hill in the distance",            ["ssl"]),
    ("hueco_mundo", "a desert of white sand and hollow bone trees under a pale hollow moon",                                ["hcm"]),
    ("human_world", "Karakura Town at night, spiritual pressure visible as faint silver wisps between buildings",            ["hmw"]),
    ("combat",      "a mid-battle clash of zanpakuto, sparks, spiritual pressure waves, dark dramatic lighting",             ["bat"]),
    ("dungeon",     "a narrow spirit-world dungeon corridor lit by eerie green lanterns, enemies shadowed ahead",            ["dgn", "dng"]),
    ("world_boss",  "an enormous world boss looming above the battlefield, HP bar cracked, warriors below",                  ["wbs"]),
    ("guild",       "a guild hall with a stone table, spiritual crests on the wall, members in silhouette",                 ["gld", "guild"]),
    ("territory",   "a contested territory map with guild banners and spiritual barrier lines",                              ["ter", "terr"]),
    ("inventory",   "a soul reaper's open bag on a stone floor, glowing items inside, crimson light",                       ["bag", "inv"]),
    ("rankings",    "a leaderboard etched in stone: silver names on black obsidian, spiritual crests",                      ["rnk", "rank"]),
    ("event",       "a dramatic special event portal with swirling golden and crimson spiritual energy",                    ["evt"]),
]
