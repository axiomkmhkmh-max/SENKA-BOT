"""Mini App API served by the bot itself, so it uses the same MongoDB and game rules."""
import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from aiogram.types import User
from aiohttp import web

from config import settings
from data_items import ALL
from data_races import RACES, STATS
from database import col, game_settings
from security import make_cb, parse_cb
from ui import Ctx
from service_player import claim_daily, energy_now, get_char, power, today, xp_to_next


def _telegram_id(request) -> int:
    """Verify Telegram's signature on initData; never trust a user id sent by the client."""
    raw = request.headers.get("Authorization", "").removeprefix("tma ")
    data = dict(parse_qsl(raw, keep_blank_values=True))
    given = data.pop("hash", "")
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    key = hmac.new(b"WebAppData", settings.bot_token.encode(), hashlib.sha256).digest()
    good = hmac.new(key, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(good.encode(), given.encode()) or time.time() - int(data.get("auth_date", 0)) > 86400:
        raise web.HTTPUnauthorized()
    return int(json.loads(data["user"])["id"])


async def _user(request):
    uid = _telegram_id(request)
    user = await col("users").find_one({"telegram_id": uid}) or {}
    if user.get("banned"):
        raise web.HTTPForbidden()
    return uid, user


async def _profile(uid: int, user: dict) -> dict:
    lang = user.get("lang") or "fa"
    ch = await get_char(uid)
    if not ch:
        return {"ok": True, "lang": lang, "character": None}
    inv = await col("inventories").find_one({"user_id": uid}) or {}
    race = RACES.get(ch.get("race"), {})
    energy_max = int((await game_settings())["energy_max"])
    energy = energy_now(ch, await game_settings())[0]
    items = [{"id": k, "qty": n, "name": ALL.get(k, {}).get(f"name_{lang}") or k}
             for k, n in (inv.get("items") or {}).items() if isinstance(n, int) and n > 0]
    return {"ok": True, "lang": lang, "items": items, "dailyDone": ch.get("last_daily") == today(), "character": {
        "name": ch.get("name"), "race": ch.get("race"), "raceName": race.get(f"name_{lang}") or ch.get("race"),
        "level": ch.get("level", 1), "xp": ch.get("xp", 0), "xpNeed": xp_to_next(ch.get("level", 1)),
        "coins": ch.get("coins", 0), "power": power(ch), "energy": energy, "energyMax": energy_max,
        "stats": {k: ch["stats"].get(k, 0) for k in STATS},
        "weapon": ALL.get(ch.get("weapon_id") or "", {}).get(f"name_{lang}"),
    }}


async def me(request):
    return web.json_response(await _profile(*await _user(request)))


async def daily(request):
    uid, user = await _user(request)
    if not await get_char(uid):
        raise web.HTTPNotFound()
    reward = await claim_daily(uid)
    return web.json_response({**await _profile(uid, user), "reward": reward})


def add_routes(app: web.Application):
    app.router.add_get("/bot-api/me", me)
    app.router.add_post("/bot-api/daily", daily)
    app.router.add_post("/bot-api/act", act)


# ---- bag / equip / summon / battle: run the bot's own button handlers, with the bot's own signed button data --------
class _Popup:
    """Stands in for a Telegram callback so the join wall can answer it."""
    def __init__(self):
        self.text = ""

    async def answer(self, text=None, **kw):
        self.text = text or ""


ENTRIES = ("bag", "bs", "gch")
BOT = None  # set by main.py once the bot exists


async def act(request):
    from handlers_core import REGISTRY, _join_wall, allow, gate, weapon_gate

    uid, user = await _user(request)
    if not await get_char(uid):
        raise web.HTTPNotFound()
    body = await request.json()
    if body.get("entry") in ENTRIES:
        code, arg = body["entry"], ""
    else:
        parsed = parse_cb(str(body.get("data", "")), uid)
        if not parsed or not parsed[2]:
            raise web.HTTPForbidden()
        code, arg = parsed[0], parsed[1]
    fn = REGISTRY.get(code)
    if BOT is None or not fn or not allow(uid, "cb", 0.2):
        return web.json_response({"alert": "⏳"})
    popup = _Popup()
    who = User(id=uid, is_bot=False, first_name="player")
    ctx = Ctx(uid, user.get("lang") or "fa", uid, "private", who, BOT, None, popup)
    blocked = await gate(ctx)
    if blocked:
        return web.json_response({"alert": blocked.text})
    if await _join_wall(ctx, cb=popup):
        return web.json_response({"alert": popup.text or "ابتدا شرط عضویت را در ربات کامل کن."})
    out = await weapon_gate(ctx, code) or await fn(ctx, arg)
    rows = [[{"label": b[0], "data": make_cb(b[1], str(b[2] if len(b) > 2 else ""), 0 if len(b) > 3 and b[3] else uid)}
             for b in row] for row in out.rows or []]
    return web.json_response({"text": out.text, "rows": rows, "alert": out.alert})
