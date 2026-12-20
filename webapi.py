"""Mini App API served by the bot itself, so it uses the same MongoDB and game rules."""
import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from aiogram.types import User
from aiohttp import web

import data_abilities as AB
import data_kido as KD
from data_misc import KIDO_NAMES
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
    items = [{"id": k, "qty": n, "name": ALL[k].get(f"name_{lang}") or k, "desc": ALL[k].get(f"desc_{lang}"),
              "rarity": ALL[k].get("rarity"), "kind": ALL[k].get("slot") or ALL[k].get("category"),
              "stats": ALL[k].get("stats") or {}, "open": make_cb("iv", k, uid)}
             for k, n in (inv.get("items") or {}).items() if k in ALL and isinstance(n, int) and n > 0]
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
    app.router.add_get("/bot-api/codex", codex)
    app.router.add_get("/bot-api/hub", hub)
    app.router.add_get("/bot-api/social", social)
    app.router.add_get("/bot-api/frontier", frontier)
    app.router.add_post("/bot-api/frontier/rift", frontier_rift)
    app.router.add_post("/bot-api/frontier/convergence", frontier_convergence)


# ---- bag / equip / summon / battle: run the bot's own button handlers, with the bot's own signed button data --------
class _Popup:
    """Stands in for a Telegram callback so the join wall can answer it."""
    def __init__(self):
        self.text = ""

    async def answer(self, text=None, **kw):
        self.text = text or ""


ENTRIES = ("bag", "bs", "gch", "rnk", "brk", "shp", "gld", "wrd", "znp", "xgn")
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
    return web.json_response({"text": out.text, "rows": rows, "alert": out.alert,
                              "fight": await fight_view(uid) if code in ("bs", "ba") else None})


# ---- ability codex: built from the bot's own data and rule text, so it can never drift from the game --------------
async def codex(request):
    uid, user = await _user(request)
    lang = user.get("lang") or "fa"
    i = 0 if lang == "fa" else 1
    race = request.query.get("race") or (await get_char(uid) or {}).get("race")
    if race not in AB.RACE_SLOTS:
        race = "shinigami"
    groups, branches = [], []
    for _slot, fam, *_ in AB.RACE_SLOTS[race]:
        if fam in ("hado", "bakudo"):
            branches.append("had" if fam == "hado" else "bak")
        f = AB.FAMILIES.get(fam)
        if not f:
            continue
        cards = []
        for t in f["types"]:
            gate = AB.GATES.get(AB.gate_of(race, fam, t))
            cards.append({"name": t[lang if lang == "fa" else "en"], "text": AB.describe(t, 1, lang, race),
                          "tags": [AB.cost_text(t, 1, lang), f"⏳ {t['cd']}"] + ([f"🔒 {gate[i]}"] if gate else [])})
        groups.append({"name": f"{f['icon']} {f['fa' if i == 0 else 'en']}", "cards": cards})
    fixed = [{"name": AB.FIXED[x]["fa" if i == 0 else "en"], "text": AB.fixed_text(x, 1, lang), "tags": []}
             for x in AB.RACE_FIXED.get(race, []) if x in AB.FIXED]
    if fixed:
        groups.insert(0, {"name": "卍 " + ("فرم‌ها و ویژه‌ها" if i == 0 else "Forms"), "cards": fixed})
    for b in branches:
        title = ("هادو" if i == 0 else "Hadō") if b == "had" else ("باکودو" if i == 0 else "Bakudō")
        groups.append({"name": title, "cards": [{
            "name": f"{n} {KIDO_NAMES.get((b, n), '')}", "text": KD.icons(b, n),
            "tags": [f"{KD.cost_pct(b, n):g}% RE", f"⏳ {KD.spell_cd(n, b)}"] + (["📿"] if KD.needs_chant(n, b) else []),
        } for n in range(1, 100)]})
    return web.json_response({"race": race, "races": list(AB.RACE_SLOTS), "groups": groups})


async def fight_view(uid: int):
    from service_combat import active_pve
    doc = await active_pve(uid)
    if not doc:
        return None
    return {k: {"name": f.get("name"), "hp": int(f["hp"]), "maxHp": int(f["max_hp"]), "re": int(f["re"]),
                "maxRe": int(f["max_re"]), "gauge": int((f.get("x") or {}).get("gauge") or 0)}
            for k, f in ((s, doc["state"][s]) for s in ("a", "b"))} | {"sid": doc["sid"]}


