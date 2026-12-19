"""Dec 27: blade-specific Soul Synchronization progression and combat passives."""
import logging
import sys

log = logging.getLogger("senka.soul_sync")
_installed = False


def install():
    global _installed
    if _installed:
        return False
    import service_combat as SC
    from service_soul_sync import apply_to_fighter, award_for_action, award_for_victory

    original_build = SC.build_player

    async def build_player(ch, *args, **kwargs):
        fighter = await original_build(ch, *args, **kwargs)
        try:
            apply_to_fighter(fighter, ch)
        except Exception:
            log.exception("Soul Sync combat modifier failed for %s", (ch or {}).get("user_id"))
        return fighter

    build_player.__wrapped__ = original_build
    for mod in list(sys.modules.values()):
        try:
            if getattr(mod, "build_player", None) is original_build:
                setattr(mod, "build_player", build_player)
        except Exception:
            pass
    SC.build_player = build_player

    original_settle = SC.pve_settle

    async def pve_settle(doc):
        result = await original_settle(doc)
        try:
            if result and result.get("win"):
                await award_for_victory(int(doc.get("user_id", 0)), doc, result)
        except Exception:
            log.exception("Soul Sync victory progress failed for %s", doc.get("user_id"))
        return result

    pve_settle.__wrapped__ = original_settle
    SC.pve_settle = pve_settle

    original_pvp_settle = SC.pvp_settle

    async def pvp_settle(doc):
        result = await original_pvp_settle(doc)
        try:
            if result and result.get("winner") and result.get("note") not in ("pair_cap", "new_account", "tournament"):
                await award_for_action(int(result["winner"]), "pvp_win")
        except Exception:
            log.exception("Soul Sync PvP progress failed")
        return result

    pvp_settle.__wrapped__ = original_pvp_settle
    SC.pvp_settle = pvp_settle
    _installed = True
    log.info("Soul Synchronization hooks installed")
    return True
