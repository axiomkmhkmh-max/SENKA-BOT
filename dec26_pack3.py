"""Dec 26, batch 3a: GHOST DUEL (Extras menu → 👻 Ghost duel).

The ranked duel needs two players online at the same time, which a small player base rarely has. A ghost duel is a duel against the
SAVED BUILD of another player (gear, blade, spells, race, all of it) played by the AI, whenever you want:

  * pick one of five opponents close to your level and rating (a new list every day, the same for you all day);
  * the fight is the normal fight panel (every button), built like the Hogyoku / battlefield shadow fights: duel rules, the ghost
    is an AI copy, the real player is never touched, notified or changed;
  * a win pays duel XP and coins (a share of a real duel's), and moves ONLY YOUR OWN rating (ghost_k x the normal gain / loss, scaled
    by the rating gap). The ghost's owner loses nothing, so a player who is offline cannot be farmed down;
  * limits: `ghost_daily` fights a day, one fight a day per opponent, opponents within GHOST_LEVEL_BAND levels, the usual ranked minimum level
    and the one-hour new-account wait; giving up counts as a loss.

No menu of the game was rewritten: the button is added to the Extras hub the way dec20 adds its boss-skills button, the fight panel and the
result card of a ghost fight are wrapped (handlers_combat.battle_panel / _pve_result) and the settlement is wrapped (service_combat.pve_settle).
A ghost battle is an ordinary `mode: pve` battle whose `dungeon` block is {"ghost": True, "tgt": <uid>, ...}.

Live knobs (read with .get): ghost_on (1), ghost_daily (5), ghost_k (0.5).
Installed by dec12_patch.install(). The pure helpers import nothing from the game, so tests can load this file on its own.
"""
import asyncio
import logging
import random as _random
import sys
import time
import uuid

log = logging.getLogger("senka.dec26c")

GHOST_LEVEL_BAND = 20   # an opponent may be at most this many levels above or below you
DEFAULT_DAILY = 5
DEFAULT_K = 0.5
LIST_SIZE = 5
LEVEL_PULL = 40         # one level of difference counts like this many rating points when the opponents are ordered
_installed = False


# ---- pure helpers (tests call these) ------------------------------------------------------------------------------------------
def closeness(me_level: int, me_rating: int, row: dict) -> int:
    return abs(int(row.get("rating", 0) or 0) - int(me_rating)) + LEVEL_PULL * abs(int(row["level"]) - int(me_level))


def candidate_rows(me_uid, me_level, me_rating, rows, band=GHOST_LEVEL_BAND, min_level=1, n=LIST_SIZE, seed=""):
    """Up to n opponents out of `rows` ({user_id, name, level, rating}): never yourself, inside the level band, the closest ones,
    picked in a seeded order so the same player sees the same list all day. Returned closest first."""
    pool = [r for r in rows if r["user_id"] != me_uid and int(r["level"]) >= int(min_level) and abs(int(r["level"]) - int(me_level)) <= band]
    pool.sort(key=lambda r: (closeness(me_level, me_rating, r), r["user_id"]))
    near = pool[:3 * n]
    _random.Random(seed).shuffle(near)
    return sorted(near[:n], key=lambda r: (closeness(me_level, me_rating, r), r["user_id"]))


def rating_delta(win: bool, my_rating: int, foe_rating: int, base: int, k: float = DEFAULT_K) -> int:
    """Rating points of a ghost fight for the challenger only: the normal duel formula (a stronger ghost pays more and costs less)."""
    diff = (int(foe_rating) - int(my_rating)) / 800
    scale = max(0.6, min(1.5, 1 + diff)) if win else max(0.6, min(1.5, 1 - diff))
    return max(1, int(int(base) * scale * float(k)))


