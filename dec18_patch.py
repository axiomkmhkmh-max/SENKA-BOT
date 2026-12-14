"""Dec 18: Season Rank quests (a random personal task that pays Battle Rank points) and the Risk Wheel (stake items, win double or lose them).

Installed by dec12_patch.install() (last in its list). The service hooks are installed at once; the two panels are registered a moment
later, once every handler module has been imported (same reason as dec16_patch: the registry is filled by the handlers).

Season Rank quests (code `bqs`, button inside the Battle Rank panel `brk`)
  * Every player has one active quest: clear a given dungeon, clear any 3 dungeons, win 12 normal battles or win 2 ranked duels.
  * Finishing it pays QUEST_POINTS Battle Rank points straight away (division chests are granted like after a battle).
  * At most QUEST_DAILY_CAP quests pay per day, and a quest can be re-rolled once per REROLL_SECONDS.

Risk Wheel (code `gmb`, button inside the wheels menu `whl`)
  * Stake 1-5 copies of one tradeable Rare+ item. WIN_P of the time you get double back, otherwise the stake is gone (an item sink).
  * At most GAMBLE_DAILY_CAP spins per day. Tune the knobs below.
"""
import asyncio
import logging
import random
import sys
import time

log = logging.getLogger("senka.dec18")

QUEST_POINTS = {"dgn_one": 300, "dgn_any": 250, "pve": 200, "duel": 250}   # tune here
QUEST_NEED = {"dgn_one": 1, "dgn_any": 3, "pve": 12, "duel": 2}
QUEST_DAILY_CAP = 3
REROLL_SECONDS = 6 * 3600

WIN_P = 0.45            # chance to win the stake back doubled
MAX_STAKE = 5
GAMBLE_DAILY_CAP = 15
STAKE_RARITIES = ("Rare", "Epic", "Legendary", "Mythic")
PER_PAGE = 8
_installed = False


def _fa(ctx):
    return ctx.lang == "fa"


def T(ctx, fa, en):
    return fa if ctx.lang == "fa" else en


async def _notify(uid, text):
    try:
        import webapi
        await webapi.BOT.send_message(uid, text)
    except Exception:
        log.info("dec18 message not delivered to %s", uid)


# ---- Battle Rank points -----------------------------------------------------------------------------------------------------------
async def add_points(uid: int, pts: int) -> dict:
    """Add rank points to this season (the same write as service_battlerank.apply, without the daily caps). -> {rp, rewards}"""
    from data_battlerank import division, season_of
    from database import col
    from service_battlerank import current, grant_reward
    from service_player import get_char
    now = time.time()
    season = season_of(now)
    ch = await get_char(uid)
    for _ in range(6):
        if ch is None:
            ch = await get_char(uid)
            if not ch:
                return {}
        rp0, claimed = current(ch, now)
        rp1 = rp0 + int(pts)
        k1 = division(rp1)
        new_divs = [k for k in range(0, k1 + 1) if k not in claimed]
        upd = {"$set": {"br": rp1, "br_season": season, "br_claimed": sorted(set(claimed) | set(new_divs)),
                        "br_best": max(k1, int(ch.get("br_best", 0) or 0) if ch.get("br_season") == season else k1)}}
        flt = {"user_id": uid, "br": ch.get("br"), "br_season": ch.get("br_season")}
        r = await col("characters").update_one(flt, upd)
        if getattr(r, "matched_count", r.modified_count):
            rewards = []
            for k in new_divs:
                rewards.append((k, await grant_reward(uid, ch.get("race", "human"), k)))
            return {"rp": rp1, "rewards": rewards}
        ch = None
    return {}


# ---- quests -----------------------------------------------------------------------------------------------------------------------
def describe(q: dict, L: str) -> str:
    import data_races as R
    k = q.get("k")
    if k == "dgn_one":
        d = R.DUNGEONS.get(q.get("d")) or {}
        name = d.get("fa" if L == "fa" else "en", q.get("d", "?"))
        return f"دانجن «{name}» را یک‌بار پاک‌سازی کن" if L == "fa" else f"Clear the dungeon “{name}” once"
    need = int(q.get("need", QUEST_NEED.get(k, 1)))
    if k == "dgn_any":
        return f"{need} دانجن (هر دانجنی) پاک‌سازی کن" if L == "fa" else f"Clear {need} dungeons (any)"
    if k == "pve":
        return f"{need} نبرد عادی را ببر" if L == "fa" else f"Win {need} normal battles"
    return f"{need} دوئل رنکی را ببر" if L == "fa" else f"Win {need} ranked duels"


