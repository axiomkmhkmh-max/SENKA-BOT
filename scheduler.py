"""Background loop (single active instance via a DB lease): boss spawns, expiry,
auction settlement and PvP turn timeouts."""
import asyncio
import logging
import time
import uuid

from pymongo import ReturnDocument

from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
from aiogram.types import InlineKeyboardMarkup

import handlers_combat
import handlers_random_duel
import handlers_drops
import handlers_world
from database import acquire_lease, col, game_settings, try_cooldown
from service_combat import pvp_timeouts
from service_drops import art_reconcile, art_settle, expire_drops, typing_expire
from service_hollowraid import quincy_expire, quincy_tick
import service_bank
import service_casino
import handlers_hunt
from service_economy import settle_listings
from service_interact import expire_bounties
from service_world import active_boss, boss_due, expire_bosses, group_doc, herald_due, spawn_boss
from service_worldstate import tick as world_tick
from ui import Ctx

log = logging.getLogger("senka.sched")
INSTANCE = uuid.uuid4().hex


async def tick(bot):
    try:  # Gotei Trial: training end + bracket rounds
        from service_tournament import tick as tournament_tick
        await tournament_tick(bot)
    except Exception:
        log.exception("tournament tick failed")
    _bg_task(dec16_patch.art_tick(bot))  # a Soul Artifact in every group every 6 hours
    await settle_listings()
    await expire_bounties()
    await art_settle()
    for d in await expire_drops():
        await handlers_drops.announce_expired(bot, d)
    if not await try_cooldown("art_reconcile", 600):
        await art_reconcile()
    # ---- the living world: drift, events, territories, season ----
    res = await world_tick()
    if res["event_started"]:
        await handlers_world.announce_event_start(bot, res["event_started"])
    if res["event_ended"]:  # up to 400 private messages: in the background so the tick (boss, drops) is not held up
        _bg_task(handlers_world.announce_event_end(bot, res["event_ended"]))
    if res["terr"]:
        await handlers_world.announce_territories(bot, res["terr"])
    if res.get("sieges"):
        _bg_task(handlers_world.announce_territory_sieges(bot, res["sieges"]))
    if res["season"]:
        await handlers_world.announce_season(bot, res["season"])
    # ---- Soul Rush: automatic race event (start, expiry, announcements) ----
    try:
        import handlers_race
        from service_race import tick as race_tick
        rres = await race_tick()
        if rres["started"]:
            _bg_task(handlers_race.announce_race_start(bot, rres["started"]))  # all groups + every player: minutes of sending, so in the background
        for rdoc in rres["ended"]:
            _bg_task(handlers_race.announce_race_end(bot, rdoc))
    except Exception:
        log.exception("race tick failed")
    # ---- Abyss Raid: expiry + announcements ----
    try:
        import handlers_abyss
        from service_abyss import tick as abyss_tick
        ares = await abyss_tick()
        for adoc in ares["dead"]:
            _bg_task(handlers_abyss.announce_abyss(bot, adoc, True))
        for adoc in ares["expired"]:
            _bg_task(handlers_abyss.announce_abyss(bot, adoc, False))
    except Exception:
        log.exception("abyss tick failed")
    # ---- Moon Raid: expiry + announcements ----
    try:
        import handlers_moon_raid
        from service_moon_raid import tick as moon_tick
        mres = await moon_tick()
        for mdoc in mres["dead"]:
            _bg_task(handlers_moon_raid.announce_moon(bot, mdoc, True))
        for mdoc in mres["expired"]:
            _bg_task(handlers_moon_raid.announce_moon(bot, mdoc, False))
    except Exception:
        log.exception("moon raid tick failed")
    # ---- THE LAST CHRISTMAS: automatic open/close on 25-26 Dec, world simulation, ending, reward batches ----
    try:
        import handlers_xmas
        from service_xmas import tick as xmas_tick
        xres = await xmas_tick()
        if xres["started"]:
            _bg_task(handlers_xmas.announce_start(bot, xres["started"]))
        if xres["boss_dead"]:
            _bg_task(handlers_xmas.announce_boss_dead(bot, xres["boss_dead"]))
        if xres["ended"]:
            _bg_task(handlers_xmas.announce_end(bot, xres["ended"]))
    except Exception:
        log.exception("xmas tick failed")
    # ---- Battle Rank: crown the finished season's Kenpachi (once) ----
    if not await try_cooldown("br_crown", 300):
        from service_battlerank import crown_due
        won = await crown_due()
        if won:
            await _kenpachi_dm(bot, won)
    # ---- the single global boss ----
    left = await herald_due(int((await game_settings())["herald_window"]))  # Hollow Herald: countdown to the boss
    if left:
        await handlers_world.announce_herald(bot, left)
    for doc, summary in await expire_bosses():
        if doc.get("scope") == "global":
            await handlers_world.end_global_boss(bot, doc, summary)
    cur = await active_boss()
    if cur is None and await boss_due():
        doc = await spawn_boss()
        if doc:
            await handlers_world.post_global_boss(bot, doc)
    elif cur is not None:
        st = await game_settings()
        now = int(time.time())
        hit = await col("boss_sessions").find_one_and_update({"_id": cur["_id"], "active": True, "refresh_at": {"$lte": now - int(st["boss_refresh_seconds"])}},
                                                              {"$set": {"refresh_at": now}}, return_document=ReturnDocument.AFTER)
        if hit:
            await handlers_world.refresh_global_boss(bot, hit)
    # --- NEW BLEACH VIRAL SYSTEM: Quincy invasion + unwon typing races ---
    try:
        for doc in await quincy_tick():
            await handlers_world.post_quincy(bot, doc)
        for doc in await quincy_expire():
            await handlers_world.end_quincy_lost(bot, doc)
        for d in await typing_expire():
            await handlers_drops.announce_typing_expired(bot, d)
    except Exception:
        log.exception("viral systems tick failed")
    # ---- casino jackpot (hourly draw) and bank daily tick (every 10 minutes, batches) ----
    # try_cooldown returns 0 when it just armed the cooldown and the remaining seconds while it is still running, so
    # `not await try_cooldown(...)` means "it is time". (Dec 14 audit: both lines used to read `if await ...`, which ran the
    # jackpot draw and the bank tick on every 15 second tick instead of hourly / every 10 minutes.)
    try:
        if not await try_cooldown("casino_jackpot", 3600):
            win = await service_casino.jackpot_draw()
            if win:
                log.info("jackpot won by %s for %s", win["uid"], win["prize"])
        if not await try_cooldown("bank_tick", 600):
            await service_bank.tick_all()
        await handlers_hunt.group_tick(bot)
    except Exception:
        log.exception("casino/bank tick failed")
    try:
        await handlers_random_duel.tick(bot)
    except Exception:
        log.exception("random duel event tick failed")
    for doc, ev, outcome, forfeit in await pvp_timeouts():
        if not doc.get("msg_id"):
            continue
        ctx = Ctx(0, "en", doc["chat_id"], "supergroup", None, bot)
        gd = await group_doc(doc["chat_id"])
        final = handlers_combat._final(ctx, doc, outcome) if doc["state"]["done"] else None
        text, kb = await handlers_combat._pvp_panel(__import__("render").glang(gd), ctx, doc, ev, final)
        try:
            await bot.edit_message_text(text, chat_id=doc["chat_id"], message_id=doc["msg_id"], reply_markup=kb)
        except TelegramAPIError:
            pass


