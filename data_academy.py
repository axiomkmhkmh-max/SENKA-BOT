"""Shinigami Academy (training), Hollow Hunt and the Captain stipend (Dec 9). Pure formulas and tables, no I/O."""

# Academy: free training that gives XP, capped per day.
TRAIN_DAILY_CAP = 10


def train_xp(level: int) -> int:
    return 20 + 5 * int(level)


# Hollow Hunt: three tiers, each costs energy. Coins grow a little with level; XP is fixed per tier.
HUNT_DAILY_CAP = 20
HUNT_TIERS = {
    "low": {"energy": 1, "coins": 40, "xp": 30, "fa": "هالوی پایین", "en": "Low Hollow"},
    "mid": {"energy": 2, "coins": 120, "xp": 80, "fa": "هالوی میانی", "en": "Mid Hollow"},
    "high": {"energy": 3, "coins": 300, "xp": 200, "fa": "هالوی بالا", "en": "Vasto Hollow"},
}


def hunt_reward(tier: str, level: int):
    """(coins, xp) of one hunt of `tier` by a character of `level`."""
    t = HUNT_TIERS[tier]
    return int(t["coins"] * (1 + int(level) / 50)), t["xp"]


# Captain stipend: once a day for a character that belongs to a division.
CAPTAIN_STIPEND_CAP = 1


def captain_stipend(level: int) -> int:
    return 50 + 10 * int(level)
