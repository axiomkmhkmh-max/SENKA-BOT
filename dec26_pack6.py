"""Dec 26, batch 6: SEASON GOALS + REPUTATION (category 4) and GROUP WEEKLY GOALS + MENTOR REWARDS (category 5).

No existing menu was rewritten and no existing number changed: one new button in the Extras hub (🏆 Season goals), four new panels, and
the progress is counted by wrapping three functions the game already runs (service_combat.pve_settle, service_world.boss_hit,
service_worldcore.season_add) the same way batches 2-4 do.

  1. SEASON GOALS. Every season has 4 big goals, picked out of a pool of 7 by the season id (the same for every player, different each
     season): clear Soul Tower floors, pass Captain Trials, win ghost duels, finish dungeons, hit the world boss, win PvE fights, earn season
     points. Progress counts only while the goal is active. The moment a goal is full it pays by itself (coins + reputation); all four
     give the season TITLE (kept forever in the reputation file, shown in the panel) and one extra drop.
  2. REPUTATION (آوازه). Goals, ghost wins, captain trials and the mentor rewards add reputation. Five tiers (30 / 80 / 160 / 300 / 500):
     each pays ONCE (coins, from tier 2 also an item drop) through the claim button of the panel. Reputation never resets.
  3. GROUP WEEKLY GOAL. The bot remembers the last group a player used the bot in (`characters.home_chat`). What a player does (the same
     events as the season goals, with weights) fills ONE weekly bar of that group. The target grows with the group size (so a small
     group has a small target). When the bar is full every member who gave at least GG_MIN points claims a reward once.
  4. MENTOR REWARD. The MASTER is paid when an apprentice passes a level milestone (every 10 levels: coins, reputation, and an item every
     30 levels) and a bigger bonus when an apprentice graduates. Each milestone pays once per apprentice (the mentorship document keeps
     `rw`). Nothing the apprentice gets is reduced.

Live knobs (read with .get): sg_on 1 | sg_k 1.0 (goal targets x) | gg_on 1 | gg_k 1.0 (group target x) | mentor_rw_on 1 | mentor_coin_k 40.
Installed by dec12_patch.install() (last in the list). The pure helpers import nothing from the game, so tests can load this file alone.
"""
import asyncio
import functools
import inspect
import logging
import random as _random
import sys
import time

log = logging.getLogger("senka.dec26f")
_installed = False

# ---- season goals (pure data) ---------------------------------------------------------------------------------------------------------
GOALS_PER_SEASON = 4
POOL = (
    {"k": "tower", "fa": "طبقه‌های برج روح را رد کن", "en": "Clear Soul Tower floors", "n": 25, "rep": 20},
    {"k": "capt", "fa": "آزمون کاپیتان را بگذران", "en": "Pass Captain Trials", "n": 2, "rep": 30},
    {"k": "ghost", "fa": "دوئل شبح را ببر", "en": "Win ghost duels", "n": 6, "rep": 20},
    {"k": "dung", "fa": "دانجن را تمام کن", "en": "Finish dungeons", "n": 10, "rep": 20},
    {"k": "bosshit", "fa": "به باس جهانی ضربه بزن", "en": "Hit the world boss", "n": 30, "rep": 15},
    {"k": "pve", "fa": "نبرد های PvE را ببر", "en": "Win PvE fights", "n": 50, "rep": 15},
    {"k": "pts", "fa": "امتیاز فصل جمع کن", "en": "Earn season points", "n": 250, "rep": 20},
)
TITLE_REP = 40                      # extra reputation for finishing all four goals
REP_EVENT = {"ghost": 2, "capt": 3}  # reputation per event (the goals themselves pay the rest)
REP_TIERS = (30, 80, 160, 300, 500)
TIER_NAMES = (("بی‌نام", "Unknown"), ("شناخته‌شده", "Known"), ("نام‌آور", "Renowned"), ("قهرمان", "Hero"),
              ("اسطوره", "Legend"), ("افسانه", "Mythic"))

# ---- group goal -----------------------------------------------------------------------------------------------------------------------------
GG_BASE, GG_PER_MEMBER, GG_MEMBER_CAP, GG_MIN = 150, 30, 30, 5
GG_WEIGHT = {"pve": 1, "ghost": 3, "capt": 6, "tower": 2, "dung": 4, "bosshit": 1}   # points a player adds to the group bar per event
GG_GOAL_BONUS = 10                                                                  # a finished season goal adds this to the bar