async def _kenpachi_dm(bot, won: dict):
    from data_battlerank import KENPACHI, KENPACHI_ART
    u = await col("users").find_one({"telegram_id": won["user_id"]}, {"lang": 1}) or {}
    fa = (u.get("lang") or "fa") == "fa"
    text = (f"⚔️ <b>تو {KENPACHI[0]} فصل {won['season'] + 1} شدی!</b>\nنفر اول رنک نبرد. «{KENPACHI_ART['name'][0]}» برای همیشه مال توست."
            if fa else f"⚔️ <b>You are the {KENPACHI[1]} of season {won['season'] + 1}!</b>\nNumber one in Battle Rank. "
            f"«{KENPACHI_ART['name'][1]}» is yours forever.")
    try:
        await bot.send_message(won["user_id"], text)
    except (TelegramAPIError, TelegramForbiddenError):
        pass


_tasks: set = set()


def _bg_task(coro):
    t = asyncio.ensure_future(coro)
    _tasks.add(t)
    t.add_done_callback(_tasks.discard)


async def run(bot, stop: asyncio.Event):
    while not stop.is_set():
        try:
            if await acquire_lease("scheduler", INSTANCE, 45):
                await tick(bot)
        except Exception:
            log.exception("scheduler tick failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=15)
        except asyncio.TimeoutError:
            pass


# Dec 16 fixes (forge / temper / item panels, 6h artifact): installed once every handler above is imported
import dec16_patch  # noqa: E402

try:
    dec16_patch.install()
except Exception:
    log.exception("dec16 fixes failed; the bot runs without them")
