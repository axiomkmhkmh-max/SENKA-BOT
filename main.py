"""Entry point: DB, catalog seed, health endpoint, scheduler, long polling."""
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, BotCommandScopeAllGroupChats, MenuButtonCommands
from aiohttp import web

from config import settings, validate_settings
from data_bosses import BOSSES
from data_chars import CHARS
from data_items import ALL, ITEMS
from data_misc import QUESTS
from data_weapons import WEAPONS
from database import bulk_upsert, close_db, col, connect_db, ping

log = logging.getLogger("senka")


async def seed():
    """Mirror static catalogs into MongoDB (for inspection/analytics) and apply admin overrides."""
    await bulk_upsert("items_catalog", [dict(x) for x in ITEMS])
    await bulk_upsert("weapons_catalog", [dict(x) for x in WEAPONS])
    await bulk_upsert("bosses", [dict(x) for x in BOSSES])
    await bulk_upsert("quests", [dict(x) for x in QUESTS])
    await bulk_upsert("characters_catalog", [dict(x) for x in CHARS])
    async for o in col("overrides").find({}):
        item = ALL.get(o["_id"])
        if item:
            item.update({k: v for k, v in o.items() if k != "_id"})
    from service_social import seed_squads
    await seed_squads()
    await migrate_world()
    from service_drops import art_seed
    await art_seed()


async def migrate_world():
    """Create world_state and give old characters the new fields without touching existing data.
    Evolution is grandfathered: every old character keeps the title their level already shows."""
    from service_migrate_rework import legacy_evo_stage
    from service_worldcore import get_world
    await get_world(force=True)
    claimed = await col("world_state").find_one_and_update({"_id": "main", "evo_migrated": {"$ne": True}}, {"$set": {"evo_migrated": True}})
    if claimed:
        async for c in col("characters").find({"evo": {"$exists": False}}, {"race": 1, "level": 1}):
            await col("characters").update_one({"_id": c["_id"], "evo": {"$exists": False}}, {"$set": {"evo": legacy_evo_stage(c["race"], c["level"])}})
    # bag v2: every existing bag gains the new starting slots once (upgrades already bought are kept)
    from config import BAG_OLD_START, BAG_START
    if await col("world_state").find_one_and_update({"_id": "main", "bag_v2": {"$ne": True}}, {"$set": {"bag_v2": True}}):
        await col("inventories").update_many({"capacity": {"$exists": True}}, {"$inc": {"capacity": BAG_START - BAG_OLD_START}})
    # bag grows with level: existing bags gain the slots of the levels already reached, once
    from config import BAG_PER_LEVEL
    if await col("world_state").find_one_and_update({"_id": "main", "bag_lvl": {"$ne": True}}, {"$set": {"bag_lvl": True}}):
        async for c in col("characters").find({"level": {"$gt": 1}}, {"user_id": 1, "level": 1}):
            await col("inventories").update_one({"user_id": c["user_id"], "capacity": {"$exists": True}},
                                                {"$inc": {"capacity": BAG_PER_LEVEL * (int(c["level"]) - 1)}})
    await col("characters").update_many({"relics": {"$exists": False}}, {"$set": {"relics": [], "cosmetics": {}, "armor_plus": {}, "buffs": {}}})
    await col("characters").update_many({"seen_at": {"$exists": False}}, {"$set": {"seen_at": 0}})


from cmdlist import CMD_EN, CMD_FA, GROUP_CMDS


