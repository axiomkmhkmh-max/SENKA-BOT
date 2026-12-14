"""Dec 17: the Visored unlock is harder (with a visible progress counter) and Quincy counter the Visored."""
import logging

log = logging.getLogger("senka.dec17")

VZ_DUNGEON = "visored_gauntlet"
VZ_DIFFS = ("nightmare", "abyss", "legendary")
VZ_LEVEL = 50          # tune here
VZ_CLEARS = 5          # tune here
QUINCY_VS_VISORED = 1.15
VISORED_VS_QUINCY = 0.92
_installed = False


async def _notify(uid, text):
    try:
        import webapi
        await webapi.BOT.send_message(uid, text)
    except Exception:
        log.info("visored progress message not delivered to %s", uid)


async def count_clear(uid: int, diff: str, dungeon_id: str) -> None:
    """One Visored Gauntlet win by a Shinigami: count it, unlock at VZ_CLEARS."""
    if dungeon_id != VZ_DUNGEON:
        return
    from database import col
    from service_player import get_char
    ch = await get_char(uid)
    if not ch or ch.get("race") != "shinigami" or ch.get("visored_unlocked"):
        return
    if int(ch.get("level", 1)) < VZ_LEVEL or diff not in VZ_DIFFS:
        await _notify(uid, f"🎭 این برد برای ویزارد حساب نشد.\nلازم: سطح {VZ_LEVEL}+ و سختی کابوس یا بالاتر.")
        return
    await col("characters").update_one({"user_id": uid}, {"$inc": {"vz_clears": 1}})
    n = int(((await get_char(uid)) or {}).get("vz_clears", 0))
    if n >= VZ_CLEARS:
        await col("characters").update_one({"user_id": uid}, {"$set": {"visored_unlocked": True}})
        await _notify(uid, "🎭 هالوی درونت رو مهار کردی! نژاد ویزارد باز شد.")
    else:
        await _notify(uid, f"🎭 پیشرفت ویزارد: {n}/{VZ_CLEARS}")


def install():
    global _installed
    if _installed:
        return
    import data_races
    import service_cores
    from data_bleachfx import RACE_KILLER
    orig = service_cores.on_dungeon_clear

    async def on_dungeon_clear(uid, diff, dungeon_id):
        out = await orig(uid, diff, dungeon_id)
        try:
            await count_clear(uid, diff, dungeon_id)
        except Exception:
            log.exception("visored counter failed")
        return out

    service_cores.on_dungeon_clear = on_dungeon_clear
    data_races.unlocks_visored = lambda race, dungeon_id: False  # one clear no longer unlocks
    RACE_KILLER.setdefault("quincy", {})["visored"] = QUINCY_VS_VISORED
    RACE_KILLER.setdefault("visored", {})["quincy"] = VISORED_VS_QUINCY
    _installed = True
    log.info("dec17 visored rules installed")
