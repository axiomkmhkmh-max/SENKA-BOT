"""Dec 1 mega update: pure helpers for the XP happy hour and the level-up rewards (no database, easy to test)."""
import time

TEHRAN_OFFSET = 12600  # UTC+3:30, Iran has no daylight saving time any more


def tehran_struct(now: float = None):
    return time.gmtime((time.time() if now is None else now) + TEHRAN_OFFSET)


def happy_mult(now: float, st: dict) -> float:
    """XP multiplier of the clock right now. The daily happy hour (happy_start_hour .. +happy_hours, Tehran time) and the
    Thursday / Friday all-day bonus never stack: the larger one applies. 1.0 when switched off."""
    if not st.get("happy_on", True):
        return 1.0
    tm = tehran_struct(now)
    best = 1.0
    start, length = int(st.get("happy_start_hour", 20)), max(0, int(st.get("happy_hours", 2)))
    if length and ((tm.tm_hour - start) % 24) < length:
        best = max(best, float(st.get("happy_mult", 2.0)))
    if tm.tm_wday in (3, 4):  # Thursday, Friday
        best = max(best, float(st.get("happy_weekend_mult", 1.5)))
    return best


def happy_next_start(now: float, st: dict) -> int:
    """Seconds until the next daily happy hour begins (0 when it is running now)."""
    length = max(0, int(st.get("happy_hours", 2)))
    if not st.get("happy_on", True) or not length:
        return -1
    tm = tehran_struct(now)
    into = (tm.tm_hour - int(st.get("happy_start_hour", 20))) % 24
    if into < length:
        return 0
    wait_h = 24 - into
    return int(wait_h * 3600 - tm.tm_min * 60 - tm.tm_sec)


def levelup_coins(level_before: int, level_after: int, st: dict):
    """Coins paid for the levels in (level_before, level_after]. Returns (total coins, [milestone levels reached])."""
    base, per = int(st.get("levelup_coin_base", 150)), int(st.get("levelup_coin_per_level", 12))
    every, mult = int(st.get("levelup_milestone_every", 10)), int(st.get("levelup_milestone_mult", 6))
    total, miles = 0, []
    for lv in range(int(level_before) + 1, int(level_after) + 1):
        c = base + per * lv
        if every > 0 and lv % every == 0:
            c *= max(1, mult)
            miles.append(lv)
        total += c
    return total, miles