async def setup_commands(bot):
    """Typing '/' in the chat shows this list; the game itself is driven by words. Each step is isolated so one failure can't hide the rest."""
    mk = lambda rows: [BotCommand(command=c, description=d) for c, d in rows]
    grp_en = [x for x in CMD_EN if x[0] in GROUP_CMDS]
    grp_fa = [x for x in CMD_FA if x[0] in GROUP_CMDS]
    steps = [lambda: bot.set_my_commands(mk(CMD_EN)),
             lambda: bot.set_my_commands(mk(CMD_FA), language_code="fa"),
             lambda: bot.set_my_commands(mk(grp_en), scope=BotCommandScopeAllGroupChats()),
             lambda: bot.set_my_commands(mk(grp_fa), scope=BotCommandScopeAllGroupChats(), language_code="fa"),
             lambda: bot.set_chat_menu_button(menu_button=MenuButtonCommands())]
    for step in steps:
        try:
            await step()
        except Exception:
            log.exception("command menu step failed")
    try:
        from handlers_adminpanel import refresh_admin_commands
        await refresh_admin_commands(bot)
    except Exception:
        log.exception("admin command menu failed")


_HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers", "transfer-encoding",
        "upgrade", "host", "content-length", "content-encoding"}


import webapi


async def _miniapp_proxy(request):
    """Forward a request to the Mini App's Node server (start.sh runs it on MINIAPP_INTERNAL_PORT in the same container)."""
    import os
    import aiohttp
    port = os.getenv("MINIAPP_INTERNAL_PORT", "3001")
    url = f"http://127.0.0.1:{port}{request.rel_url}"
    headers = {k: v for k, v in request.headers.items() if k.lower() not in _HOP}
    try:
        async with aiohttp.ClientSession(auto_decompress=False) as s:
            async with s.request(request.method, url, headers=headers, data=await request.read(),
                                 allow_redirects=False, timeout=aiohttp.ClientTimeout(total=30)) as r:
                body = await r.read()
                out = {k: v for k, v in r.headers.items() if k.lower() not in ("connection", "keep-alive", "transfer-encoding", "content-length")}
                return web.Response(status=r.status, body=body, headers=out)
    except Exception:
        return web.json_response({"ok": False, "error": "mini app is not running"}, status=502)


async def health_server():
    async def health(_):
        return web.json_response({"ok": True, "db": await ping()})
    app = web.Application(client_max_size=2 * 1024 * 1024)
    app.router.add_get("/health", health)
    webapi.add_routes(app)  # real player data; must be registered before the catch-all proxy
    import webapi_studio
    webapi_studio.add_routes(app)  # Creation Studio (cosmetic customization, own collections)
    app.router.add_route("*", "/{tail:.*}", _miniapp_proxy)  # everything else is the Mini App (Node, same container)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", settings.port).start()
    return runner