# ---- structured data for the character, zanpakuto and shop screens (read only) ------------------------------------
async def hub(request):
    from handlers_items import price_mult
    from handlers_zanpakuto import _blade_label, _state
    from service_economy import shop_stock, slot_of

    uid, user = await _user(request)
    lang = user.get("lang") or "fa"
    ch, z = await _state(uid)
    if not ch:
        raise web.HTTPNotFound()

    def info(i):
        it = ALL[i]
        return {"id": i, "name": it.get(f"name_{lang}") or i, "desc": it.get(f"desc_{lang}"),
                "rarity": it.get("rarity"), "stats": it.get("stats") or {}}

    fields = sorted({f for f in map(slot_of, ALL.values()) if f})
    pm = await price_mult()
    shop = [{**info(i), "price": max(1, int(ALL[i]["base_price"] * pm)), "buy": make_cb("sb", i, uid)}
            for i in shop_stock(today(), ch.get("race"))]
    blade = None
    if ch.get("race") in ("shinigami", "visored"):
        btn = lambda code, arg="": make_cb(code, arg, uid)
        blade = {"name": _blade_label(z, lang), "bond": z.get("bond", 0), "shikai": bool(z.get("shikai")),
                 "bankai": bool(z.get("bankai")), "panel": btn("znp"), "train": btn("ztrn"),
                 "abilities": btn("znpa"), "choose": btn("znpb")}
    return web.json_response({"shop": shop, "blade": blade,
                              "gear": [info(ch[f]) for f in fields if ch.get(f) in ALL]})


# ---- Bleach frontier / rift / convergence ----------------------------------------------------
async def frontier(request):
    from service_bleach_frontier import frontier_state
    uid, _user_doc = await _user(request)
    return web.json_response(await frontier_state(uid))


async def frontier_rift(request):
    from data_bleach_frontier import RIFT_AFFIXES
    from service_bleach_frontier import start_rift
    uid, user = await _user(request)
    status, data = await start_rift(uid, user.get("lang") or "fa")
    if status != "ok":
        return web.json_response({"status": status})
    lang = user.get("lang") or "fa"
    affix = RIFT_AFFIXES[data["affix"]]["fa" if lang == "fa" else "en"]
    return web.json_response({"status": "ok", "dungeon": data["name_fa" if lang == "fa" else "name_en"],
                              "affix": affix, "fight": await fight_view(uid)})


async def frontier_convergence(request):
    from service_bleach_frontier import claim_convergence
    uid, _user_doc = await _user(request)
    status, data = await claim_convergence(uid)
    return web.json_response({"status": status, "data": data})


# ---- rankings, guild and achievements (read only) ------------------------------------------------------------------
async def social(request):
    from handlers_extras import ACHIEVEMENTS

    uid, user = await _user(request)
    fa = (user.get("lang") or "fa") == "fa"
    ch = await get_char(uid)
    if not ch:
        raise web.HTTPNotFound()
    gname = "name_fa" if fa else "name_en"

    async def top(field):
        docs = await col("characters").find({}, {"name": 1, field: 1, "user_id": 1}).sort(field, -1).limit(10).to_list(10)
        return [{"name": d.get("name"), "value": d.get(field, 0), "me": d.get("user_id") == uid} for d in docs]

    guilds = await col("guilds").find({}).sort("members", -1).limit(10).to_list(10)
    mine = None
    if ch.get("guild_id"):
        g = await col("guilds").find_one({"_id": ch["guild_id"]})
        if g:
            mem = await col("characters").find({"guild_id": g["_id"]}).sort("level", -1).limit(20).to_list(20)
            mine = {"name": g.get(gname), "members": g.get("members", 0), "bank": g.get("bank", 0),
                    "list": [{"name": m.get("name"), "value": m.get("level", 1), "me": m.get("user_id") == uid} for m in mem]}
    return web.json_response({
        "level": await top("level"), "rating": await top("rating"), "guild": mine,
        "guilds": [{"name": g.get(gname), "value": g.get("members", 0), "me": g["_id"] == ch.get("guild_id")} for g in guilds],
        "achievements": [{"name": f if fa else e, "have": min(ch.get(k, 0) or 0, n), "need": n} for k, n, f, e in ACHIEVEMENTS],
    })
