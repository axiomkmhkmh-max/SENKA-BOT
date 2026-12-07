"""Roadmap v2.0 expansion constants (features 2-5). Tune here."""
# ---- feature 2: Ability Loadout Pre-Fight Selection ----
PREFIGHT = {
    "ttl_seconds": 1800,   # a pre-fight pick is valid for this long, or until the next fight consumes it
}


# ---- feature 3: Weapon Forge Level Abilities ----
# Passives unlocked by the weapon's EXISTING forge level (characters.weapon_plus.<item id>, 0..10). Nothing new is stored:
# the level is the single source of truth, so a forge level never needs migrating and a weapon swap keeps its own passives.
# Each stage adds to the ones before it. Values are deliberately small: the +6% attack per level is still the main reward.
FORGE_PASSIVES = (
    {"plus": 3, "id": "keen", "crit": 0.02},                 # Keen Edge: +2% crit chance
    {"plus": 5, "id": "sunder", "pierce": 0.04},             # Sundering Edge: blows ignore 4% more armour
    {"plus": 7, "id": "anchor", "cc_bonus": 0.02},           # Combo Anchor: +2% damage per chain stack (Combo Chain)
    {"plus": 10, "id": "cleaver", "cc_gb_minus": 1},         # Masterwork Cleaver: a chain one stack shorter shatters Guards
)


def forge_passives(plus) -> dict:
    """Accumulated passive modifiers for a forge level: {"crit": .., "pierce": .., "cc_bonus": .., "cc_gb_minus": .., "ids": [..]}."""
    try:
        plus = int(plus or 0)
    except (TypeError, ValueError):
        plus = 0
    out = {"crit": 0.0, "pierce": 0.0, "cc_bonus": 0.0, "cc_gb_minus": 0, "ids": []}
    for p in FORGE_PASSIVES:
        if plus >= p["plus"]:
            out["ids"].append(p["id"])
            for k in ("crit", "pierce", "cc_bonus"):
                out[k] += float(p.get(k, 0.0))
            out["cc_gb_minus"] += int(p.get("cc_gb_minus", 0))
    return out


def next_forge_passive(plus):
    """The next locked passive (dict) or None when everything is unlocked."""
    try:
        plus = int(plus or 0)
    except (TypeError, ValueError):
        plus = 0
    return next((p for p in FORGE_PASSIVES if p["plus"] > plus), None)


# ---- feature 5: Tactical Duel Rules (duel formats) ----
# A format is chosen when the duel is challenged and stored on the battle doc (`fmt`) and the state. "std" is today's duel.
#   ban        actions a fighter cannot use (engine.can); the buttons disappear and a forced press becomes a plain strike
#   turns      turn limit; at the limit the higher HP share wins, inside `draw_band` it is a draw (no rating, no XP)
#   ranked_ok  may the duel be ranked (rating + Battle Rank)? All three formats may; a draw never moves rating or Battle Rank.
DUEL_FORMATS = {
    "std":   {"ban": (), "turns": 0, "draw_band": 0.0, "ranked_ok": True},
    "pure":  {"ban": ("kd", "bk", "ch", "f1", "f2", "sk"), "turns": 0, "draw_band": 0.0, "ranked_ok": True},   # blade and body only: no Kidō, no release
    "blitz": {"ban": (), "turns": 12, "draw_band": 0.03, "ranked_ok": True},                                  # 12 turns, then HP share decides (a draw moves no rating)
}


def duel_format(name):
    """The rules of a format; an unknown / forged name is the standard duel (never raises)."""
    return DUEL_FORMATS.get(name if isinstance(name, str) else "std") or DUEL_FORMATS["std"]


def valid_format(name) -> bool:
    return isinstance(name, str) and name in DUEL_FORMATS


# ---- feature 4: Dungeon Elite Challenge Mode ----
# An optional modifier on any dungeon difficulty (same key, same entry rules). Enemies are stronger and fight with the
# Combo Chain / Guard-Break rules; a full clear pays a small extra Dungeon Points bonus, once per dungeon per day,
# through the existing daily DP cap, so it can never become an uncapped faucet.
ELITE = {
    "scale": 1.25,        # enemy power multiplier on top of difficulty and stage scaling
    "dp_bonus": 0.25,     # extra DP = this share of the normal clear's DP
    "dp_day_limit": 1,    # bonuses per dungeon per player per day
}