async def assign(uid: int, ch: dict) -> dict:
    import data_races as R
    from data_battlerank import season_of
    from database import col
    lvl = int(ch.get("level", 1) or 1)
    cand = [d for d, v in R.DUNGEONS.items() if int(v.get("level", 1) or 1) <= lvl]
    kinds = ["dgn_any", "pve", "duel"] + (["dgn_one"] * 2 if cand else [])
    k = random.choice(kinds)
    q = {"k": k, "need": QUEST_NEED[k], "have": 0, "pts": QUEST_POINTS[k], "at": int(time.time() * 1000), "season": season_of(time.time())}
    if k == "dgn_one":
        q["d"] = random.choice(cand)
    await col("characters").update_one({"user_id": uid}, {"$set": {"sq": q}})
    return q


async def progress(uid: int, kind: str, dungeon_id: str = None) -> None:
    """kind: dgn | pve | duel. Counts one step of the active quest and pays it when it is finished."""
    from data_world import day_id
    from database import bump_counter, col
    from service_player import get_char
    ch = await get_char(uid)
    q = (ch or {}).get("sq")
    if not q or q.get("done"):
        return
    k = q.get("k")
    ok = ((kind == "dgn" and (k == "dgn_any" or (k == "dgn_one" and q.get("d") == dungeon_id))) or (kind == "pve" and k == "pve")
          or (kind == "duel" and k == "duel"))
    if not ok:
        return
    flt = {"user_id": uid, "sq.at": q["at"], "sq.done": {"$ne": True}}
    await col("characters").update_one(flt, {"$inc": {"sq.have": 1}})
    q = ((await get_char(uid)) or {}).get("sq") or {}
    if q.get("done") or int(q.get("have", 0)) < int(q.get("need", 1)):
        if not q.get("done"):
            await _notify(uid, f"🎯 ماموریت فصل: {int(q.get('have', 0))}/{int(q.get('need', 1))}\n{describe(q, 'fa')}")
        return
    claim = await col("characters").update_one(flt, {"$set": {"sq.done": True}})
    if not getattr(claim, "matched_count", claim.modified_count):
        return
    if not await bump_counter(f"sq:{uid}:{day_id()}", 1, QUEST_DAILY_CAP):
        await _notify(uid, "🎯 ماموریت فصل تمام شد، ولی سقف جایزه‌ی امروز پر است (سقف روزانه " + str(QUEST_DAILY_CAP) + " ماموریت).")
        return
    res = await add_points(uid, int(q.get("pts", 0)))
    from data_battlerank import title
    msg = f"🎯 <b>ماموریت فصل تمام شد!</b> +{int(q.get('pts', 0))} رنک نبرد"
    if res:
        msg += f"\n🎖 {title(res['rp'], 'fa')}"
        from fmt import nm
        for div, items in res.get("rewards") or []:
            if items:
                msg += "\n🎁 " + "، ".join(nm(i, "fa") for i in items)
    await _notify(uid, msg)


async def quest_panel(ctx, arg):
    from data_world import day_id
    from database import counter_get, try_cooldown
    from i18n import fnum
    from service_player import get_char
    from ui import Out, head, nav
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"), [nav(ctx)])
    L = ctx.lang
    q = ch.get("sq")
    note = ""
    if arg == "re" and q:
        if await try_cooldown(f"sqre:{ctx.uid}", REROLL_SECONDS):
            note = T(ctx, "⏳ تعویض ماموریت هر ۶ ساعت یک‌بار ممکن است.", "⏳ You can re-roll the quest once every 6 hours.")
        else:
            q = await assign(ctx.uid, ch)
    if not q or (q.get("done") and arg == "new"):
        q = await assign(ctx.uid, ch)
    done_today = 0
    try:
        done_today = int(await counter_get(f"sq:{ctx.uid}:{day_id()}") or 0)
    except Exception:
        pass
    lines = [T(ctx, "🎯 <b>ماموریت رنک فصل</b>\nبه‌جز نبرد و دوئل، با انجام کار هم رنک می‌گیری.", "🎯 <b>Season Rank quest</b>\nBesides battles and duels, finishing tasks also raises your rank."), ""]
    if q.get("done"):
        lines.append(T(ctx, f"✅ این ماموریت را انجام دادی: {describe(q, 'fa')}", f"✅ Quest finished: {describe(q, 'en')}"))
    else:
        lines.append(f"📌 {describe(q, L)}")
        lines.append(f"{fnum(int(q.get('have', 0)), L)}/{fnum(int(q.get('need', 1)), L)}")
    lines.append(T(ctx, f"🎁 جایزه: +{fnum(int(q.get('pts', 0)), L)} رنک نبرد", f"🎁 Reward: +{int(q.get('pts', 0))} Battle Rank"))
    lines.append(T(ctx, f"📅 امروز {fnum(done_today, L)}/{fnum(QUEST_DAILY_CAP, L)} ماموریت جایزه داده", f"📅 Today {done_today}/{QUEST_DAILY_CAP} quests paid"))
    if note:
        lines.append("\n" + note)
    rows = []
    if q.get("done"):
        rows.append([(T(ctx, "🎯 ماموریت تازه", "🎯 New quest"), "bqs", "new")])
    else:
        rows.append([(T(ctx, "🔄 تعویض ماموریت", "🔄 Re-roll"), "bqs", "re")])
    rows.append(nav(ctx, ("brk", "")))
    return Out(head(ctx, "ttl_brk") + "\n".join(lines), rows)