# ---- service ---------------------------------------------------------------------------------------------------------------------
async def ghost_start(uid: int, lang: str, tgt: int):
    """-> (status, extra). status: ok (extra = the battle) / off / self / noreg / notfound / minlevel / gap / new / busy / limit / again."""
    import service_combat as SC
    from data_world import day_id
    from database import bump_counter, col, game_settings
    from service_player import get_char
    st = await game_settings()
    if not int(st.get("ghost_on", 1)):
        return "off", None
    if uid == tgt:
        return "self", None
    ch, tch = await get_char(uid), await get_char(tgt)
    if not ch:
        return "noreg", None
    if not tch:
        return "notfound", None
    need = int(st["pvp_min_level"])
    if int(ch["level"]) < need or int(tch["level"]) < need:
        return "minlevel", need
    if abs(int(ch["level"]) - int(tch["level"])) > GHOST_LEVEL_BAND:
        return "gap", GHOST_LEVEL_BAND
    if time.time() - float(ch.get("created_at", 0) or 0) < 3600:
        return "new", None
    if await SC.active_pve(uid) or await SC.duel_busy(uid):
        return "busy", None
    day = day_id()
    cap = int(st.get("ghost_daily", DEFAULT_DAILY))
    k1, k2 = f"ghost:{uid}:{day}", f"ghostt:{uid}:{tgt}:{day}"
    if not await bump_counter(k1, 1, cap, 24):
        return "limit", cap
    if not await bump_counter(k2, 1, 1, 24):
        await col("counters").update_one({"key": k1}, {"$inc": {"n": -1}})
        return "again", None
    try:
        doc = await _build(uid, lang, ch, tch)
    except Exception:  # a crashed start must not burn the day's tries
        for k in (k1, k2):
            await col("counters").update_one({"key": k}, {"$inc": {"n": -1}})
        raise
    return "ok", doc


async def _build(uid: int, lang: str, ch: dict, tch: dict):
    import engine as E
    import service_combat as SC
    from database import col
    from service_fightfx import start as fx_start
    rng = _random.Random()
    player = await SC.build_player(ch)
    foe = await SC.build_player(tch, name="👻 " + str(tch.get("name", "?")))
    foe["ai"] = True
    foe["foe"] = "pve"   # same as the battlefield / Hogyoku shadows: an AI copy of a real build
    state = E.new_state(player, foe, rng, pvp=True)
    fx_start(state, rng, challenge=False)
    E.run_ai(state, rng)
    now = int(time.time())
    doc = {"sid": uuid.uuid4().hex[:8], "user_id": uid, "mode": "pve", "state": state, "status": "active", "rev": 0,
           "created_at": now, "expire_at": SC._exp(), "scale": 1.0, "elite": False, "mini": False, "lvl": int(ch["level"]),
           "dungeon": {"ghost": True, "tgt": int(tch["user_id"]), "tgt_name": str(tch.get("name", "?")), "t0": now},
           "trial": None, "loc": ch.get("location"), "lang": lang}
    await col("battles").insert_one(doc)
    return doc


async def _finish(uid: int, tgt: int, win: bool, draw: bool = False) -> dict:
    """Pay / charge the challenger. Only the challenger's rating moves."""
    import service_combat as SC
    from database import col, game_settings
    from service_log import log_event
    from service_player import add_coins, add_xp, get_char
    gs = await game_settings()
    ch, tch = await get_char(uid), (await get_char(tgt)) or {}
    my, foe_r = int(ch.get("rating", 0) or 0), int(tch.get("rating", 0) or 0)
    k = float(gs.get("ghost_k", DEFAULT_K))
    res = {"draw": draw, "win": win, "name": str(tch.get("name", "?")), "delta": 0, "rating": my, "xp": 0, "coins": 0}
    if draw:
        return res
    if win:
        base = _random.randint(int(gs["pvp_gain_min"]), int(gs["pvp_gain_max"]))
        delta = rating_delta(True, my, foe_r, base, k)
        await col("characters").update_one({"user_id": uid}, {"$inc": {"rating": delta, "ghost_w": 1}})
        xp = int(SC.duel_xp(int(ch["level"]), gs, 0.6))
        coins = int((60 + int(ch["level"]) * 4) * float(gs["coin_rate"]) * 0.5)
        _c, _lv, got = await add_xp(uid, xp, "ghost")
        await add_coins(uid, coins, "ghost")
        res.update(delta=delta, rating=my + delta, xp=int(got), coins=coins)
    else:
        base = _random.randint(int(gs["pvp_loss_min"]), int(gs["pvp_loss_max"]))
        new = max(0, my - rating_delta(False, my, foe_r, base, k))
        await col("characters").update_one({"user_id": uid}, {"$set": {"rating": new}, "$inc": {"ghost_l": 1}})
        res.update(delta=new - my, rating=new)
    try:
        log_event("pvp", uid, f"دوئل شبح: {'برد' if win else 'باخت'} مقابل {res['name']} ({tgt}) | رتبه {res['delta']:+d}", ghost=True)
    except Exception:
        log.exception("dec26c: log_event failed")
    return res


