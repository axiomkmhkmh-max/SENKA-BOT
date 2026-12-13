"""Stuck dungeon fix: the next floor was already open while the old panel (enemy "alive") stayed on screen,
so every button answered "gone" and a new dungeon answered "busy". Now those cases show the open fight.
Hooked in by the Registry of dec15_patch."""
import logging
import re

log = logging.getLogger("senka.dungeon_fix")
LIMIT = 4000  # Telegram refuses messages over 4096 characters


def fit(text: str) -> str:
    """Too long to send: drop the HTML tags and the oldest lines, keep the result at the bottom."""
    if not text or len(text) <= LIMIT:
        return text
    tail = re.sub(r"<[^>]*>", "", text)[-LIMIT:]
    return tail.partition("\n")[2] or tail


async def _open_fight(ctx, skip_sid=None):
    from handlers_combat import battle_panel
    from service_combat import active_pve
    doc = await active_pve(ctx.uid)
    if not doc or doc["sid"] == skip_sid:
        return None
    out = await battle_panel(ctx, doc, [])
    out.text = fit(out.text)
    return out


def wrap(code: str, fn):
    if code not in ("ba", "dgs") or getattr(fn, "_dgfix", False):
        return fn

    async def fixed(ctx, arg):
        sid = arg.partition(".")[0] if code == "ba" else None
        try:
            out = await fn(ctx, arg)
        except Exception:
            log.exception("%s failed: %s", code, arg)
            panel = await _open_fight(ctx)
            if panel is None:
                raise
            return panel
        if out.alert and not out.text:  # refused: an old button, or "finish your fight first"
            return await _open_fight(ctx, skip_sid=sid) or out
        out.text = fit(out.text)
        return out

    fixed._dgfix = True
    return fixed