# ---- risk wheel -------------------------------------------------------------------------------------------------------------------
def _wtitle():
    from ui import SEP
    return f"⚔️ <b>𝖲𝖤𝖭𝖪𝖠</b> | <b>گردونه‌ها / Wheels</b>\n{SEP}\n"


def _stakeable(items: dict):
    from data_items import ALL
    out = []
    for iid, q in items.items():
        it = ALL.get(iid)
        if q > 0 and it and it.get("tradeable", True) and not it.get("special") and it.get("rarity") in STAKE_RARITIES:
            out.append((STAKE_RARITIES.index(it["rarity"]), iid, int(q)))
    out.sort(key=lambda x: (-x[0], x[1]))
    return out


async def gamble_home(ctx, arg):
    from fmt import nm
    from i18n import fnum
    from service_economy import inv_get
    from ui import Out, nav, pager
    L = ctx.lang
    items = (await inv_get(ctx.uid))["items"]
    lst = _stakeable(items)
    pages = max(1, -(-len(lst) // PER_PAGE))
    page = min(int(arg), pages - 1) if str(arg).isdigit() else 0
    text = T(ctx,
             f"🎲 <b>گردونه‌ی ریسک</b>\nیک آیتم (کمیاب به بالا، قابل‌معامله) را گرو بگذار؛ با شانس {round(WIN_P * 100)}٪ دو برابرش را پس می‌گیری، وگرنه از دست می‌دهی.\n"
             f"حداکثر {fnum(MAX_STAKE, L)} عدد در هر چرخش و {fnum(GAMBLE_DAILY_CAP, L)} چرخش در روز.\n\nکدام آیتم را گرو می‌گذاری؟",
             f"🎲 <b>Risk Wheel</b>\nStake an item (Rare or better, tradeable): {round(WIN_P * 100)}% you get double back, otherwise it is gone.\n"
             f"Up to {MAX_STAKE} copies per spin and {GAMBLE_DAILY_CAP} spins a day.\n\nWhich item do you stake?")
    rows = []
    if not lst:
        text += "\n\n" + T(ctx, "آیتم مناسبی در کوله‌ات نیست.", "You have no suitable item in your bag.")
    for _, iid, q in lst[page * PER_PAGE:(page + 1) * PER_PAGE]:
        rows.append([(f"{nm(iid, L)} ×{fnum(q, L)}", "gmp", iid)])
    bar = pager(ctx, "gmb", page, pages)
    if bar:
        rows.append(bar)
    rows.append(nav(ctx, ("whl", "")))
    return Out(_wtitle() + text, rows)


async def gamble_pick(ctx, arg):
    from fmt import nm
    from i18n import fnum
    from service_economy import inv_get
    from ui import Out, nav
    L = ctx.lang
    have = int((await inv_get(ctx.uid))["items"].get(arg, 0))
    if have <= 0:
        return await gamble_home(ctx, "")
    top = min(have, MAX_STAKE)
    opts = sorted({1, min(2, top), top})
    rows = [[(T(ctx, f"گرو: {fnum(n, L)} عدد", f"Stake {n}"), "gmg", f"{arg}:{n}") for n in opts]]
    rows.append(nav(ctx, ("gmb", "")))
    text = T(ctx, f"🎲 {nm(arg, L)} — داری: {fnum(have, L)}\nچندتا گرو می‌گذاری؟ (برد: {fnum(2, L)}× پس می‌گیری)",
             f"🎲 {nm(arg, L)} — you have {have}\nHow many do you stake? (a win pays 2×)")
    return Out(_wtitle() + text, rows)


async def gamble_go(ctx, arg):
    from data_items import ALL
    from data_world import day_id
    from database import bump_counter, try_cooldown
    from fmt import nm
    from i18n import fnum
    from service_economy import inv_add, inv_remove
    from ui import Out, nav
    L = ctx.lang
    iid, _, n = (arg or "").partition(":")
    it = ALL.get(iid)
    try:
        n = int(n)
    except ValueError:
        n = 0
    if not it or not (1 <= n <= MAX_STAKE) or not it.get("tradeable", True) or it.get("special") or it.get("rarity") not in STAKE_RARITIES:
        return Out(alert=T(ctx, "این آیتم قابل گرو گذاشتن نیست.", "This item cannot be staked."))
    if await try_cooldown(f"gmb:{ctx.uid}", 2):
        return Out(alert=T(ctx, "⏳ یک لحظه صبر کن.", "⏳ One moment."))
    if not await bump_counter(f"gmb:{ctx.uid}:{day_id()}", 1, GAMBLE_DAILY_CAP):
        return Out(alert=T(ctx, "سقف چرخش امروز پر است.", "Today's spin limit is reached."))
    if not await inv_remove(ctx.uid, iid, n):
        return Out(alert=T(ctx, "به اندازه‌ی کافی از این آیتم نداری.", "You do not have enough of this item."))
    won = random.random() < WIN_P
    if won:
        await inv_add(ctx.uid, iid, n * 2, force=True)
        text = T(ctx, f"🎲 <b>برنده شدی!</b>\n{nm(iid, L)} ×{fnum(n * 2, L)} به کوله‌ات اضافه شد.", f"🎲 <b>You won!</b>\n{nm(iid, L)} ×{n * 2} added to your bag.")
    else:
        text = T(ctx, f"🎲 <b>باختی.</b>\n{nm(iid, L)} ×{fnum(n, L)} از دست رفت.", f"🎲 <b>You lost.</b>\n{nm(iid, L)} ×{n} is gone.")
    rows = [[(T(ctx, "🎲 دوباره", "🎲 Again"), "gmb", "")], nav(ctx, ("whl", ""))]
    return Out(text, rows)


# ---- install ----------------------------------------------------------------------------------------------------------------------
def _rebind(orig, new):
    """Modules that did `from x import f` hold the old function: point every copy at the new one."""
    for mod in list(sys.modules.values()):
        try:
            d = mod.__dict__
        except Exception:
            continue
        for key, val in list(d.items()):
            if val is orig:
                d[key] = new


def _wrap_rows(fn, label_fa, label_en, code):
    async def wrapped(ctx, arg):
        out = await fn(ctx, arg)
        if out is not None and out.rows is not None and not any(b[1] == code for row in out.rows for b in row):
            out.rows.insert(max(0, len(out.rows) - 1), [(label_fa if ctx.lang == "fa" else label_en, code, "")])
        return out
    return wrapped


async def _late_install():
    try:
        for _ in range(240):
            if all(m in sys.modules for m in ("scheduler", "handlers_battlerank", "handlers_wheel")):
                break
            await asyncio.sleep(0.5)
        await asyncio.sleep(1.0)
        import ui
        reg = ui.REGISTRY
        reg["bqs"], reg["gmb"], reg["gmp"], reg["gmg"] = quest_panel, gamble_home, gamble_pick, gamble_go
        if "brk" in reg:
            reg["brk"] = _wrap_rows(reg["brk"], "🎯 ماموریت فصل", "🎯 Season quest", "bqs")
        if "whl" in reg:
            reg["whl"] = _wrap_rows(reg["whl"], "🎲 گردونه‌ی ریسک", "🎲 Risk Wheel", "gmb")
        log.info("dec18 panels installed")
    except Exception:
        log.exception("dec18 panels failed; quests and the risk wheel are off")


def install() -> bool:
    global _installed
    if _installed:
        return False
    import service_battlerank
    import service_cores
    orig_apply = service_battlerank.apply

    async def apply(uid, kind, *a, **kw):
        out = await orig_apply(uid, kind, *a, **kw)
        try:
            if kind == "win":
                await progress(uid, "pve")
            elif kind == "duel_win":
                await progress(uid, "duel")
        except Exception:
            log.exception("quest progress (battle) failed")
        return out

    apply.__wrapped__ = orig_apply
    _rebind(orig_apply, apply)
    service_battlerank.apply = apply

    orig_clear = service_cores.on_dungeon_clear

    async def on_dungeon_clear(uid, diff, dungeon_id):
        out = await orig_clear(uid, diff, dungeon_id)
        try:
            await progress(uid, "dgn", dungeon_id)
        except Exception:
            log.exception("quest progress (dungeon) failed")
        return out

    service_cores.on_dungeon_clear = on_dungeon_clear
    try:
        asyncio.get_running_loop().create_task(_late_install())
    except RuntimeError:
        log.warning("dec18: no running loop; panels not installed")
    _installed = True
    log.info("dec18 hooks installed")
    return True