# ---- mentor ---------------------------------------------------------------------------------------------------------------------------------
MENTOR_STEP = 10            # a milestone every 10 levels of the apprentice
MENTOR_ITEM_EVERY = 30      # an item drop every 30 levels
MENTOR_COIN_K = 40          # coins = K x milestone level x coin_rate
MENTOR_REP = 8
GRAD_COIN_K = 120           # graduation: coins = K x the master's level x coin_rate
GRAD_REP = 25


# ---- pure helpers (tests call these) -----------------------------------------------------------------------------------------------------
def goals_for_season(sid, pool=POOL, n=GOALS_PER_SEASON) -> list:
    """The goals of a season: the same list for every player, a different one each season."""
    rnd = _random.Random(f"sg:{int(sid)}")
    return rnd.sample(list(pool), min(int(n), len(pool)))


def goal_target(g: dict, k: float = 1.0) -> int:
    return max(1, int(round(int(g["n"]) * float(k))))


def progress_of(doc, key: str) -> int:
    return int(((doc or {}).get("p") or {}).get(key, 0) or 0)


def bar(cur: int, tot: int, n: int = 10) -> str:
    k = 0 if tot <= 0 else max(0, min(n, int(n * min(cur, tot) / tot)))
    return "█" * k + "░" * (n - k)


def tier_of(pts: int) -> int:
    return sum(1 for need in REP_TIERS if int(pts) >= need)


def claimable_tiers(pts: int, claimed) -> list:
    got = {int(c) for c in (claimed or [])}
    return [i for i in range(1, len(REP_TIERS) + 1) if int(pts) >= REP_TIERS[i - 1] and i not in got]


def next_tier_need(pts: int):
    t = tier_of(pts)
    return REP_TIERS[t] if t < len(REP_TIERS) else None


def tier_coins(tier: int, level: int, rate: float = 1.0) -> int:
    return int((400 * int(tier) + 10 * int(level) * int(tier)) * float(rate))


def group_target(members, k: float = 1.0) -> int:
    m = min(GG_MEMBER_CAP, max(3, int(members or 0)))
    return max(1, int((GG_BASE + GG_PER_MEMBER * m) * float(k)))


def metrics_of_settle(doc, out) -> list:
    """[(metric, n)] a settled PvE fight adds to goals, reputation and the group bar. A ghost duel only counts as a ghost win."""
    if not out or not out.get("win"):
        return []
    d = (doc or {}).get("dungeon") or {}
    if d.get("ghost"):
        return [("ghost", 1)] if (out.get("ghost") or {}).get("win") else []
    res = [("pve", 1)]
    if d.get("tower"):
        res.append(("tower", 1))
    if out.get("captain"):
        res.append(("capt", 1))
    if out.get("dungeon_done"):
        res.append(("dung", 1))
    return res