async def ghost_settle(doc: dict):
    """Called instead of service_combat.pve_settle for a ghost battle."""
    from database import col
    claimed = await col("battles").find_one_and_update({"sid": doc["sid"], "status": "active"}, {"$set": {"status": "done"}})
    if not claimed:
        return None
    st, d = doc["state"], doc["dungeon"]
    winner = st.get("winner")
    res = await _finish(doc["user_id"], int(d["tgt"]), winner == "a", draw=winner not in ("a", "b"))
    return {"win": winner == "a", "xp": res["xp"], "coins": res["coins"], "drop": None, "levels": 0, "next": None,
            "dungeon_done": False, "ghost": res}


async def ghost_forfeit(uid: int, sid: str):
    """Giving up counts as a loss. -> the result dict, or None when there was no open ghost fight."""
    from database import col
    doc = await col("battles").find_one_and_update(
        {"sid": sid, "user_id": uid, "mode": "pve", "status": "active", "dungeon.ghost": True}, {"$set": {"status": "done"}})
    if not doc:
        return None
    return await _finish(uid, int(doc["dungeon"]["tgt"]), False)


# ---- panels ------------------------------------------------------------------------------------------------------------------------
_ERR = {
    "off": ("دوئل شبح فعلاً خاموشه.", "Ghost duels are switched off."),
    "self": ("با شبح خودت نمی‌تونی بجنگی.", "You cannot fight your own ghost."),
    "noreg": ("اول ثبت‌نام کن.", "Register first."),
    "notfound": ("این بازیکن پیدا نشد.", "That player was not found."),
    "minlevel": ("سطح کم است (حداقل {n}).", "Level too low (minimum {n})."),
    "gap": ("اختلاف سطح بیش از {n} است.", "The level gap is more than {n}."),
    "new": ("اکانتت تازه‌ساخته؛ یه ساعت بعد بیا.", "Your account is too new; come back in an hour."),
    "busy": ("همین الان در یه نبرد هستی.", "You are already in a fight."),
    "limit": ("سقف امروز ({n} دوئل شبح) پر شد.", "Today's limit ({n} ghost duels) is used up."),
    "again": ("امروز با این شبح جنگیدی؛ فردا یا شبح دیگه.", "You already fought this ghost today; try another or tomorrow."),
}


def _T(ctx, fa, en):
    return fa if ctx.lang == "fa" else en


