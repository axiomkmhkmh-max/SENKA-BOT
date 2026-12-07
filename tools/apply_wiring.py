"""Apply the SENKA 3.0 wiring as exact, anchored, idempotent edits.

Large modules are never rewritten wholesale: every edit replaces one unique anchor
string. The script refuses to run if an anchor is missing or appears twice, and it
is safe to run again (an already-applied edit is reported as "skip").

rev 2
"""
from __future__ import annotations

import io
import sys

MENU_ANCHOR = '[("m_mnr", "mnr"), ("m_xms", "xms")]],'
MENU_NEW = '[("m_mnr", "mnr"), ("m_xms", "xms")], [("m_inf", "inf")]],'

COMBAT_ANCHOR = "    # Bleach feel: the race's signature move, and the real technique name of a released blade (see data_bleachfx)"
COMBAT_NEW = '''    # SENKA 3.0: personal domain facilities + the permanent specialization. Both are already capped at
    # data_infinite_world.COMBAT_MOD_CAP, and they ride on the SAME modifier keys every other bonus uses, so no
    # parallel combat path is created. A missing document or a failed read simply contributes nothing.
    if ch.get("user_id"):
        try:
            from service_infinite_integration import player_combat_mods as _iw_mods
            _iw = await _iw_mods(ch["user_id"])
        except Exception:
            logging.getLogger("senka.combat").debug("infinite-world mods unavailable", exc_info=True)
            _iw = {}
        if _iw.get("damage"):
            mods["dmg"] = mods.get("dmg", 1.0) * (1 + _iw["damage"])
        if _iw.get("defense"):
            mods["def"] = mods.get("def", 1.0) * (1 + _iw["defense"])
        if _iw.get("kido"):
            mods["kido"] = mods.get("kido", 1.0) * (1 + _iw["kido"])
        if _iw.get("crit"):
            mods["crit"] = mods.get("crit", 0.0) + _iw["crit"]
        if _iw.get("dodge"):
            mods["dodge"] = mods.get("dodge", 0.0) + _iw["dodge"]
        if _iw.get("regen"):
            mods["regen"] = mods.get("regen", 0.0) + _iw["regen"]
        if _iw.get("reiatsu"):
            re = int(re * (1 + _iw["reiatsu"]))
''' + COMBAT_ANCHOR

SCHED_ANCHOR = "    await settle_listings()"
SCHED_NEW = '''    try:  # SENKA 3.0: pay out every raid already marked won. Guarded by a unique reward claim per (raid, member),
        from service_infinite_integration import settle_won_raids  # so a restart or a second worker can never pay twice.
        await settle_won_raids()
    except Exception:
        log.exception("infinite raid settlement failed")
    await settle_listings()'''

LOC_FA_ANCHOR = '    "iw_title": "جهان بیکران",'
LOC_FA_NEW = '    "m_inf": "🌌 جهان بیکران",\n    "iw_title": "جهان بیکران",'
LOC_EN_ANCHOR = '    "iw_title": "Infinite World",'
LOC_EN_NEW = '    "m_inf": "🌌 Infinite World",\n    "iw_title": "Infinite World",'

EDITS = [
    ("handlers_panels.py", MENU_ANCHOR, MENU_NEW, '[("m_inf", "inf")]'),
    ("service_combat.py", COMBAT_ANCHOR, COMBAT_NEW, "player_combat_mods as _iw_mods"),
    ("scheduler.py", SCHED_ANCHOR, SCHED_NEW, "settle_won_raids"),
    ("locale_infinite.py", LOC_FA_ANCHOR, LOC_FA_NEW, '"m_inf": "🌌 جهان بیکران"'),
    ("locale_infinite.py", LOC_EN_ANCHOR, LOC_EN_NEW, '"m_inf": "🌌 Infinite World"'),
]


def apply(path: str, anchor: str, new: str, marker: str) -> str:
    with io.open(path, encoding="utf-8") as fh:
        src = fh.read()
    if marker in src:
        return "skip"
    hits = src.count(anchor)
    if hits != 1:
        raise SystemExit(f"FAIL {path}: anchor found {hits} times, expected exactly 1\n  anchor={anchor!r}")
    out = src.replace(anchor, new, 1)
    if marker not in out:
        raise SystemExit(f"FAIL {path}: edit did not introduce marker {marker!r}")
    with io.open(path, "w", encoding="utf-8") as fh:
        fh.write(out)
    return "applied"


def main() -> int:
    for path, anchor, new, marker in EDITS:
        print(f"{apply(path, anchor, new, marker):>7}  {path}  ({marker[:40]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