async def main():
    logging.basicConfig(level=getattr(logging, settings.log_level, logging.INFO), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    validate_settings()
    from service_joingate import log_config_warnings
    log_config_warnings()
    await connect_db()
    await seed()
    try:
        import dec12_patch
        dec12_patch.install()  # Dec 12: ranked-duel HP and PvE HP (tune in dec12_patch.py); must run before the handlers are imported
    except Exception:
        log.exception("dec12 hooks failed; the bot runs with the old numbers")
    from service_respec import rebase_race_stats_once, rebase_race_stats_v3_once
    try:
        log.info("race rebase: %s character(s) moved", await rebase_race_stats_once())
        log.info("race rebase v3: %s character(s) moved", await rebase_race_stats_v3_once())
    except Exception:
        log.exception("race rebase failed; it will retry on next start")
    from service_migrate_rework import run_all as rework_migrations
    await rework_migrations()  # evolution titles, race weapons, race armour (each runs once)
    try:  # Dec 19: the Shinigami crowd is spread over the other races once; the owner and the admin stay as they are
        from service_respec import split_shinigami_once
        import dec14_patch
        log.info("shinigami split: %s", await split_shinigami_once((settings.owner_id, dec14_patch.ADMIN_GIFT_ID)))
    except Exception:
        log.exception("shinigami split failed; it will retry on next start")
    runner = await health_server()
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True))
    webapi.BOT = bot
    from premium_emoji import install as install_premium_emoji
    install_premium_emoji(bot)  # premium (custom) emoji in every outgoing message; PREMIUM_EMOJI=0 turns it off
    try:
        import premium_emoji
        await premium_emoji.load_saved()  # emoji that admins taught the bot (kept in MongoDB)
    except Exception:
        log.exception("could not load saved premium emoji")
    from service_aiimage import install as install_ai_images
    install_ai_images(bot)  # AI panel art (Cloudflare Workers AI); also lets every edit_text work on a picture panel
    import handlers_premiumemoji  # noqa: F401  (admin sends premium emoji / a pack link in private chat -> bot learns the ids)
    from handlers_core import router
    from handlers_admincmd import router as admin_cmd_router  # admin slash commands + /redeem + /tokens (must come before the text router)
    import handlers_admincmd2  # noqa: F401  (admin slash commands, batch 2)
    import handlers_aiimage  # noqa: F401  (/genimg: AI art status, pre-draw, redraw)
    import handlers_grouplinks  # noqa: F401
    from handlers_miniapp import router as miniapp_router  # /app: opens the Mini App (must come before the text router)
    from handlers_ai_support import router as ai_support_router  # AI support + player idea inbox (before the generic text router)
    from handlers_ai_world import router as ai_world_router  # seven cached AI world systems (before generic text router)
    import handlers_final_judgment  # noqa: F401  (The Final Judgment solo gauntlet)  (/groups: links of the groups the bot is in + join/leave tracking)
    import scheduler
    dp = Dispatcher()
    dp.include_router(admin_cmd_router)
    dp.include_router(miniapp_router)
    dp.include_router(ai_support_router)
    dp.include_router(ai_world_router)
    dp.include_router(router)
    stop = asyncio.Event()
    import service_log
    task = asyncio.create_task(scheduler.run(bot, stop))
    log_task = asyncio.create_task(service_log.run(bot, stop))
    import service_notify
    notify_task = asyncio.create_task(service_notify.run(bot, stop))
    import service_raceweapon
    rw_task = asyncio.create_task(service_raceweapon.notify_pending(bot, stop))  # "choose your race weapon" notice
    from service_respec import notify_split
    split_task = asyncio.create_task(notify_split(bot, stop))  # "your race changed" notice (Dec 19)
    from service_migrate_rework import notify_respec
    rs_task = asyncio.create_task(notify_respec(bot, stop))  # "your stat points came back" notice
    import service_abilities
    ab_task = asyncio.create_task(service_abilities.notify(bot, stop))  # "the ability panel is open" notice (Nov 21)
    try:
        import dec14_patch
        gift_task = asyncio.create_task(dec14_patch.grant_gifts(bot))  # Dec 14: one-time Hitsugaya / Rangiku / Urahara sets for the admin + notice to admin and owner
    except Exception:
        log.exception("dec14 gift task could not start")
    try:
        # Telegram sometimes answers 502 Bad Gateway for a few seconds; retry instead of crashing the whole container
        for attempt in range(1, 7):
            try:
                await bot.delete_webhook(drop_pending_updates=settings.drop_pending)
                await setup_commands(bot)
                me = await bot.get_me()
                break
            except Exception as e:
                if attempt == 6:
                    raise
                log.warning("Telegram startup call failed (%s), retry %s/6 in %ss", e, attempt, attempt * 5)
                await asyncio.sleep(attempt * 5)
        log.info("SENKA online as @%s", me.username)
        from service_joingate import self_check
        await self_check(bot)
        await dp.start_polling(bot, allowed_updates=["message", "callback_query", "my_chat_member"], handle_signals=True)
    finally:
        stop.set()
        await asyncio.gather(task, log_task, notify_task, rw_task, split_task, rs_task, ab_task, return_exceptions=True)
        await bot.session.close()
        await runner.cleanup()
        await close_db()
        log.info("SENKA stopped cleanly")


if __name__ == "__main__":
    asyncio.run(main())
