"""Soul Rush (مسابقه‌ی روح): the automatic race event. Pure data and rules, no database.

A race starts by itself, every player's actions count toward one shared target, and the FIRST player to reach the target
wins: the event ends on the spot, pays the podium and everyone who took part, and the world waits a few hours for the next
one. If nobody gets there before the clock runs out, the leaders on the board still win (if they did enough)."""
import random

RACE_KINDS = {
    "hunt": {
        "icon": "⚔️", "fa": "شکار هالو", "en": "Hollow Hunt", "target": 20,
        "pts": {"pve_win": 1, "elite_win": 1, "dungeon_clear": 1},
        "desc_fa": "هر پیروزی در نبرد (شکار، نخبه و مرحله‌ی دانجن) یک امتیاز دارد. اولین نفری که به هدف برسد برنده است!",
        "desc_en": "Every fight you win (hunts, elites, dungeon stages) is one point. The first to the target wins!",
    },
    "dungeon": {
        "icon": "🏰", "fa": "یورش دانجن", "en": "Dungeon Rush", "target": 3,
        "pts": {"dungeon_clear": 1},
        "desc_fa": "هر دانجنی که تا آخر پاک کنی یک امتیاز می‌گیری. اولین نفری که به هدف برسد برنده است!",
        "desc_en": "Every dungeon you clear to the end is one point. The first to the target wins!",
    },
    "mixed": {
        "icon": "🌀", "fa": "مسابقه‌ی همه‌چیزدان", "en": "All-Rounder Rush", "target": 40,
        "pts": {"pve_win": 1, "elite_win": 2, "dungeon_clear": 5, "pvp_win": 3, "explore": 1, "boss_hit": 1},
        "desc_fa": "هر کاری امتیاز دارد: نبرد ۱، نخبه ۲، دانجن ۵، دوئل ۳، گشت ۱ و ضربه به باس ۱. هر راهی را که دوست داری برو!",
        "desc_en": "Everything scores: fight 1, elite 2, dungeon 5, duel 3, explore 1, boss hit 1. Take any road you like!",
    },
}
KIND_LIST = list(RACE_KINDS)

# Podium and participation. XP is a share of the winner's NEXT LEVEL, so it matters at level 5 and at level 400 alike.
PODIUM = [
    {"xp_levels": 0.60, "coins_base": 3000, "coins_per_lvl": 60, "item_floor": 3, "skin": ("Epic", 0.30), "icon": "🥇"},
    {"xp_levels": 0.35, "coins_base": 1800, "coins_per_lvl": 36, "item_floor": 2, "skin": ("Epic", 0.15), "icon": "🥈"},
    {"xp_levels": 0.20, "coins_base": 1000, "coins_per_lvl": 20, "item_floor": 1, "skin": None, "icon": "🥉"},
]
PARTICIPANT = {"xp_levels": 0.06, "coins_base": 300, "coins_per_lvl": 8, "icon": "🎖️"}
XP_LEVELS_CAP = 1.0   # a prize never pays more than one whole level
TIMEOUT_K = 0.5       # a race that ran out of time pays the podium this share (nobody reached the target)


def pick_kind(last_kind: str, rng=random) -> str:
    pool = [k for k in KIND_LIST if k != last_kind] or KIND_LIST
    return rng.choice(pool)


def race_target(kind: str, st: dict) -> int:
    return max(1, int(round(RACE_KINDS[kind]["target"] * float(st.get("race_target_k", 1.0)))))


def race_points(kind: str, action: str) -> int:
    return int(RACE_KINDS.get(kind, {}).get("pts", {}).get(action, 0))


def ranking(prog: dict, winner=None):
    """[(uid, points)], best first. The winner (the one who reached the target) is always first; a tie keeps the lower id first."""
    rows = sorted(((int(u), int(p)) for u, p in (prog or {}).items() if int(p) > 0), key=lambda r: (-r[1], r[0]))
    if winner is not None:
        rows.sort(key=lambda r: 0 if r[0] == int(winner) else 1)
    return rows


def prize_for(rank: int, level: int, xp_to_next: int, reached: bool, part_ok: bool):
    """(xp, coins, podium_row or None) for one player. rank is 0-based. A player who is neither on the podium nor did enough gets nothing."""
    on_podium = rank < len(PODIUM) and (reached or part_ok)
    k = 1.0 if reached else TIMEOUT_K
    if on_podium:
        p = PODIUM[rank]
        share = min(XP_LEVELS_CAP, p["xp_levels"] * k)
        return int(share * xp_to_next), int((p["coins_base"] + p["coins_per_lvl"] * level) * k), p
    if part_ok:
        p = PARTICIPANT
        return int(p["xp_levels"] * xp_to_next), int(p["coins_base"] + p["coins_per_lvl"] * level), None
    return 0, 0, None


def part_ok(points: int, target: int, st: dict) -> bool:
    return int(points) >= max(1, int(target * float(st.get("race_part_share", 0.30)) + 0.999))