def milestone_of(level: int) -> int:
    """The highest milestone level an apprentice has reached (0 below the first)."""
    return (int(level) // MENTOR_STEP) * MENTOR_STEP


def mentor_coins(milestone: int, rate: float = 1.0, k: float = MENTOR_COIN_K) -> int:
    return int(float(k) * int(milestone) * float(rate))


def mentor_item(milestone: int) -> bool:
    return int(milestone) > 0 and int(milestone) % MENTOR_ITEM_EVERY == 0


def _T(ctx, fa, en):
    return fa if ctx.lang == "fa" else en


# ---- storage helpers -------------------------------------------------------------------------------------------------------------------------
async def _season():
    from service_worldcore import get_world
    ws, _ev = await get_world()
    s = ws["season"]
    return int(s["id"]), int(s.get("end", 0) or 0)


async def _rate():
    from database import game_settings
    st = await game_settings()
    return st, float(st.get("coin_rate", 1.0) or 1.0)


async def _rep_add(uid: int, n: int, **extra):
    from database import col
    inc = {"pts": int(n)}
    for k, v in extra.items():
        inc[k] = int(v)
    if inc["pts"] == 0 and len(inc) == 1:
        return
    await col("reputation").update_one({"_id": int(uid)}, {"$inc": inc}, upsert=True)


async def _drop(uid: int, mult: float, floor_idx: int):
    """One item drop into the bag (forced, so a full bag never eats a reward). -> the item id or None."""
    from service_economy import inv_add, roll_drop
    iid = await roll_drop(uid, source_mult=mult, floor_idx=floor_idx)
    if iid and await inv_add(uid, iid, 1, force=True):
        return iid
    return None


async def _group_add(uid: int, w: int):
    from data_world import week_id
    from database import col
    if w <= 0:
        return
    row = await col("characters").find_one({"user_id": int(uid)}, {"home_chat": 1})
    chat = (row or {}).get("home_chat")
    if not chat:
        return
    wk = week_id()
    await col("group_goals").update_one({"_id": f"{wk}:{chat}"}, {"$inc": {"pts": int(w), f"by.{int(uid)}": int(w)},
                                        "$setOnInsert": {"week": wk, "chat": chat}}, upsert=True)


# ---- counting -----------------------------------------------------------------------------------------------------------------------------------
async def _pay_goal(uid: int, sid: int, g: dict, st: dict, rate: float):
    from service_player import add_coins, get_char
    ch = await get_char(uid)
    lvl = int((ch or {}).get("level", 1))
    coins = int((200 + 6 * lvl) * rate)
    await add_coins(uid, coins, "season_goal")
    await _rep_add(uid, int(g["rep"]))
    await _group_add(uid, GG_GOAL_BONUS)
    return coins


async def _season_progress(uid: int, metric: str, n: int, st: dict):
    from database import col
    sid, _end = await _season()
    k = float(st.get("sg_k", 1.0))
    goals = goals_for_season(sid)
    mine = [g for g in goals if g["k"] == metric]
    if not mine:
        return
    from pymongo import ReturnDocument
    doc = await col("season_goals").find_one_and_update(
        {"_id": f"{sid}:{uid}"}, {"$inc": {f"p.{metric}": int(n)}, "$setOnInsert": {"season": sid, "user_id": int(uid)}},
        upsert=True, return_document=ReturnDocument.AFTER)
    rate = float(st.get("coin_rate", 1.0) or 1.0)
    for g in mine:
        if progress_of(doc, g["k"]) < goal_target(g, k):
            continue
        r = await col("season_goals").update_one({"_id": f"{sid}:{uid}", "done": {"$ne": g["k"]}}, {"$addToSet": {"done": g["k"]}})
        if not getattr(r, "modified_count", 0):
            continue   # already paid (a parallel event got there first)
        await _pay_goal(uid, sid, g, st, rate)
        fresh = await col("season_goals").find_one({"_id": f"{sid}:{uid}"})
        if len(set((fresh or {}).get("done") or [])) >= len(goals):
            t = await col("season_goals").update_one({"_id": f"{sid}:{uid}", "title": {"$ne": True}}, {"$set": {"title": True}})
            if getattr(t, "modified_count", 0):
                await col("reputation").update_one({"_id": int(uid)}, {"$addToSet": {"titles": int(sid)}}, upsert=True)
                await _rep_add(uid, TITLE_REP)
                await _drop(uid, 2.0, 3)


async def record(uid: int, metric: str, n: int = 1):
    """One thing a player did. Never raises into the game."""
    try:
        from database import game_settings
        st = await game_settings()
        if not int(st.get("sg_on", 1)):
            return
        await _season_progress(int(uid), metric, int(n), st)
        if REP_EVENT.get(metric):
            await _rep_add(int(uid), REP_EVENT[metric] * int(n))
        if int(st.get("gg_on", 1)):
            await _group_add(int(uid), GG_WEIGHT.get(metric, 0) * int(n))
    except Exception:
        log.exception("dec26f: could not record %s for %s", metric, uid)


# ---- panels ---------------------------------------------------------------------------------------------------------------------------------------
async def sg_panel(ctx, arg):
    from database import col
    from i18n import fnum
    from ui import Out, nav
    L = ctx.lang
    sid, end = await _season()
    st, _rate_ = await _rate()
    if not int(st.get("sg_on", 1)):
        return Out(alert=_T(ctx, "اهداف فصل فعلاً خاموشه.", "Season goals are switched off."))
    k = float(st.get("sg_k", 1.0))
    doc = await col("season_goals").find_one({"_id": f"{sid}:{ctx.uid}"})
    done = set((doc or {}).get("done") or [])
    days = max(0, (end - int(time.time())) // 86400) if end else 0
    lines = [_T(ctx, f"🏆 <b>اهداف فصل {fnum(sid, L)}</b>  <i>({fnum(days, L)} روز مانده)</i>",
                    f"🏆 <b>Season {sid} goals</b>  <i>({days} days left)</i>")]
    goals = goals_for_season(sid)
    for g in goals:
        cur, tot = progress_of(doc, g["k"]), goal_target(g, k)
        mark = "✅" if g["k"] in done else "▫️"
        lines.append(f"{mark} {g['fa'] if L == 'fa' else g['en']}\n    {bar(cur, tot)} {fnum(min(cur, tot), L)}/{fnum(tot, L)}")
    if len(done) >= len(goals):
        lines.append(_T(ctx, "👑 هر چهار هدف تمام شد؛ عنوان فصل مال توست.", "👑 All four done: the season title is yours."))
    else:
        lines.append(_T(ctx, "🎁 هر هدف به محض پر شدن خودش سکه و آوازه می‌دهد؛ چهارتایش = عنوان فصل + یک دراپ.",
                        "🎁 Each goal pays coins and reputation the moment it fills; all four = the season title + a drop."))
    rows = []
    rows.append([(_T(ctx, "🎖 پنل آوازه", "🎖 Reputation panel"), "s6p", "")])
    rows.append([(_T(ctx, "👥 هدف هفتگی گروه", "👥 Group weekly goal"), "s6g", "")])
    rows.append(nav(ctx, ("xf", "")))
    return Out("\n".join(lines), rows)


async def rep_panel(ctx, arg):
    from database import col
    from i18n import fnum
    from ui import Out, nav
    L = ctx.lang
    rep = await col("reputation").find_one({"_id": int(ctx.uid)}) or {}
    pts = int(rep.get("pts", 0))
    tier = tier_of(pts)
    nxt = next_tier_need(pts)
    lines = [_T(ctx, f"🎖 <b>آوازهٔ تو</b>", f"🎖 <b>Your reputation</b>")]
    lines.append(_T(ctx, f"امتیاز: <b>{fnum(pts, L)}</b> · درجه: <b>{TIER_NAMES[tier][0]}</b>",
                    f"Points: <b>{pts}</b> · Rank: <b>{TIER_NAMES[tier][1]}</b>"))
    lines.append(_T(ctx, f"درجهٔ بعدی: {fnum(nxt, L)} آوازه", f"Next rank: {nxt} reputation") if nxt else _T(ctx, "به بالاترین درجه رسیده‌ای.", "You have reached the highest rank."))
    lines.append("")
    for idx, need in enumerate(REP_TIERS, 1):
        status = "✅" if idx in {int(x) for x in (rep.get("claimed") or [])} else ("🎁" if pts >= need else "▫️")
        lines.append(f"{status} {TIER_NAMES[idx][0] if L == 'fa' else TIER_NAMES[idx][1]} — {fnum(need, L)}")
    if rep.get("titles"):
        lines.append("")
        lines.append(_T(ctx, "👑 عنوان‌ها: ", "👑 Titles: ") + " · ".join(_T(ctx, f"قهرمان فصل {fnum(s, L)}", f"Season {s} Champion") for s in sorted(rep["titles"])))
    if rep.get("mentor_coins"):
        lines.append(_T(ctx, f"🧑‍🏫 مجموع پاداش مربی‌گری: {fnum(rep['mentor_coins'], L)} سکه",
                        f"🧑‍🏫 Total mentoring rewards: {rep['mentor_coins']} coins"))
    rows = []
    if claimable_tiers(pts, rep.get("claimed")):
        rows.append([(_T(ctx, "🎁 دریافت جوایز آماده", "🎁 Claim available rewards"), "s6r", "")])
    rows.append(nav(ctx, ("s6l", "")))
    return Out("\n".join(lines), rows)


async def rep_claim(ctx, arg):
    from database import col
    from i18n import fnum
    from service_economy import inv_add
    from service_player import add_coins, get_char
    from data_items import iname
    from ui import Out
    rep = await col("reputation").find_one({"_id": int(ctx.uid)}) or {}
    todo = claimable_tiers(int(rep.get("pts", 0)), rep.get("claimed"))
    if not todo:
        return Out(alert=_T(ctx, "جایزهٔ آماده‌ای نیست.", "Nothing to claim."))
    _st, rate = await _rate()
    ch = await get_char(ctx.uid)
    lvl = int((ch or {}).get("level", 1))
    got_c, items = 0, []
    for i in todo:
        r = await col("reputation").update_one({"_id": int(ctx.uid), "claimed": {"$ne": i}}, {"$addToSet": {"claimed": i}})
        if not getattr(r, "modified_count", 0):
            continue
        c = tier_coins(i, lvl, rate)
        await add_coins(ctx.uid, c, "reputation")
        got_c += c
        if i >= 2:
            iid = await _drop(ctx.uid, 1.0 + 0.4 * i, min(4, i))
            if iid:
                items.append(iid)
    text = _T(ctx, f"🎖 جایزهٔ آوازه گرفتی: +{fnum(got_c, ctx.lang)} 🪙", f"🎖 Reputation reward: +{got_c} 🪙")
    if items:
        text += "\n" + " · ".join(f"🎁 {iname(i, ctx.lang)}" for i in items)
    return Out(alert=text[:190])


async def gg_panel(ctx, arg):
    from data_world import week_id
    from database import col, game_settings
    from i18n import esc, fnum
    from service_player import get_char
    from ui import Out, nav
    L = ctx.lang
    st = await game_settings()
    back = [nav(ctx, ("s6l", ""))]
    if not int(st.get("gg_on", 1)):
        return Out(alert=_T(ctx, "هدف گروه فعلاً خاموشه.", "Group goals are switched off."))
    ch = await get_char(ctx.uid)
    chat = ctx.chat_id if ctx.chat_type in ("group", "supergroup") else (ch or {}).get("home_chat")
    if not chat:
        return Out(_T(ctx, "👥 <b>هدف هفتگی گروه</b>\n\nهنوز گروهی برایت ثبت نشده. یک‌بار در گروهی که ربات داخلشه یک دکمهٔ ربات را بزن؛ از آن به بعد فعالیتت به آن گروه حساب می‌شود.",
                       "👥 <b>Group weekly goal</b>\n\nNo group is set for you yet. Press any bot button once in a group the bot is in; from then on your activity counts for that group."), back)
    if ctx.chat_type in ("group", "supergroup") and (ch or {}).get("home_chat") != chat:
        await col("characters").update_one({"user_id": ctx.uid}, {"$set": {"home_chat": chat}})
    g = await col("groups").find_one({"chat_id": chat}) or {}
    target = group_target(g.get("members"), float(st.get("gg_k", 1.0)))
    wk = week_id()
    doc = await col("group_goals").find_one({"_id": f"{wk}:{chat}"}) or {}
    pts, mine = int(doc.get("pts", 0)), int((doc.get("by") or {}).get(str(ctx.uid), 0))
    full = pts >= target
    text = _T(ctx, f"👥 <b>هدف هفتگی گروه</b> — {esc(g.get('title') or str(chat))}\n\n", f"👥 <b>Group weekly goal</b> — {esc(g.get('title') or str(chat))}\n\n")
    text += f"{bar(pts, target, 12)} {fnum(min(pts, target), L)}/{fnum(target, L)}\n"
    text += _T(ctx, f"👤 سهم تو: {fnum(mine, L)} (برای جایزه حداقل {fnum(GG_MIN, L)})\n", f"👤 Your share: {mine} (at least {GG_MIN} to claim)\n")
    text += _T(ctx, "هر نبرد، دانجن، ضربه به باس، دوئل شبح و آزمون کاپیتان از اعضای گروه نوار را پر می‌کند.",
                "Fights, dungeons, boss hits, ghost duels and captain trials of the group's members fill the bar.")
    rows = []
    paid = {int(x) for x in (doc.get("paid") or [])}
    if full and mine >= GG_MIN and ctx.uid not in paid:
        rows.append([(_T(ctx, "🎁 دریافت جایزهٔ گروه", "🎁 Claim group reward"), "s6c", str(chat))])
    elif full and ctx.uid in paid:
        text += _T(ctx, "\n\n✅ جایزه‌ات را گرفتی.", "\n\n✅ You claimed your reward.")
    rows.extend(back)
    return Out(text, rows)


async def gg_claim(ctx, arg):
    from data_items import iname
    from data_world import week_id
    from database import col, game_settings
    from i18n import fnum
    from service_player import add_coins, get_char
    from ui import Out
    try:
        chat = int(arg)
    except (TypeError, ValueError):
        return Out()
    st = await game_settings()
    g = await col("groups").find_one({"chat_id": chat}) or {}
    target = group_target(g.get("members"), float(st.get("gg_k", 1.0)))
    key = f"{week_id()}:{chat}"
    doc = await col("group_goals").find_one({"_id": key}) or {}
    if int(doc.get("pts", 0)) < target or int((doc.get("by") or {}).get(str(ctx.uid), 0)) < GG_MIN:
        return Out(alert=_T(ctx, "هنوز نه نوار پر شده نه سهمت کافیه.", "The bar is not full or your share is too small."))
    r = await col("group_goals").update_one({"_id": key, "paid": {"$ne": int(ctx.uid)}}, {"$addToSet": {"paid": int(ctx.uid)}})
    if not getattr(r, "modified_count", 0):
        return Out(alert=_T(ctx, "این جایزه را قبلاً گرفتی.", "You already claimed it."))
    _s, rate = await _rate()
    ch = await get_char(ctx.uid)
    coins = int((150 + 5 * int((ch or {}).get("level", 1))) * rate)
    await add_coins(ctx.uid, coins, "group_goal")
    await _rep_add(ctx.uid, 5)
    iid = await _drop(ctx.uid, 1.5, 2)
    text = _T(ctx, f"🎁 جایزهٔ گروه: +{fnum(coins, ctx.lang)} 🪙", f"🎁 Group reward: +{coins} 🪙")
    if iid:
        text += f" · {iname(iid, ctx.lang)}"
    return Out(alert=text[:190])


# ---- mentor rewards ------------------------------------------------------------------------------------------------------------------------
async def _mentor_milestone(uid: int, ch: dict):
    """An apprentice (the character carries `mentor`) may have passed a milestone: pay the MASTER once per milestone."""
    from database import col
    m = milestone_of(int(ch.get("level", 1)))
    if m < MENTOR_STEP:
        return
    doc = await col("mentorships").find_one_and_update({"_id": int(uid), "rw": {"$not": {"$gte": m}}}, {"$set": {"rw": m}})
    if not doc:
        return
    from service_player import add_coins
    st, rate = await _rate()
    if not int(st.get("mentor_rw_on", 1)):
        return
    master = int(doc["master"])
    coins = mentor_coins(m, rate, float(st.get("mentor_coin_k", MENTOR_COIN_K)))
    await add_coins(master, coins, "mentor_milestone")
    await _rep_add(master, MENTOR_REP, mentor_coins=coins)
    if mentor_item(m):
        await _drop(master, 1.5, 2)


async def _mentor_graduates(master: int, graduates: list):
    from database import col
    from service_player import add_coins, get_char
    st, rate = await _rate()
    if not int(st.get("mentor_rw_on", 1)):
        return
    mch = await get_char(master)
    for app in graduates:
        try:   # one graduation pays once: the marker document is unique per apprentice
            await col("mentor_grad").insert_one({"_id": int(app), "master": int(master), "at": int(time.time())})
        except Exception:
            continue
        coins = int(GRAD_COIN_K * int((mch or {}).get("level", 1)) * rate)
        await add_coins(master, coins, "mentor_graduate")
        await _rep_add(master, GRAD_REP, mentor_coins=coins)
        await _drop(master, 2.0, 3)


# ---- hooks ---------------------------------------------------------------------------------------------------------------------------------------
def _rebind(orig, new):
    for mod in list(sys.modules.values()):
        try:
            d = mod.__dict__
        except Exception:
            continue
        for key, val in list(d.items()):
            if val is orig:
                d[key] = new


def _install_events():
    import service_combat as SC
    import service_world as SW
    import service_worldcore as WC

    o_settle = SC.pve_settle

    async def pve_settle(doc):
        out = await o_settle(doc)
        try:
            for metric, n in metrics_of_settle(doc, out):
                await record(doc["user_id"], metric, n)
        except Exception:
            log.exception("dec26f: settle counting failed; the fight result is untouched")
        return out
    pve_settle.__wrapped__ = o_settle
    _rebind(o_settle, pve_settle)
    SC.pve_settle = pve_settle

    o_hit = SW.boss_hit

    async def boss_hit(uid, sid):
        status, data = await o_hit(uid, sid)
        if status == "hit":
            await record(uid, "bosshit", 1)
        return status, data
    boss_hit.__wrapped__ = o_hit
    _rebind(o_hit, boss_hit)
    SW.boss_hit = boss_hit

    o_pts = WC.season_add

    async def season_add(uid, pts, name=None):
        res = await o_pts(uid, pts, name)
        try:
            if int(pts) > 0:
                await record(uid, "pts", int(pts))
        except Exception:
            log.exception("dec26f: season points counting failed")
        return res
    season_add.__wrapped__ = o_pts
    _rebind(o_pts, season_add)
    WC.season_add = season_add


def _install_mentor():
    import service_mentor as SM
    import service_player as SP

    o_xp = SP.add_xp

    async def add_xp(uid, *a, **kw):
        res = await o_xp(uid, *a, **kw)
        try:
            ch = res[0] if isinstance(res, (tuple, list)) and res else None
            if ch and ch.get("mentor"):
                await _mentor_milestone(int(uid), ch)
        except Exception:
            log.exception("dec26f: mentor milestone failed; the XP was paid")
        return res
    add_xp.__wrapped__ = o_xp
    _rebind(o_xp, add_xp)
    SP.add_xp = add_xp

    o_share = SM.share_to_apprentices

    async def share_to_apprentices(master_uid, got, master_ch=None):
        res = await o_share(master_uid, got, master_ch)
        try:
            if res and res.get("graduated"):
                await _mentor_graduates(int(master_uid), list(res["graduated"]))
        except Exception:
            log.exception("dec26f: graduation reward failed")
        return res
    share_to_apprentices.__wrapped__ = o_share
    _rebind(o_share, share_to_apprentices)
    SM.share_to_apprentices = share_to_apprentices


_HOME: dict = {}


def _track(fn):
    """Remember the last group a player pressed a bot button in (their group for the weekly goal). Throttled: one write per 10 minutes."""
    @functools.wraps(fn)
    async def tracked(ctx, arg):
        try:
            if getattr(ctx, "chat_type", "") in ("group", "supergroup"):
                last = _HOME.get(ctx.uid)
                if not last or last[0] != ctx.chat_id or time.time() - last[1] > 600:
                    _HOME[ctx.uid] = (ctx.chat_id, time.time())
                    from database import col
                    await col("characters").update_one({"user_id": ctx.uid}, {"$set": {"home_chat": ctx.chat_id}})
        except Exception:
            log.exception("dec26f: home group not recorded")
        out = fn(ctx, arg)
        return await out if inspect.isawaitable(out) else out
    tracked.__dec26f__ = True
    return tracked


def _wrap_hub(fn):
    async def extras_hub_with_goals(ctx, arg):
        out = await fn(ctx, arg)
        try:
            if out is not None and out.rows and not any(len(b) > 1 and b[1] == "s6l" for row in out.rows for b in row):
                out.rows.insert(max(0, len(out.rows) - 1), [(_T(ctx, "🏆 اهداف فصل و آوازه", "🏆 Season goals & reputation"), "s6l", "")])
        except Exception:
            log.exception("dec26f: goals button not added")
        return out
    extras_hub_with_goals.__wrapped__ = fn
    return extras_hub_with_goals


async def _late_install():
    try:
        for _ in range(240):
            if all(m in sys.modules for m in ("handlers_extras", "scheduler")):
                break
            await asyncio.sleep(0.5)
        await asyncio.sleep(2.0)
        import ui
        reg = ui.REGISTRY
        reg["s6l"], reg["s6p"], reg["s6r"], reg["s6g"], reg["s6c"] = sg_panel, rep_panel, rep_claim, gg_panel, gg_claim
        if "xf" in reg:
            reg["xf"] = _wrap_hub(reg["xf"])
        for code, fn in list(reg.items()):
            if not getattr(fn, "__dec26f__", False) and code not in ("s6l", "s6p", "s6r", "s6g", "s6c"):
                reg[code] = _track(fn)
        log.info("dec26f: season goals, reputation and group goal panels installed")
    except Exception:
        log.exception("dec26f: panels failed; only the counting is on")


def install() -> bool:
    global _installed
    if _installed:
        return False
    ok = False
    for name, fn in (("event counting", _install_events), ("mentor rewards", _install_mentor)):
        try:
            fn()
            ok = True
            log.info("dec26f: %s installed", name)
        except Exception:
            log.exception("dec26f: %s failed; that part is off", name)
    try:
        asyncio.get_running_loop().create_task(_late_install())
    except RuntimeError:
        log.warning("dec26f: no running loop; panels not installed")
    _installed = True
    return ok
