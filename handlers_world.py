"""Panels for the shared world (hub, boss helpers, events, territories, season, chronicle, here/aid/traces,
bounties) and for item roles (craft, tempering, evolution, relics, cosmetics, pets). Also the broadcast
helpers the scheduler uses. UI stays word + simple buttons."""
import asyncio
import logging
import time

from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
from aiogram.types import InlineKeyboardMarkup

from effects import RELIC_MAX_LVL, relic_level_mult
import craftinfo
from data_crafting import (GROUPS, PET_ROLES, evo_next, evo_stage, player_bonus, plan_inputs, race_title_ev, tagged_name, temper_recipe, _fits)
from data_items import ALL
from data_races import LOCATIONS, RACES
from data_weapons import RARITIES, RARITY_ICON
from data_world import EVENTS, KEY_PTS, week_id
from database import col, game_settings
from fmt import item_card, nm, pet_line
from i18n import bar, esc, fnum
from render import both, boss_text, gl, glang, pick
from security import make_cb
from service_crafting import (RECIPE_BY_ID, RECIPES, craft, craft_blocker, cosmetic_remove, cosmetic_wear, evo_start, pet_activate, recipes_for, relic_attune, relic_upgrade_coins, relic_upgrade_cost,
                              relic_release, scaled_coins, temper)
from service_economy import PETS, inv_get
from service_interact import (MARK_ICON, MARKS, bounty_board, bounty_place, bounty_total, crowd, crowd_counts, find_by_name, leave_trace, send_aid)
from service_player import get_char
from service_world import active_boss, broadcast_groups, group_doc
from service_worldcore import chronicle_text, get_world, mods_for
from service_worldstate import event_block_reason, event_contribute_key, event_key_status, season_top, territory_board, territory_owners
from service_territory_war import active_siege, start_siege
from ui import INPUTS, Out, action, chunk, head, input_handler, make_button, markup, nav
from service_pace import bulk_slot

log = logging.getLogger("senka.hworld")
PER_PAGE = 6


def loc_name(loc_id: str, lang: str) -> str:
    return LOCATIONS[loc_id]["fa" if lang == "fa" else "en"]


def ev_name(ctx_or_lang, kind: str) -> str:
    from i18n import t
    lang = getattr(ctx_or_lang, "lang", ctx_or_lang)
    return f"{EVENTS[kind]['icon']} {t(lang, 'ev_' + kind + '_name')}"


def _mins(sec: int) -> int:
    return max(0, int(sec)) // 60 + 1