async def gd_list(ctx, arg):
    from data_world import day_id
    from database import col, counter_get, game_settings
    from i18n import esc, fnum
    from service_player import get_char
    from ui import Out, nav
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"))
    st = await game_settings()
    if not int(st.get("ghost_on", 1)):
        return Out(alert=_T(ctx, *_ERR["off"]))
    lvl, rating, need = int(ch["level"]), int(ch.get("rating", 0) or 0), int(st["pvp_min_level"])
    rows = await col("characters").find(
        {"user_id": {"$ne": ctx.uid}, "level": {"$gte": max(need, lvl - GHOST_LEVEL_BAND), "$lte": lvl + GHOST_LEVEL_BAND}},
        {"user_id": 1, "name": 1, "level": 1, "rating": 1}).limit(150).to_list(150)
    day = day_id()
    picks = candidate_rows(ctx.uid, lvl, rating, rows, min_level=need, seed=f"{ctx.uid}:{day}")
    cap = int(st.get("ghost_daily", DEFAULT_DAILY))
    used = await counter_get(f"ghost:{ctx.uid}:{day}")
    head = _T(ctx, "👻 <b>دوئل شبح</b>\nبا نسخهٔ ذخیره‌شدهٔ یک بازیکن می‌جنگی؛ آنلاین بودن اون لازم نیست و هیچ‌چیز ازش کم نمی‌شه. "
                  "برد = تجربه + سکه + رتبهٔ تو بالا می‌ره؛ باخت فقط رتبهٔ تو رو پایین می‌آره.",
                  "👻 <b>Ghost duel</b>\nFight the saved build of a real player. They do not have to be online and lose nothing. "
                  "A win pays XP, coins and raises YOUR rating; a loss only lowers yours.")
    head += _T(ctx, f"\n\n🎫 امروز: {fnum(used, ctx.lang)}/{fnum(cap, ctx.lang)}", f"\n\n🎫 Today: {used}/{cap}")
    if not picks:
        return Out(head + _T(ctx, "\n\nالان حریف مناسبی در بازهٔ سطحت نیست.", "\n\nNo suitable opponent in your level range right now."),
                   [nav(ctx, ("xf", ""))])
    btns = [[(f"👻 {r['name']} · Lv {r['level']} · 🏅 {int(r.get('rating', 0) or 0)}"[:60], "gds", str(r["user_id"]))] for r in picks]
    btns.append(nav(ctx, ("xf", "")))
    return Out(head, btns)


async def gd_start(ctx, arg):
    from ui import Out
    if not (arg or "").isdigit():
        return Out()
    status, extra = await ghost_start(ctx.uid, ctx.lang, int(arg))
    if status != "ok":
        fa, en = _ERR.get(status, ("نشد.", "Not possible."))
        return Out(alert=_T(ctx, fa, en).replace("{n}", str(extra or "")))
    import handlers_combat as HC
    return await HC.battle_panel(ctx, extra, [])


def _result_lines(ctx, g: dict) -> list:
    from i18n import esc, fnum
    L = ctx.lang
    if g["draw"]:
        return [_T(ctx, f"🤝 مساوی با شبح {esc(g['name'])}؛ هیچ‌چیز عوض نشد.", f"🤝 A draw with the ghost of {esc(g['name'])}; nothing changes.")]
    out = [_T(ctx, f"👻 {'شبح' } {esc(g['name'])} را شکست دادی!" if g["win"] else f"👻 شبح {esc(g['name'])} برنده شد.",
               f"👻 You beat the ghost of {esc(g['name'])}!" if g["win"] else f"👻 The ghost of {esc(g['name'])} won.")]
    out.append(("🔺 " if g["delta"] > 0 else "🔻 ") + _T(ctx, f"رتبه: {fnum(g['rating'], L)} ({g['delta']:+d})", f"Rating: {g['rating']} ({g['delta']:+d})"))
    if g["xp"] or g["coins"]:
        out.append(_T(ctx, f"📈 +{fnum(g['xp'], L)} تجربه · +{fnum(g['coins'], L)} 🪙", f"📈 +{g['xp']} XP · +{g['coins']} 🪙"))
    return out


async def gd_forfeit(ctx, arg):
    from ui import Out, head, nav
    g = await ghost_forfeit(ctx.uid, arg)
    if not g:
        return Out(alert=_T(ctx, "نبرد شبح بازی نیست.", "No open ghost fight."))
    text = head(ctx, "ttl_bt") + _T(ctx, "🏳️ تسلیم شدی؛ این باخت حساب می‌شه.", "🏳️ You yielded; it counts as a loss.") + "\n" + "\n".join(_result_lines(ctx, g))
    return Out(text, [[(_T(ctx, "👻 حریف دیگه", "👻 Another ghost"), "gdl", "")], nav(ctx, ("xf", ""))])


# ---- hooks ---------------------------------------------------------------------------------------------------------------------------
def _rebind(orig, new):
    for mod in list(sys.modules.values()):
        try:
            d = mod.__dict__
        except Exception:
            continue
        for key, val in list(d.items()):
            if val is orig:
                d[key] = new


def _install_settle():
    import service_combat as SC
    orig = SC.pve_settle

    async def pve_settle(doc):
        if ((doc or {}).get("dungeon") or {}).get("ghost"):
            return await ghost_settle(doc)
        return await orig(doc)

    pve_settle.__wrapped__ = orig
    _rebind(orig, pve_settle)
    SC.pve_settle = pve_settle


def _wrap_panel(orig):
    async def battle_panel(ctx, doc, events=None):
        d = (doc or {}).get("dungeon") or {}
        if not d.get("ghost"):
            return await orig(ctx, doc, events)
        out = await orig(ctx, {**doc, "dungeon": None}, events)   # no dungeon block: the plain title, the Flee button is removed below
        out.rows = [r for r in (([b for b in row if len(b) < 2 or b[1] != "bf"] for row in (out.rows or []))) if r]
        if not doc["state"].get("done"):
            out.rows.append([(_T(ctx, "🏳️ تسلیم (محسوب باخت)", "🏳️ Yield (counts as a loss)"), "gdf", doc["sid"])])
        out.text = _T(ctx, f"👻 <b>دوئل شبح</b> — {d.get('tgt_name', '?')}\n", f"👻 <b>Ghost duel</b> — {d.get('tgt_name', '?')}\n") + out.text
        return out
    battle_panel.__wrapped__ = orig
    return battle_panel


def _wrap_result(orig):
    async def _pve_result(ctx, doc, ev, o):
        g = (o or {}).get("ghost")
        if not g:
            return await orig(ctx, doc, ev, o)
        from render import battle_text
        from ui import Out, head, nav
        text = battle_text(ctx.lang, doc["state"], ev, head(ctx, "ttl_bt")) + "\n\n" + "\n".join(_result_lines(ctx, g))
        return Out(text, [[(_T(ctx, "👻 حریف دیگه", "👻 Another ghost"), "gdl", "")], nav(ctx, ("xf", ""))])
    _pve_result.__wrapped__ = orig
    return _pve_result


def _wrap_hub(fn):
    async def extras_hub_with_ghost(ctx, arg):
        out = await fn(ctx, arg)
        try:
            if out is not None and out.rows and not any(len(b) > 1 and b[1] == "gdl" for row in out.rows for b in row):
                out.rows.insert(max(0, len(out.rows) - 1), [(_T(ctx, "👻 دوئل شبح", "👻 Ghost duel"), "gdl", "")])
        except Exception:
            log.exception("dec26c: ghost button not added")
        return out
    extras_hub_with_ghost.__wrapped__ = fn
    return extras_hub_with_ghost


async def _late_install():
    try:
        for _ in range(240):
            if all(m in sys.modules for m in ("handlers_combat", "handlers_extras", "scheduler")):
                break
            await asyncio.sleep(0.5)
        await asyncio.sleep(1.0)
        import handlers_combat as HC
        import ui
        orig_panel, orig_result = HC.battle_panel, HC._pve_result
        new_panel, new_result = _wrap_panel(orig_panel), _wrap_result(orig_result)
        _rebind(orig_panel, new_panel)
        _rebind(orig_result, new_result)
        HC.battle_panel, HC._pve_result = new_panel, new_result
        reg = ui.REGISTRY
        reg["gdl"], reg["gds"], reg["gdf"] = gd_list, gd_start, gd_forfeit
        if "xf" in reg:
            reg["xf"] = _wrap_hub(reg["xf"])
        log.info("dec26c: ghost duel panels installed")
    except Exception:
        log.exception("dec26c: ghost duel panels failed; ghost duels are off")


def install() -> bool:
    global _installed
    if _installed:
        return False
    _install_settle()
    try:
        asyncio.get_running_loop().create_task(_late_install())
    except RuntimeError:
        log.warning("dec26c: no running loop; ghost duel panels not installed")
    _installed = True
    log.info("dec26c: ghost duel installed")
    return True