# ---- small shared text blocks ------------------------------------------------------------------------------------------
async def world_line(ctx, ch: dict) -> str:
    """Two compact lines for the home panel: the world's pulse and the active event."""
    ws, ev = await get_world()
    L = ctx.lang
    line = ctx.t("wrd_line", threat=fnum(ws.get("threat", 20), L), stab=fnum(ws.get("stability", 70), L),
                 rei=fnum((ws.get("reishi") or {}).get(ch["location"], 50), L))
    if ev:
        line += "\n" + ctx.t("wrd_event_line", ev=ev_name(ctx, ev["kind"]), p=fnum(min(100, ev["progress"] * 100 // max(1, ev["goal"])), L),
                             m=fnum(_mins(ev["end_at"] - time.time()), L))
    try:  # Dec 1: the automatic race and the XP happy hour are always visible on the home panel
        from handlers_race import happy_line, race_line
        for extra in (await race_line(L), await happy_line(L)):
            if extra:
                line += "\n" + extra
    except Exception:
        pass
    return line


def _boss_line(ctx, b) -> str:
    L = ctx.lang
    if b:
        return ctx.t("wrd_boss_on", name=esc(b["name_fa" if L == "fa" else "name_en"]), p=fnum(max(0, b["hp"]) * 100 // b["max_hp"], L),
                     m=fnum(_mins(b["expires_at"] - time.time()), L))
    return ""


# ---- hub ------------------------------------------------------------------------------------------------------------------
@action("wrd")
async def world_hub(ctx, arg):
    ch = await get_char(ctx.uid)
    L = ctx.lang
    ws, ev = await get_world(force=True)
    wm = await mods_for(ch["location"])
    b = await active_boss()
    lines = [head(ctx, "ttl_wrd") + "<i>" + pick(ctx.lang, "epi_wrd") + "</i>\n\n",
             ctx.t("wrd_vars", threat=fnum(ws.get("threat", 20), L), tbar=bar(ws.get("threat", 20), 100, 8),
                   stab=fnum(ws.get("stability", 70), L), sbar=bar(ws.get("stability", 70), 100, 8),
                   rei=fnum(wm["reishi"], L), rbar=bar(wm["reishi"], 100, 8), loc=loc_name(ch["location"], L)),
             ctx.t("wrd_effects", enemy=fnum(round((wm["enemy"] - 1) * 100), L), drop=fnum(round((wm["drop"] - 1) * 100), L),
                   xp=fnum(round((wm["xp"] - 1) * 100), L), price=fnum(round((wm["price"] - 1) * 100), L))]
    if ev:
        lines.append(ctx.t("wrd_event_line", ev=ev_name(ctx, ev["kind"]), p=fnum(min(100, ev["progress"] * 100 // max(1, ev["goal"])), L),
                           m=fnum(_mins(ev["end_at"] - time.time()), L)))
    bl = _boss_line(ctx, b)
    lines.append(bl or ctx.t("wrd_boss_next", m=fnum(_mins(ws.get("next_boss_at", 0) - time.time()), L)))
    chron = await chronicle_text(L, 4)
    if chron:
        lines += ["", ctx.t("wrd_chron_title"), chron]
    rows = [[(ctx.t("m_boss"), "bossinfo", ""), (ctx.t("m_evt"), "evt", "")],
            [(ctx.t("m_ter"), "ter", ""), (ctx.t("m_hre"), "hre", "")],
            [(ctx.t("m_bty"), "bty", ""), (ctx.t("m_ssn"), "ssn", "")],
            [(ctx.t("m_chr"), "chr", "")],
            [("جهان زنده و اکتشاف" if L == "fa" else "Living World & Exploration", "lwv", "")], nav(ctx)]
    return Out("\n".join(lines), rows)


@action("chr")
async def chronicle_panel(ctx, arg):
    text = await chronicle_text(ctx.lang, 12)
    return Out(head(ctx, "ttl_chr") + (text or ctx.t("chr_empty")), [nav(ctx, ("wrd", ""))])


# ---- world events -----------------------------------------------------------------------------------------------------------------
async def event_text(ctx, ev) -> str:
    L = ctx.lang
    contrib = {int(k): v for k, v in (ev.get("contrib") or {}).items()}
    top = sorted(contrib.items(), key=lambda kv: -kv[1])[:5]
    nmap = ev.get("nm") or {}
    lines = [head(ctx, "ttl_evt"), f"<b>{ev_name(ctx, ev['kind'])}</b>", f"<i>{ctx.t('ev_' + ev['kind'] + '_desc')}</i>",
             f"{bar(min(ev['progress'], ev['goal']), ev['goal'], 14)} {fnum(ev['progress'], L)}/{fnum(ev['goal'], L)}",
             ctx.t("evt_left", m=fnum(_mins(ev["end_at"] - time.time()), L)), ctx.t("evt_mine", n=fnum(contrib.get(ctx.uid, 0), L))]
    why = await event_block_reason(ctx.uid) if not contrib.get(ctx.uid) else None
    if why:
        lines.append(ctx.t("evt_why_" + why))
    for i, (uid, pts) in enumerate(top):
        lines.append(f"{['🥇', '🥈', '🥉', '4.', '5.'][i]} {esc(nmap.get(str(uid), '?'))} — {fnum(pts, L)}")
    return "\n".join(lines)


@action("evt")
async def event_panel(ctx, arg):
    ws, ev = await get_world(force=True)
    L = ctx.lang
    if not ev:
        return Out(head(ctx, "ttl_evt") + ctx.t("evt_none", m=fnum(_mins(ws.get("next_event_at", 0) - time.time()), L)), [nav(ctx, ("wrd", ""))])
    inv = await inv_get(ctx.uid)
    keys = [i for i, q in inv["items"].items() if q > 0 and (ALL.get(i, {}).get("effect") or {}).get("type") == "key"]
    keys.sort(key=lambda i: -KEY_PTS.get(ALL[i]["effect"]["diff"], 1))
    if EVENTS.get(ev["kind"], {}).get("pts", {}).get("key", 0) <= 0:
        keys = []  # this event takes no key offerings: show no key buttons that could only fail
    rows = [[(f"🗝️ {nm(i, L)} (+{KEY_PTS.get(ALL[i]['effect']['diff'], 1)})".replace("<", "").replace(">", ""), "evk", i)] for i in keys[:5]]
    used, kcap = await event_key_status(ctx.uid)
    text = await event_text(ctx, ev) + "\n\n" + ctx.t("evt_keyhint") + "\n" + ctx.t("evt_keyquota", used=fnum(used, L), cap=fnum(kcap, L))
    from data_war import WARS
    if ev["kind"] in WARS:  # every event is a war: its battlefield is one tap away
        from handlers_war import war_line
        text += "\n\n" + war_line(L, ev["kind"])
        rows.insert(0, [(ctx.t("m_war"), "war", "")])
    return Out(text, rows + [nav(ctx, ("wrd", ""))])


@action("evk")
async def event_key(ctx, arg):
    r, pts = await event_contribute_key(ctx.uid, arg)
    if r != "ok":
        return Out(alert=ctx.t("evt_e_" + r))
    out = await event_panel(ctx, "")
    out.alert = ctx.t("evt_key_ok", n=fnum(pts, ctx.lang))
    return out


# ---- territories --------------------------------------------------------------------------------------------------------------------
@action("ter")
async def territory_panel(ctx, arg):
    ch = await get_char(ctx.uid)
    L = ctx.lang
    st = await game_settings()
    owner, top = await territory_board(ch["location"])
    owners = await territory_owners()
    lines = [head(ctx, "ttl_ter") + "<i>" + pick(ctx.lang, "epi_ter") + "</i>\n\n", ctx.t("ter_body", loc=loc_name(ch["location"], L), buff=fnum(round(float(st["terr_buff_pct"]) * 100), L),
                                         tax=fnum(round(float(st["terr_tax_pct"]) * 100), L))]
    if owner and owner.get("owner"):
        lines.append(ctx.t("ter_owner", g=esc(owner["owner_fa" if L == "fa" else "owner_en"])))
    else:
        lines.append(ctx.t("ter_free"))
    if top:
        lines.append(ctx.t("ter_top"))
        for i, (gid, fa, en, pts) in enumerate(top):
            lines.append(f"{['🥇', '🥈', '🥉'][i]} {esc(fa if L == 'fa' else en)} — {fnum(pts, L)}" + (" ⭐" if gid == ch.get("guild_id") else ""))
    lines.append(ctx.t("ter_rules", n=fnum(st["terr_min_members"], L), s=fnum(st["terr_min_score"], L)))
    lines.append("")
    for lid in LOCATIONS:
        o = owners.get(lid)
        lines.append(f"{'📍' if lid == ch['location'] else '▫️'} {loc_name(lid, L)}: " + (f"🏴 {esc(o['owner_fa' if L == 'fa' else 'owner_en'])}" if o else "—"))
    rows = []
    siege = await active_siege(ch["location"])
    if siege:
        left = max(0, int(siege["end_at"] - time.time()))
        side = "attack" if ch.get("guild_id") == siege["attacker"] else "defend" if ch.get("guild_id") == siege["defender"] else None
        lines += ["", "⚔️ <b>" + ("محاصره‌ی فعال" if L == "fa" else "Active siege") + "</b>",
                  (f"{esc(siege['attacker_name_fa' if L == 'fa' else 'attacker_name_en'])}  {siege['score']['attack']} — "
                   f"{siege['score']['defend']}  {esc(siege['defender_name_fa' if L == 'fa' else 'defender_name_en'])}"),
                  (f"زمان باقی‌مانده: {left // 3600}ساعت و {left % 3600 // 60}دقیقه" if L == "fa" else
                   f"Time left: {left // 3600}h {left % 3600 // 60}m")]
        if side:
            lines.append("فعالیت‌های نبردی در این منطقه برای سمت گیلدت امتیاز می‌آورد." if L == "fa" else
                         "Combat activity in this region scores points for your guild.")
    elif owner and owner.get("owner") and ch.get("guild_id") and ch.get("guild_role") in ("leader", "officer") and owner["owner"] != ch["guild_id"]:
        rows.append([("⚔️ آغاز محاصره" if L == "fa" else "⚔️ Start siege", "tws", "")])
    rows += [[(ctx.t("m_gld"), "gld", "")], nav(ctx, ("wrd", ""))]
    return Out("\n".join(lines), rows)


@action("tws")
async def territory_siege_start(ctx, arg):
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"), [nav(ctx)])
    status, data = await start_siege(ctx.uid, ch["location"])
    messages = {
        "character": ("کاراکتر پیدا نشد.", "Character not found."),
        "guild": ("ابتدا عضو یک گیلد شو.", "Join a guild first."),
        "role": ("فقط رهبر یا افسر گیلد می‌تواند محاصره را آغاز کند.", "Only a guild leader or officer can start a siege."),
        "unclaimed": ("این قلمرو هنوز مالک ندارد؛ از رقابت هفتگی استفاده کن.", "This territory is unclaimed; use the weekly territory contest."),
        "own": ("گیلد خودت مالک این قلمرو است.", "Your guild already owns this territory."),
        "small": ("گیلد برای محاصره حداقل به تعداد اعضای تعیین‌شده نیاز دارد.", "Your guild does not meet the minimum member requirement."),
        "disabled": ("جنگ قلمروها فعلاً غیرفعال است.", "Territory warfare is currently disabled."),
        "level": ("سطح تو برای آغاز محاصره کافی نیست.", "Your level is too low to start a siege."),
        "young": ("حساب تو هنوز شرایط سنی شرکت در محاصره را ندارد.", "Your account is too new to start a siege."),
        "active": ("در این منطقه محاصره‌ی فعالی در جریان است.", "A siege is already active here."),
        "busy": ("آغاز محاصره ممکن نشد؛ دوباره تلاش کن.", "The siege could not be started; try again."),
    }
    if status != "ok":
        out = await territory_panel(ctx, "")
        out.alert = messages.get(status, messages["busy"])[0 if ctx.lang == "fa" else 1]
        return out
    out = await territory_panel(ctx, "")
    out.alert = "محاصره‌ی سه‌ساعته آغاز شد. فعالیت‌های جنگی در این منطقه امتیاز می‌آورند." if ctx.lang == "fa" else "The three-hour siege has begun. Combat activity in this region now scores for your side."
    return out


# ---- here: crowd, aid, traces -------------------------------------------------------------------------------------------------------
@action("hre")
async def here_panel(ctx, arg):
    ch = await get_char(ctx.uid)
    L = ctx.lang
    st = await game_settings()
    total, others = await crowd(ch["location"], ctx.uid)
    from datetime import datetime, timezone
    traces = await col("traces").count_documents({"loc": ch["location"], "active": True, "expire_at": {"$gt": datetime.now(timezone.utc)}})
    lines = [head(ctx, "ttl_hre") + "<i>" + pick(ctx.lang, "epi_hre") + "</i>\n\n", ctx.t("hre_body", loc=loc_name(ch["location"], L), n=fnum(total, L), tr=fnum(traces, L),
                                         cost=fnum(st["trace_cost"], L), en=fnum(st["aid_energy"], L))]
    rows = []
    for o in others:
        from data_crafting import cosmetic_tag
        tag = cosmetic_tag(o, ALL)
        rows.append((f"💞 {tag} {o['name']} · {ctx.t('lbl_level')} {o['level']}".replace("  ", " "), "aid", str(o["user_id"])))
    rows = chunk(rows, 1)
    rows.append([(f"{MARK_ICON[m]} {fnum(st['trace_cost'], L)}🪙", "trc", m) for m in MARKS])
    rows.append(nav(ctx, ("wrd", "")))
    return Out("\n".join(lines), rows)


@action("aid")
async def aid_do(ctx, arg):
    if not arg.isdigit():
        return Out()
    r, data = await send_aid(ctx.uid, int(arg))
    if r != "ok":
        return Out(alert=ctx.t("aid_e_" + r, n=data or 0))
    try:
        tl = await _user_lang(int(arg))
        from i18n import t
        await ctx.bot.send_message(int(arg), t(tl, "aid_dm", name=esc(data["me"]), n=fnum(data["n"], tl)))
    except Exception:
        pass
    out = await here_panel(ctx, "")
    out.alert = ctx.t("aid_ok", name=data["name"], n=data["n"])
    return out


async def _user_lang(uid: int) -> str:
    from service_player import user_lang
    return (await user_lang(uid)) or "en"


@action("trc")
async def trace_do(ctx, arg):
    r, extra = await leave_trace(ctx.uid, arg)
    if r != "ok":
        return Out(alert=ctx.t("trc_e_" + r, n=extra or 0))
    out = await here_panel(ctx, "")
    out.alert = ctx.t("trc_ok", icon=MARK_ICON[arg])
    return out


# ---- bounties -----------------------------------------------------------------------------------------------------------------------------
@action("bty")
async def bounty_panel(ctx, arg):
    L = ctx.lang
    st = await game_settings()
    board = await bounty_board(5)
    lines = [head(ctx, "ttl_bty") + "<i>" + pick(ctx.lang, "epi_bty") + "</i>\n\n", ctx.t("bty_body", fee=fnum(round(float(st["bounty_fee"]) * 100), L), lvl=fnum(st["bounty_min_level"], L),
                                         hrs=fnum(st["bounty_hours"], L))]
    if board:
        for i, b in enumerate(board):
            lines.append(f"🎯 {esc(b['name'])} ({ctx.t('lbl_level')} {fnum(b['level'], L)}) — {fnum(b['amount'], L)} 🪙")
    else:
        lines.append(ctx.t("bty_none"))
    from service_hunters import profile as hunter_profile, top_hunters
    mine = await hunter_profile(ctx.uid)
    rank = mine["rank"]
    rank_name = rank["fa" if L == "fa" else "en"]
    from service_hunters import is_gotei_hunter
    hunter_role = await is_gotei_hunter(ctx.uid)
    lines += ["", ctx.t("hunter_role" if hunter_role else "criminal_role"),
              ctx.t("hunter_career", rank=rank_name, claims=fnum(mine.get("claims", 0), L),
                    earned=fnum(mine.get("earned", 0), L)), ctx.t("bty_rules")]
    leaders = await top_hunters(3)
    if leaders:
        lines.append(ctx.t("hunter_top"))
        for i, h in enumerate(leaders, 1):
            lines.append(f"{i}. {esc(h.get('name', '?'))} — {fnum(h.get('claims', 0), L)} · {fnum(h.get('earned', 0), L)} 🪙")
    return Out("\n".join(lines), [[(ctx.t("b_bty_new"), "btn", "")],
                                  [(ctx.t("hunter_leaderboard"), "bth", "")],
                                  [(ctx.t("hunter_contracts_button"), "hc", "")],
                                  nav(ctx, ("wrd", ""))])


@action("bth")
async def bounty_hunter_board(ctx, arg):
    from service_hunters import top_hunters
    rows = await top_hunters(15)
    lines = [head(ctx, "ttl_bty") + ctx.t("hunter_leaderboard") + "\n"]
    if not rows:
        lines.append(ctx.t("hunter_none"))
    for i, h in enumerate(rows, 1):
        rank = __import__("service_hunters").hunter_rank(h.get("claims", 0))
        title = rank["fa" if ctx.lang == "fa" else "en"]
        lines.append(f"{i}. <b>{esc(h.get('name', '?'))}</b> · {title} · {fnum(h.get('claims', 0), ctx.lang)} · {fnum(h.get('earned', 0), ctx.lang)} 🪙")
    return Out("\n".join(lines), [
        [("📅 " + ("رتبه‌بندی هفتگی" if ctx.lang == "fa" else "Weekly ranking"), "btw", "")],
        nav(ctx, ("bty", ""))])


@action("btw")
async def bounty_hunter_weekly(ctx, arg):
    from service_hunters import top_hunters
    rows = await top_hunters(15, weekly=True)
    lines = [head(ctx, "ttl_bty") + ("رتبه‌بندی هفتگی شکارچیان" if ctx.lang == "fa" else "Weekly Hunter Ranking")]
    if not rows:
        lines.append(ctx.t("hunter_none"))
    for i, h in enumerate(rows, 1):
        lines.append(f"{i}. <b>{esc(h.get('name', '?'))}</b> · {fnum(h.get('claims', 0), ctx.lang)} · {fnum(h.get('earned', 0), ctx.lang)} 🪙")
    return Out("\n".join(lines), [
        [("🏆 " + ("رتبه‌بندی کل" if ctx.lang == "fa" else "All-time ranking"), "bth", "")],
        nav(ctx, ("bty", ""))])


@action("btn")
async def bounty_ask(ctx, arg):
    await col("inputs").update_one({"user_id": ctx.uid}, {"$set": {"kind": "bounty_name", "at": int(time.time())}}, upsert=True)
    return Out(head(ctx, "ttl_bty") + ctx.t("bty_ask"), [nav(ctx, ("bty", ""))])


@input_handler("bounty_name")
async def bounty_name_input(ctx, text):
    tgt = await find_by_name(text)
    if not tgt or tgt["user_id"] == ctx.uid:
        return Out(ctx.t("bty_nofind"), [nav(ctx, ("bty", ""))])
    st = await game_settings()
    amts = [int(st["bounty_min"]) * m for m in (1, 10, 50, 100)]
    rows = [[(f"{fnum(a, ctx.lang)} 🪙", "btp", f"{tgt['user_id']}.{a}") for a in amts[:2]], [(f"{fnum(a, ctx.lang)} 🪙", "btp", f"{tgt['user_id']}.{a}") for a in amts[2:]]]
    return Out(ctx.t("bty_pick", name=esc(tgt["name"]), lvl=fnum(tgt["level"], ctx.lang), total=fnum(await bounty_total(tgt["user_id"]), ctx.lang)),
               rows + [nav(ctx, ("bty", ""))])


@action("btp")
async def bounty_do(ctx, arg):
    uid_s, _, amt_s = arg.partition(".")
    if not (uid_s.isdigit() and amt_s.isdigit()):
        return Out()
    r, extra = await bounty_place(ctx.uid, int(uid_s), int(amt_s))
    if r != "ok":
        return Out(alert=ctx.t("bty_e_" + r, n=fnum(extra or 0, ctx.lang)))
    out = await bounty_panel(ctx, "")
    out.alert = ctx.t("bty_ok", name=extra)
    return out


# ---- season ----------------------------------------------------------------------------------------------------------------------------------
@action("ssn")
async def season_panel(ctx, arg):
    L = ctx.lang
    st = await game_settings()
    ws, _ = await get_world()
    s = ws["season"]
    mine = await col("season_scores").find_one({"_id": f"{s['id']}:{ctx.uid}"}) or {}
    my_pts = int(mine.get("pts", 0))
    rank = (await col("season_scores").count_documents({"season": s["id"], "pts": {"$gt": my_pts}}) + 1) if my_pts else 0
    top = await season_top(s["id"], 10)
    pvp = await col("characters").find({}, {"name": 1, "rating": 1}).sort("rating", -1).limit(3).to_list(3)
    ch = await get_char(ctx.uid)
    lines = [head(ctx, "ttl_ssn") + "<i>" + pick(ctx.lang, "epi_ssn") + "</i>\n\n", ctx.t("ssn_body", n=fnum(s["id"], L), d=fnum(max(0, (s["end"] - int(time.time())) // 86400), L),
                                         pts=fnum(my_pts, L), rank=(fnum(rank, L) if rank else "—"), rating=fnum(ch["rating"], L),
                                         k=fnum(round(float(st["season_soft_reset"]) * 100), L)), ctx.t("ssn_top")]
    medals = ["🥇", "🥈", "🥉"] + [f"{i}." for i in range(4, 11)]
    for i, r in enumerate(top):
        lines.append(f"{medals[i]} {esc(r.get('name', '?'))} — {fnum(r['pts'], L)}")
    if not top:
        lines.append(ctx.t("empty"))
    lines.append(ctx.t("ssn_pvp"))
    for i, r in enumerate(pvp):
        lines.append(f"{medals[i]} {esc(r['name'])} — {fnum(r['rating'], L)}")
    return Out("\n".join(lines), [[(ctx.t("m_rnk"), "rnk", "")], nav(ctx, ("wrd", ""))])


# ---- craft ---------------------------------------------------------------------------------------------------------------------------------------
def _count_fit(req: dict, items: dict) -> int:
    return sum(q for i, q in items.items() if q > 0 and i in ALL and _fits(ALL[i], req))


def _req_lines(ctx, inputs: list, items: dict) -> list:
    L = ctx.lang
    out = []
    for req in inputs:
        have = _count_fit(req, items)
        rar = RARITIES[req.get("t", 0)]
        out.append(f"{'✅' if have >= req['n'] else '▫️'} {ctx.t('grp_' + req.get('g', 'any'))} ×{fnum(req['n'], L)} "
                   f"({RARITY_ICON[rar]}+) — {fnum(have, L)}")
    return out


@action("crf")
async def craft_hub(ctx, arg):
    L = ctx.lang
    inv = await inv_get(ctx.uid)
    ready = craftinfo.craftable_now(RECIPES, inv["items"], ALL)
    rows = [[(ctx.t("crf_pot"), "crp", ""), (ctx.t("crf_key"), "crk", "0")],
            [(ctx.t("crf_tmp"), "crv", ""), (ctx.t("crf_evo"), "evo", "")],
            [((f"✅ همین الان می‌سازی ({fnum(len(ready), L)})" if L == "fa" else f"✅ Craftable now ({len(ready)})"), "crn", ""),
             (("📖 راهنمای مواد" if L == "fa" else "📖 Materials guide"), "crg", "")],
            [(ctx.t("m_eqp"), "eqp", ""), (ctx.t("b_forge"), "frg", "")], nav(ctx)]
    tip = ("\n\n💡 " + (f"الان مواد {fnum(len(ready), L)} دستور را داری؛ دکمه‌ی «همین الان می‌سازی» را بزن." if ready else
                         "هنوز مواد هیچ دستوری را کامل نداری؛ «راهنمای مواد» را بخوان یا یک دستور را باز کن تا ببینی چه کم داری.")) if L == "fa" else \
        ("\n\n💡 " + (f"You have the materials for {len(ready)} recipe(s); tap “Craftable now”." if ready else
                       "You cannot make anything yet; read the materials guide or open a recipe to see what you are missing."))
    return Out(head(ctx, "ttl_crf") + "<i>" + pick(ctx.lang, "epi_crf") + "</i>\n\n" + ctx.t("crf_body") + tip, rows)


def _recipe_lines(ctx, items: dict, recs: list) -> str:
    """One line per recipe under the list: what it is, so nobody has to open each one to find out."""
    out = []
    for r in recs:
        ok = craftinfo.is_ready(r, items, ALL)
        out.append(f"{'✅' if ok else '▫️'} <b>{nm(r['out'], ctx.lang)}</b> — {craftinfo.summary_line(r, ALL, ctx.lang)}")
    return "\n\n" + "\n".join(out) if out else ""


def _recipe_buttons(ctx, items: dict, recs: list):
    rows = []
    for r in recs:
        ok = plan_inputs(r["in"], items, ALL) is not None
        label = f"{'✅' if ok else '▫️'} {nm(r['out'], ctx.lang)}".replace("<", "").replace(">", "")
        rows.append([(label, "crw", r["id"])])
    return rows


@action("crp")
async def craft_potions(ctx, arg):
    ch = await get_char(ctx.uid)
    inv = await inv_get(ctx.uid)
    recs = recipes_for(ch, "potion")
    rows = _recipe_buttons(ctx, inv["items"], recs)
    return Out(head(ctx, "ttl_crf") + ctx.t("crf_pot_body") + _recipe_lines(ctx, inv["items"], recs), rows + [nav(ctx, ("crf", ""))])


@action("crk")
async def craft_keys(ctx, arg):
    ch = await get_char(ctx.uid)
    inv = await inv_get(ctx.uid)
    recs = recipes_for(ch, "key")
    pages = max(1, -(-len(recs) // PER_PAGE))
    page = max(0, min(int(arg or 0), pages - 1))
    page_recs = recs[page * PER_PAGE:(page + 1) * PER_PAGE]
    rows = _recipe_buttons(ctx, inv["items"], page_recs)
    pg = []
    if page > 0:
        pg.append(("◀️", "crk", str(page - 1), False, "none"))
    if page < pages - 1:
        pg.append(("▶️", "crk", str(page + 1), False, "none"))
    if pg:
        rows.append(pg)
    if pages > 1:  # numbered page buttons: tap a number to jump straight to that page
        if pages <= 8:
            shown = list(range(pages))
        else:
            shown = sorted({0, pages - 1} | {i for i in range(page - 2, page + 3) if 0 <= i < pages})
        rows.append([((f"• {fnum(i + 1, ctx.lang)} •" if i == page else fnum(i + 1, ctx.lang)), "crk", str(i), False, "none")
                     for i in shown])
    pg_line = f"\n📄 {'صفحه' if ctx.lang == 'fa' else 'Page'} {fnum(page + 1, ctx.lang)}/{fnum(pages, ctx.lang)}"
    return Out(head(ctx, "ttl_crf") + ctx.t("crf_key_body") + pg_line + _recipe_lines(ctx, inv["items"], page_recs), rows + [nav(ctx, ("crf", ""))])


@action("crw")
async def craft_view(ctx, arg):
    r = RECIPE_BY_ID.get(arg)
    if not r:
        return await craft_hub(ctx, "")
    st = await game_settings()
    inv = await inv_get(ctx.uid)
    plan_ok = plan_inputs(r["in"], inv["items"], ALL) is not None
    blocked = await craft_blocker(ctx.uid, r, st, await get_char(ctx.uid), inv) if plan_ok else None
    ok = plan_ok and blocked is None
    L = ctx.lang
    items = inv["items"]
    extra = (craftinfo.spend_lines(r, items, ALL, L, nm) if ok else craftinfo.missing_lines(r, items, ALL, L))
    if blocked:
        extra = ["❗ " + ctx.t("crf_e_" + blocked[0], n=fnum(blocked[1], L))]
    text = (head(ctx, "ttl_crf") + item_card(ctx, r["out"]) + "\n\n" + "\n".join(craftinfo.what_it_is(r, ALL, L, nm)) + "\n\n" + ctx.t("crf_needs") + "\n" +
            "\n".join(craftinfo.material_lines(r, items, ALL, L, nm)) + f"\n🪙 {fnum(scaled_coins(r, st), L)}" +
            ("\n\n" + "\n".join(extra) if extra else ""))
    if r["type"] == "potion":
        back = ("crp", "")
    else:  # Back returns to the key page this recipe is on
        ids = [x["id"] for x in recipes_for(await get_char(ctx.uid), "key")]
        back = ("crk", str(ids.index(arg) // PER_PAGE if arg in ids else 0))
    rows = [[(ctx.t("b_craft"), "crd", arg)]] if ok else []
    return Out(text, rows + [nav(ctx, back)])


@action("crn")
async def craft_now(ctx, arg):
    """Everything the bag can make right now, so a player who does not know what to craft just picks one."""
    L = ctx.lang
    ch = await get_char(ctx.uid)
    inv = await inv_get(ctx.uid)
    pool = recipes_for(ch, "potion") + recipes_for(ch, "key")
    ready = craftinfo.craftable_now(pool, inv["items"], ALL)
    lines = [head(ctx, "ttl_crf"), "✅ <b>" + ("همین الان می‌توانی بسازی" if L == "fa" else "You can craft these right now") + "</b>"]
    rows = []
    for r in ready[:14]:
        lines.append(f"• <b>{nm(r['out'], L)}</b> — {craftinfo.summary_line(r, ALL, L)}")
        rows.append([(f"{nm(r['out'], L)}".replace("<", "").replace(">", "")[:40], "crw", r["id"])])
    if len(ready) > 14:
        lines.append(("و " + fnum(len(ready) - 14, L) + " مورد دیگر…") if L == "fa" else f"…and {len(ready) - 14} more")
    if not ready:
        lines.append("هنوز مواد هیچ دستوری را کامل نداری." if L == "fa" else "You do not have the materials for any recipe yet.")
        near = craftinfo.closest(pool, inv["items"], ALL, 3)
        if near:
            lines += ["", "🎯 <b>" + ("نزدیک‌ترین‌ها" if L == "fa" else "Closest to ready") + "</b>"]
            for r in near:
                lines.append(f"• <b>{nm(r['out'], L)}</b> — " + "؛ ".join(x.replace("❗ ", "") for x in craftinfo.missing_lines(r, inv["items"], ALL, L)))
                rows.append([(f"{nm(r['out'], L)}".replace("<", "").replace(">", "")[:40], "crw", r["id"])])
    return Out("\n".join(lines), rows + [nav(ctx, ("crf", ""))])


@action("crg")
async def craft_guide(ctx, arg):
    return Out(head(ctx, "ttl_crf") + "\n".join(craftinfo.guide(ctx.lang)), [nav(ctx, ("crf", ""))])


@action("crd")
async def craft_do(ctx, arg):
    res, data = await craft(ctx.uid, arg)
    if res != "ok":
        return Out(alert=ctx.t("crf_e_" + res, n=fnum(data or 0, ctx.lang)))
    out = await craft_view(ctx, arg)
    out.alert = ctx.t("crf_ok", item=nm(data, ctx.lang).replace("<b>", "").replace("</b>", ""))
    return out


@action("crv")
async def temper_view(ctx, arg):
    ch = await get_char(ctx.uid)
    st = await game_settings()
    L = ctx.lang
    aid = ch.get("armor_id")
    if not aid:
        return Out(head(ctx, "ttl_crf") + ctx.t("tmp_none"), [nav(ctx, ("crf", ""))])
    plus = (ch.get("armor_plus") or {}).get(aid, 0)
    if plus >= int(st["temper_max"]):
        return Out(head(ctx, "ttl_crf") + ctx.t("tmp_max", item=nm(aid, L), plus=fnum(plus, L)), [nav(ctx, ("crf", ""))])
    r = temper_recipe(plus, ALL[aid])
    inv = await inv_get(ctx.uid)
    text = (head(ctx, "ttl_crf") + ctx.t("tmp_body", item=nm(aid, L), plus=fnum(plus, L), nxt=fnum(plus + 1, L), pct=fnum(round(float(st["temper_def_pct"]) * 100), L),
                                         chance=fnum(r["chance"], L)) + "\n" + "\n".join(_req_lines(ctx, r["in"], inv["items"])) + f"\n🪙 {fnum(scaled_coins(r, st), L)}")
    return Out(text, [[(ctx.t("b_temper"), "crt", "")], nav(ctx, ("crf", ""))])


@action("crt")
async def temper_do(ctx, arg):
    res, data = await temper(ctx.uid)
    if res in ("ok", "fail"):
        out = await temper_view(ctx, "")
        out.alert = ctx.t("tmp_" + res, n=fnum(data, ctx.lang))
        return out
    return Out(alert=ctx.t("crf_e_" + res, n=fnum(data or 0, ctx.lang)))


# ---- evolution ----------------------------------------------------------------------------------------------------------------------------------
@action("evo")
async def evolution_panel(ctx, arg):
    ch = await get_char(ctx.uid)
    L = ctx.lang
    inv = await inv_get(ctx.uid)
    cur = RACES[ch["race"]]["evo"][evo_stage(ch)][0 if L == "fa" else 1]
    nxt = evo_next(ch)
    if not nxt:
        return Out(head(ctx, "ttl_evo") + "<i>" + pick(ctx.lang, "epi_evo") + "</i>\n\n" + ctx.t("evo_max", cur=cur), [nav(ctx, ("crf", ""))])
    stage, gate, need, tier = nxt
    req = {"cat": "evolution", "n": need, "t": tier}
    have = _count_fit(req, inv["items"])
    to = RACES[ch["race"]]["evo"][stage][0 if L == "fa" else 1]
    from data_evolution import evo_desc
    text = (head(ctx, "ttl_evo") + ctx.t("evo_body", cur=cur, to=to, lvl=fnum(gate, L), mine=fnum(ch["level"], L), need=fnum(need, L),
                                          rar=RARITY_ICON[RARITIES[tier]], have=fnum(have, L), gift=evo_desc(ch["race"], stage, L)))
    rows = [[(ctx.t("b_evo_go"), "evs", "")]] if ch["level"] >= gate and have >= need else []
    return Out(text, rows + [nav(ctx, ("crf", ""))])


@action("evs")
async def evolution_start(ctx, arg):
    res, data = await evo_start(ctx.uid, ctx.lang)
    if res != "ok":
        return Out(alert=ctx.t("evo_e_" + res, n=fnum(data or 0, ctx.lang)))
    from handlers_combat import battle_panel
    return await battle_panel(ctx, data, [])


# ---- gear hub: relics, cosmetics, pets --------------------------------------------------------------------------------------------------------------------
@action("eqp")
async def gear_hub(ctx, arg):
    ch = await get_char(ctx.uid)
    st = await game_settings()
    L = ctx.lang
    bn = player_bonus(ch, ALL, st)
    rel = [nm(i, L) for i in (ch.get("relics") or [])] or ["—"]
    cos = (ch.get("cosmetics") or {})
    pets = ch.get("pets") or []
    text = head(ctx, "ttl_eqp") + "<i>" + pick(ctx.lang, "epi_eqp") + "</i>\n\n" + ctx.t("eqp_body", relics=" · ".join(rel), slots=fnum(st["relic_slots"], L),
                                        cos=" ".join((ALL[cos[s]]["effect"]["icon"] if cos.get(s) else "▫️") for s in ("aura", "trail", "banner")),
                                        pet=pet_line(ctx, pets[0]) if pets else "—", bonus=bonus_line(ctx, bn))
    rows = [[(ctx.t("m_rlc"), "rlc", ""), (ctx.t("m_cos"), "cos", "")], [(ctx.t("m_pet"), "pet", "")], nav(ctx, ("crf", ""))]
    return Out(text, rows)


def bonus_line(ctx, bn: dict) -> str:
    L = ctx.lang
    parts = []
    for key, icon in (("dmg", "⚔️"), ("def", "🛡️"), ("crit", "🎯"), ("xp", "⭐"), ("drop", "🎁"), ("coin", "🪙"), ("hunt", "🧭"), ("regen", "💚")):
        if bn.get(key):
            parts.append(f"{icon} +{bn[key] * 100:.1f}%")
    return " ".join(parts) if parts else ctx.t("bonus_none")


def _dec(x, lang: str) -> str:
    """Decimal for display (fnum is for whole numbers only): 1.5 stays 1.5, Persian digits in fa."""
    s = f"{x:g}"
    return s.translate(str.maketrans("0123456789.", "۰۱۲۳۴۵۶۷۸۹٫")) if lang == "fa" else s


@action("rlc")
async def relic_panel(ctx, arg):
    ch = await get_char(ctx.uid)
    inv = await inv_get(ctx.uid)
    L = ctx.lang
    st = await game_settings()
    from fmt import effect_text
    lines = [head(ctx, "ttl_rlc"), ctx.t("rlc_body", n=fnum(len(ch.get("relics") or []), L), slots=fnum(st["relic_slots"], L))]
    rows = []
    for idx, rid in enumerate(ch.get("relics") or []):
        # the level is shown with the power it gives, so a duplicate idol visibly makes the relic stronger
        lvl = int((ch.get("relic_lvl") or {}).get(rid, 1))
        power = relic_level_mult(ch, rid)
        power_txt = (f"⭐ سطح {fnum(lvl, L)}/{fnum(RELIC_MAX_LVL, L)} · قدرت ×{_dec(round(power, 2), L)}" if L == "fa"
                     else f"⭐ Level {lvl}/{RELIC_MAX_LVL} · power ×{round(power, 2)}")
        lines.append(f"{idx + 1}. {nm(rid, L)}\n   {effect_text(ctx, ALL[rid])}\n   {power_txt}")
        rows.append([(f"⬇️ {nm(rid, L)}".replace("<", "").replace(">", ""), "rlr", str(idx))])
        if lvl < RELIC_MAX_LVL:  # coin upgrade, like forging gear: no duplicate idol needed
            rows[-1].append((f"🔨 {fnum(relic_upgrade_cost(rid, lvl), L)} 🪙", "rlu", rid))
    bag = [i for i, q in inv["items"].items() if q > 0 and (ALL.get(i, {}).get("effect") or {}).get("type") == "relic"]
    bag.sort(key=lambda i: -RARITIES.index(ALL[i]["rarity"]))
    # every relic in the bag is listed (two per row, with the count of copies), not just the first six
    btns = [(f"⬆️ {nm(i, L)}{' ×' + fnum(inv['items'][i], L) if inv['items'][i] > 1 else ''}".replace("<", "").replace(">", ""), "rla", i)
            for i in bag[:60]]
    rows += [btns[k:k + 2] for k in range(0, len(btns), 2)]
    return Out("\n".join(lines), rows + [nav(ctx, ("eqp", ""))])


@action("rla")
async def relic_attune_cb(ctx, arg):
    r = await relic_attune(ctx.uid, arg)
    if r == "leveled":
        ch = await get_char(ctx.uid)
        lvl = int(((ch or {}).get("relic_lvl") or {}).get(arg, 1))
        power = relic_level_mult(ch or {}, arg)
        if ctx.lang == "fa":
            alert = f"⬆️ {nm(arg, 'fa')} سطح {fnum(lvl, 'fa')} شد (قدرت ×{_dec(round(power, 2), 'fa')}). تندیس تکراری مصرف شد."
        else:
            alert = f"⬆️ {nm(arg, 'en')} is now level {lvl} (power ×{round(power, 2)}). The duplicate idol was used up."
        return Out(alert=alert)
    if r != "ok":
        return Out(alert=ctx.t("rlc_e_" + r))
    return await relic_panel(ctx, "")


@action("rlu")
async def relic_upgrade_cb(ctx, arg):
    r, cost = await relic_upgrade_coins(ctx.uid, arg)
    if r == "ok":
        return await relic_panel(ctx, "")
    msg = {"funds": ("سکه‌ی کافی نداری. لازم: {c} 🪙", "Not enough coins. Need {c} 🪙"),
           "relic_max": ("این یادگار به بالاترین سطح رسیده است.", "This relic is at max level."),
           "empty": ("این یادگار هم‌ساز نیست.", "This relic is not attuned."),
           "retry": ("دوباره امتحان کن.", "Try again.")}.get(r, ("دوباره امتحان کن.", "Try again."))
    return Out(alert=msg[0 if ctx.lang == "fa" else 1].format(c=fnum(cost, ctx.lang)))


@action("rlr")
async def relic_release_cb(ctx, arg):
    r = await relic_release(ctx.uid, int(arg or 0))
    if r != "ok":
        return Out(alert=ctx.t("rlc_e_" + r))
    return await relic_panel(ctx, "")


@action("cos")
async def cosmetic_panel(ctx, arg):
    ch = await get_char(ctx.uid)
    inv = await inv_get(ctx.uid)
    L = ctx.lang
    from data_crafting import fame
    cos = ch.get("cosmetics") or {}
    lines = [head(ctx, "ttl_cos"), ctx.t("cos_body", fame=fnum(fame(ch, ALL), L), name=esc(tagged_name(ch, ALL)))]
    rows = []
    for s in ("aura", "trail", "banner"):
        if cos.get(s):
            lines.append(f"{ctx.t('cos_slot_' + s)}: {nm(cos[s], L)}")
            rows.append([(f"⬇️ {ctx.t('cos_slot_' + s)}", "cor", s)])
    bag = [i for i, q in inv["items"].items() if q > 0 and (ALL.get(i, {}).get("effect") or {}).get("type") == "cosmetic"]
    bag.sort(key=lambda i: -RARITIES.index(ALL[i]["rarity"]))
    for i in bag[:6]:
        rows.append([(f"{ALL[i]['effect']['icon']} {nm(i, L)}".replace("<", "").replace(">", ""), "cow", i)])
    return Out("\n".join(lines), rows + [nav(ctx, ("eqp", ""))])


@action("cow")
async def cosmetic_wear_cb(ctx, arg):
    r = await cosmetic_wear(ctx.uid, arg)
    if r not in ("ok",):
        return Out(alert=ctx.t("cos_e_" + r))
    return await cosmetic_panel(ctx, "")


@action("cor")
async def cosmetic_remove_cb(ctx, arg):
    r = await cosmetic_remove(ctx.uid, arg)
    if r != "ok":
        return Out(alert=ctx.t("cos_e_" + r))
    return await cosmetic_panel(ctx, "")


@action("pet")
async def pet_panel(ctx, arg):
    ch = await get_char(ctx.uid)
    L = ctx.lang
    pets = ch.get("pets") or []
    lines = [head(ctx, "ttl_pet"), ctx.t("pet_body")]
    rows = []
    for idx, p in enumerate(pets):
        lines.append(("✅ " if idx == 0 else f"{idx}. ") + pet_line(ctx, p))
        name = f"🐾 {PETS[p['sp'] % len(PETS)][0 if L != 'fa' else 1]} ★{p['tier'] + 1}"
        # every companion can be released, the active one too (the next one becomes active).
        # The release button used to live only in handlers_effects.py, which is never imported, so it never showed.
        row = [(name, "pea", str(idx)) if idx else ("✅ " + name, "pet", "")]  # the active one just refreshes
        row.append(("🗑", "pdel", f"{idx}.0", False, "danger"))
        rows.append(row)
    if not pets:
        lines.append(ctx.t("pet_none"))
    inc = ch.get("incubator")  # an egg put in before eggs started hatching instantly: it still finishes by exploring
    if inc:
        n = fnum(max(0, int(inc.get("left", 0))), L)
        lines.append(f"🥚 یک تخم در انکوباتور است؛ {n} اکتشاف دیگه تا بیرون اومدنش." if L == "fa"
                     else f"🥚 An egg is incubating; {n} more explores until it hatches.")
    return Out("\n".join(lines), rows + [nav(ctx, ("eqp", ""))])


@action("pdel")
async def pet_release_cb(ctx, arg):
    from service_effects import pet_release
    i = (arg or "0").partition(".")[0]
    r = await pet_release(ctx.uid, int(i) if i.isdigit() else -1)
    if r != "ok":
        return Out(alert=("این همراه دیگه اینجا نیست، دوباره امتحان کن." if ctx.lang == "fa" else "That companion is gone; try again."))
    return await pet_panel(ctx, "")


@action("pea")
async def pet_activate_cb(ctx, arg):
    r = await pet_activate(ctx.uid, int(arg or 0))
    if r != "ok":
        return Out(alert=ctx.t("pet_e_" + r))
    return await pet_panel(ctx, "")


# ---- broadcast helpers (used by the scheduler) ---------------------------------------------------------------------------------------------------------------
def boss_kb(sid: str, mode: str = "fa"):
    return InlineKeyboardMarkup(inline_keyboard=[[make_button("⚔️ " + gl(mode, "حمله", "Attack"), make_cb("bh", sid, 0), "bh")]])


async def _world_announcement_pic(code: str):
    """Return one stable cached illustration for a world announcement; never block gameplay on art."""
    try:
        from service_aiimage import pick as image_pick, ensure
        spec = await image_pick(code, "", 0)
        return await ensure(spec[0], spec[1], wait=25) if spec else None
    except Exception:
        log.exception("world announcement art failed for %s", code)
        return None


async def _send_groups(bot, text_fn, kb=None, limit: int = 300, want_ids: bool = False, pic=None, pic_caption=None, art_code=None):
    if pic is None and art_code:
        pic = await _world_announcement_pic(art_code)
    ids = {}
    for g in await broadcast_groups(limit):
        try:
            mode = glang(g)
            body = both(mode, text_fn)
            markup = kb(mode) if callable(kb) else kb
            if pic is not None:
                try:
                    from service_aiimage import send_panel_pic
                    # Keep the artwork, live boss stats and attack button in one Telegram photo message.
                    # Long captions automatically retain the existing photo + text fallback.
                    msg = await send_panel_pic(bot, g["chat_id"], pic, body, markup)
                except TelegramForbiddenError:
                    raise
                except Exception:
                    log.warning("boss picture failed for %s; falling back to text", g["chat_id"])
                    msg = await bot.send_message(g["chat_id"], body, reply_markup=markup)
            else:
                msg = await bot.send_message(g["chat_id"], body, reply_markup=markup)
            ids[str(g["chat_id"])] = (msg.message_id, mode)
        except TelegramForbiddenError:
            await col("groups").update_one({"chat_id": g["chat_id"]}, {"$set": {"blocked": True}})
        except TelegramAPIError:
            log.warning("announce failed for %s", g["chat_id"])
        await bulk_slot()  # shared pace for all bulk sends (service_pace)
    return ids


def _herald_text(L, minutes: int) -> str:
    if L == "fa":
        return (f"⏳ <b>ندای هالو</b>\nتا حدود {minutes} دقیقه‌ی دیگر یک باس جهانی از شکاف‌های سوول سوسایتی بیرون می‌زند. "
                "گروه‌ها آماده باشند — هر کس زودتر ضربه بزند، سهم بیشتری می‌برد.")
    return (f"⏳ <b>Hollow Herald</b>\nIn about {minutes} minute(s) a world boss tears open the rift of Soul Society. "
            "Every group, get ready — the earlier you strike, the bigger your share.")


async def announce_herald(bot, minutes: int):
    await _send_groups(bot, lambda L: _herald_text(L, minutes), art_code="wb_arena")


async def _world_boss_pic(doc):
    """Return the stable cached artwork for this boss; never block the text announcement on image failure."""
    try:
        from service_aiimage import boss_prompt, ensure
        boss_id = doc.get("boss_id") or ""
        prompt = boss_prompt(boss_id)
        return await ensure(f"boss:{boss_id}", prompt, wait=30) if prompt else None
    except Exception:
        log.exception("boss picture skipped")
        return None


async def post_global_boss(bot, doc):
    st = await game_settings()
    pic = await _world_boss_pic(doc)
    ids = await _send_groups(bot, lambda L: boss_text(L, doc), (lambda m, _s=doc["_id"]: boss_kb(_s, m)), int(st["boss_broadcast_cap"]), pic=pic)
    await col("boss_sessions").update_one({"_id": doc["_id"]}, {"$set": {"msgs": {k: v[0] for k, v in ids.items()}, "refresh_at": int(time.time())}})
    # private, sound-on alert to the players who play in each announced group
    from html import escape as _h
    from service_notify import alert_group_members
    fa_name, en_name = _h(doc.get("name_fa") or ""), _h(doc.get("name_en") or "")
    for cid in ids:
        alert_group_members(bot, int(cid),
                            f"👹 باس جهانی «{fa_name}» ظاهر شد! برو توی گروه و بزن.",
                            f"👹 World boss «{en_name}» has appeared! Head to the group and strike.")


async def _edit_all(bot, doc, text_fn, kb):
    langs = {str(g["chat_id"]): glang(g) for g in await broadcast_groups(1000)}
    for cid, mid in (doc.get("msgs") or {}).items():
        try:
            await bot.edit_message_text(both(langs.get(cid, "fa"), text_fn), chat_id=int(cid), message_id=int(mid), reply_markup=kb(langs.get(cid, "fa")) if callable(kb) else kb)
        except TelegramAPIError:
            pass
        await bulk_slot()  # shared pace for all bulk sends (service_pace)


async def announce_boss_phase(bot, doc, phase_no):
    """A short extra message in every announced group when the boss enters a new phase."""
    from i18n import t
    if phase_no not in (2, 3):
        return
    pic = await _world_boss_pic(doc)
    await _send_groups(bot, lambda L: t(L, "boss_phase_alert_" + str(phase_no), boss=esc(doc["name_fa" if L == "fa" else "name_en"])),
                       (lambda m, _s=doc["_id"]: boss_kb(_s, m)), pic=pic)


async def announce_boss_burst(bot, doc, name):
    """Group message when one huge hit puts the boss in its special state."""
    from i18n import t
    pic = await _world_boss_pic(doc)
    await _send_groups(bot, lambda L: t(L, "boss_burst_alert", boss=esc(doc["name_fa" if L == "fa" else "name_en"]), n=esc(name)),
                       (lambda m, _s=doc["_id"]: boss_kb(_s, m)), pic=pic)


async def refresh_global_boss(bot, doc):
    await _edit_all(bot, doc, lambda L: boss_text(L, doc), (lambda m, _s=doc["_id"]: boss_kb(_s, m)))


async def end_global_boss(bot, doc, summary):
    from handlers_combat import _drops
    await _edit_all(bot, doc, lambda L: boss_text(L, doc, summary) + _drops(L, summary), None)


async def announce_event_start(bot, ev):
    from i18n import t
    from handlers_war import war_line
    await _send_groups(bot, lambda L: t(L, "ev_announce", ev=ev_name(L, ev["kind"]), desc=t(L, "ev_" + ev["kind"] + "_desc"), goal=fnum(ev["goal"], L),
                                        m=fnum(_mins(ev["end_at"] - time.time()), L)) + ("\n\n" + war_line(L, ev["kind"]) if war_line(L, ev["kind"]) else ""),
                       art_code="war" if ev["kind"] in ("siege","wandenreich","winter_war","shinigami_drill") else "evt")


async def announce_event_end(bot, summary):
    from i18n import t
    ev, ok = summary["doc"], summary["ok"]
    nmap = {r["uid"]: r["name"] for r in summary["rows"]}

    war = summary.get("war")

    def fn(L):
        top = ", ".join(esc(r["name"]) for r in summary["rows"][:3])
        txt = t(L, "ev_end_ok" if ok else "ev_end_fail", ev=ev_name(L, ev["kind"]), n=fnum(summary["n"], L), top=top or "—")
        if war:
            from handlers_war import war_end_line
            txt += "\n\n" + war_end_line(L, war)
        return txt
    await _send_groups(bot, fn, art_code="war" if war else "evt")
    if war:  # each fighter of the battlefield gets their share in private
        from handlers_war import war_dm
        for r in war["rows"][:400]:
            try:
                tl = await _user_lang(r["uid"])
                await bot.send_message(r["uid"], war_dm(tl, war, r))
            except Exception:
                pass
            await bulk_slot()
    for r in summary["rows"][:400]:
        try:
            tl = await _user_lang(r["uid"])
            await bot.send_message(r["uid"], t(tl, "ev_dm", xp=fnum(r["xp"], tl), coins=fnum(r["coins"], tl)) + (("\n🎁 " + nm(r["prize"], tl)) if r["prize"] else "")
                                   + (("\n🔮 " + ("یک هسته‌ی روح هم گرفتی!" if tl == "fa" else "You also found a Soul Core!")) if r.get("core") else "")
                                   + _event_skin_line(tl, r.get("skin")))
        except Exception:
            pass
        await bulk_slot()  # shared pace for all bulk sends (service_pace)


def _event_skin_line(tl: str, sid) -> str:
    """One line for the DM when the event paid a skin (empty when it did not)."""
    if not sid:
        return ""
    from data_skins import skin_by_id
    sk = skin_by_id(sid)
    if not sk:
        return ""
    return "\n🎭 " + (f"اسکین {sk['icon']} {sk['fa']}" if tl == "fa" else f"Skin {sk['icon']} {sk['en']}")


async def announce_territory_sieges(bot, sieges):
    for siege in sieges[:12]:
        attacker = await col("guilds").find_one({"_id": siege["attacker"]}) or {}
        defender = await col("guilds").find_one({"_id": siege["defender"]}) or {}
        winner = siege.get("winner")
        if winner == "attack":
            name_fa, name_en = attacker.get("name_fa", "?"), attacker.get("name_en", "?")
            status_fa, status_en = "قلمرو را تصرف کرد", "captured the territory"
        elif winner == "defend":
            name_fa, name_en = defender.get("name_fa", "?"), defender.get("name_en", "?")
            status_fa, status_en = "از قلمرو دفاع کرد", "defended the territory"
        else:
            name_fa, name_en = defender.get("name_fa", "?"), defender.get("name_en", "?")
            status_fa, status_en = "در نبرد مساوی، مالکیت حفظ شد", "held the territory after a draw"
        await _send_groups(
            bot,
            lambda L, nf=name_fa, ne=name_en, sf=status_fa, se=status_en, loc=siege["loc"], sc=siege["score"]:
                (f"⚔️ <b>{esc(nf if L == 'fa' else ne)}</b> {sf if L == 'fa' else se}\n"
                 f"{loc_name(loc, L)} · {sc['attack']} — {sc['defend']}"),
            art_code="ter")


async def announce_territories(bot, changes):
    from i18n import t
    for c in changes[:12]:
        await _send_groups(bot, lambda L, c=c: t(L, "ter_announce", g=esc(c["guild_fa" if L == "fa" else "guild_en"]), loc=loc_name(c["loc"], L)), art_code="ter")


async def announce_season(bot, summary):
    from i18n import t
    top = summary["top"][:3]

    def fn(L):
        return t(L, "ssn_announce", n=fnum(summary["season"], L), top=", ".join(esc(r.get("name", "?")) for r in top) or "—")
    await _send_groups(bot, fn)
    for uid, key, params in summary["dm"]:
        try:
            tl = await _user_lang(uid)
            await bot.send_message(uid, t(tl, key, **{k: fnum(v, tl) for k, v in params.items()}))
        except Exception:
            pass
        await bulk_slot()  # shared pace for all bulk sends (service_pace)

# --- NEW BLEACH VIRAL SYSTEM: Quincy invasion messages ---
_QT = {
    "open": ("🩸 <b>یوهاباخ و ارتش کوئینسی به جامعه ارواح حمله کردند!</b>\n❤️ {bar} {hp}/{mx}\n⏳ {mins} دقیقه وقت دارید؛ دکمه‌ی «⚔️ حمله» را بزنید یا «حمله» را ریپلای کنید!\n⚠️ اگر شکست بخورند، بانکای این گروه {lock} دقیقه دزدیده می‌شود.",
             "🩸 <b>Yhwach and the Quincy army invade Soul Society!</b>\n❤️ {bar} {hp}/{mx}\n⏳ {mins} minutes — tap “⚔️ Strike” or reply “strike”!\n⚠️ If they win, this group's Bankai is stolen for {lock} minutes."),
    "live": ("🩸 <b>ارتش کوئینسی</b>\n❤️ {bar} {hp}/{mx}\n⚔️ مبارزان: {n}\nدکمه‌ی «⚔️ حمله» را بزنید یا «حمله» را ریپلای کنید!", "🩸 <b>Quincy Army</b>\n❤️ {bar} {hp}/{mx}\n⚔️ Fighters: {n}\nTap “⚔️ Strike” or reply “strike”!"),
    "lost": ("💀 <b>ارتش کوئینسی پیروز شد!</b>\n🔒 بانکای این گروه تا {lock} دقیقه دزدیده شده است.", "💀 <b>The Quincy army prevailed!</b>\n🔒 This group's Bankai is stolen for {lock} minutes."),
    "won": ("🏆 <b>ارتش کوئینسی عقب نشست!</b>\nبرترین‌ها:\n{top}\n🎁 پاداش برای {paid} نفر{drop}", "🏆 <b>The Quincy army is repelled!</b>\nTop damage:\n{top}\n🎁 Rewards paid to {paid}{drop}"),
}


def quincy_text(lang: str, doc: dict, key: str = "live", **kw) -> str:
    from config import GAME_DEFAULTS as _G
    fa, en = _QT[key]
    return (fa if lang == "fa" else en).format(bar=bar(max(0, doc["hp"]), doc["max_hp"]), hp=fnum(max(0, doc["hp"]), lang), mx=fnum(doc["max_hp"], lang),
                                               n=len(doc.get("hits") or {}), mins=max(1, (doc["end_at"] - doc["created_at"]) // 60),
                                               lock=int(_G["quincy_lock_minutes"]), **kw)


def quincy_kb(lang: str):
    """The public «⚔️ حمله» button under the army message (owner 0 = anyone in the group may press it)."""
    label = "⚔️ حمله" if lang == "fa" else "⚔️ Strike"
    return InlineKeyboardMarkup(inline_keyboard=[[make_button(label, make_cb("vrq", "", 0), "vrq", "success")]])


async def post_quincy(bot, doc):
    from service_hollowraid import quincy_abort, quincy_attach
    from service_world import group_doc
    lang = glang(await group_doc(doc["chat_id"]))
    try:
        pic = await _world_announcement_pic("hra")
        if pic:
            from service_aiimage import send_panel_pic
            msg = await send_panel_pic(bot, doc["chat_id"], pic, quincy_text(lang, doc, "open"), quincy_kb(lang))
        else:
            msg = await bot.send_message(doc["chat_id"], quincy_text(lang, doc, "open"), reply_markup=quincy_kb(lang))
    except TelegramForbiddenError:
        await col("groups").update_one({"chat_id": doc["chat_id"]}, {"$set": {"blocked": True}})
        await quincy_abort(doc["_id"])
    except TelegramAPIError:
        await quincy_abort(doc["_id"])
    else:
        await quincy_attach(doc["_id"], msg.message_id)


async def edit_quincy(bot, doc, text: str, final: bool = False):
    """Refresh the army message. While the fight is on it keeps its button; `final=True` (won/lost) removes it."""
    if not doc.get("msg_id"):
        return
    kb = None if final else quincy_kb(glang(await group_doc(doc["chat_id"])))
    try:
        await bot.edit_message_text(text, chat_id=doc["chat_id"], message_id=doc["msg_id"], reply_markup=kb)
    except TelegramAPIError:
        pass


async def end_quincy_lost(bot, doc):
    from service_world import group_doc
    lang = glang(await group_doc(doc["chat_id"]))
    text = quincy_text(lang, doc, "lost")
    await edit_quincy(bot, doc, text, final=True)
    try:
        await bot.send_message(doc["chat_id"], text)
    except TelegramAPIError:
        pass
