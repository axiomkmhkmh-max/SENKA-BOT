"""THE LAST CHRISTMAS screens + announcements. Rules: data_xmas.py; database: service_xmas.py. Panel code «xms».
Button args: '' home · w world · h hunt · hz:<zone> · b boss · bs strike · bw support · bz seals · sz:<zone> · g gifts · gz:<zone> · m missions · mc:<i|bonus>
· r rewards · rc:<tier> · rs shop · rb:<n> · l board · e history. «xmq» leaves a Frozen World fight.
Every text is a locale key (xm_*) in locale_fa.py / locale_en.py."""
import logging
import time

import data_xmas as X
import service_xmas as S
from fmt import nm
from i18n import bar, esc, fnum, t as tr
from ui import Out, action, head, nav

log = logging.getLogger("senka.xmas")


def _left(sec, L):
    sec = max(0, int(sec))
    h, m = sec // 3600, (sec % 3600) // 60
    return (f"{fnum(h, L)}{tr(L, 'xm_h')} " if h else "") + f"{fnum(m, L)}{tr(L, 'xm_m')}"


def _pct(a, b):
    return max(0, min(100, int(100 * max(0, a) / max(1, b))))


def _reward_line(L, paid: dict) -> str:
    bits = []
    if paid.get("coins"):
        bits.append(f"+{fnum(paid['coins'], L)} 🪙")
    if paid.get("shards"):
        bits.append(f"+{fnum(paid['shards'], L)} ❄️")
    bits += [f"{nm(i, L)} ×{fnum(q, L)}" for i, q in (paid.get("items") or {}).items()]
    return " · ".join(bits) or tr(L, "xm_nothing_new")


def _board_rows(ctx, rows):
    return rows + [nav(ctx, ("xms", ""))]


async def _home(ctx, note=""):
    L = ctx.lang
    ov = await S.overview(ctx.uid)
    pi, ev, m = ov["pi"], ov["ev"], ov["member"]
    top = head(ctx, "ttl_xms") + f"<i>{tr(L, 'xm_tag')}</i>\n\n" + (note + "\n\n" if note else "")
    if pi["phase"] == "before" or (ev is None and pi["phase"] == "active"):
        body = tr(L, "xm_before", left=_left(pi["start"] - S.now(), L))
        return Out(top + body, [[(tr(L, "xm_b_history"), "xms", "e")], nav(ctx)])
    if ev is None or ev.get("status") == "missed":
        return Out(top + tr(L, "xm_missed"), [[(tr(L, "xm_b_history"), "xms", "e")], nav(ctx)])
    b = ev["boss"]
    corr = int(ev.get("corruption", 0))
    if ev["status"] != "active":
        end = (ev.get("ending") or {}).get("id")
        body = tr(L, "xm_over", ending=tr(L, f"xm_end_{end}") if end else "…", wait=tr(L, "xm_paying") if ev["status"] == "finalizing" else "")
        return Out(top + body, [[(tr(L, "xm_b_history"), "xms", "e")], nav(ctx)])
    zline = " ".join(f"{z['icon']}{fnum(int(ev['zones'][zid]['corr']), L)}%" for zid, z in X.ZONES.items())
    lines = [tr(L, "xm_status_on", left=_left(float(ev["end_ts"]) - S.now(), L)),
             tr(L, "xm_l_corr", bar=bar(corr, 100), n=fnum(corr, L)),
             tr(L, "xm_l_boss", bar=bar(b["hp"], b["max"]), n=fnum(_pct(b["hp"], b["max"]), L), ph=fnum(X.phase_of(b["hp"], b["max"]), L), sd=fnum(b["sd"], L)),
             tr(L, "xm_l_players", n=fnum(ov["players"], L)),
             tr(L, "xm_l_zones", z=zline)]
    if m:
        done = int(m.get("missions_done", 0))
        lines.append(tr(L, "xm_l_me", done=fnum(done, L), ready=fnum(ov["ready"], L), rank=fnum(ov["rank"] or 0, L), wp=fnum(int(m.get("wp", 0)), L)))
    rows = [[(tr(L, "xm_b_enter"), "xms", "w"), (tr(L, "xm_b_hunt"), "xms", "h")],
            [(tr(L, "xm_b_boss"), "xms", "b"), (tr(L, "xm_b_gifts"), "xms", "g")],
            [(tr(L, "xm_b_missions"), "xms", "m"), (tr(L, "xm_b_rewards"), "xms", "r")],
            [(tr(L, "xm_b_board"), "xms", "l")], nav(ctx)]
    return Out(top + "\n".join(lines), rows)


def _closed(ctx):
    return Out(alert=tr(ctx.lang, "xm_e_off"))


@action("xms")
async def xmas_panel(ctx, arg):
    L = ctx.lang
    parts = (arg or "").split(":")
    cmd = parts[0]
    if cmd == "":
        return await _home(ctx)
    if cmd == "e":
        return await _history(ctx)
    ev = await S.active_event()
    if not ev:
        return _closed(ctx) if cmd not in ("l",) else await _board(ctx)
    if cmd == "w":
        return _world(ctx, ev)
    if cmd == "h":
        return _hunt_menu(ctx, ev)
    if cmd == "hz" and len(parts) == 2:
        return await _hunt_go(ctx, parts[1])
    if cmd == "b":
        return await _boss(ctx, ev, "")
    if cmd in ("bs", "bw"):
        return await _boss_act(ctx, cmd)
    if cmd == "bz":
        return _seals(ctx, ev, "")
    if cmd == "sz" and len(parts) == 2:
        return await _seal_hit(ctx, parts[1])
    if cmd == "g":
        return _gifts(ctx, ev, "")
    if cmd == "gz" and len(parts) == 2:
        return await _gift_go(ctx, parts[1])
    if cmd == "m":
        return await _missions(ctx, "")
    if cmd == "mc" and len(parts) == 2:
        st, paid = await S.claim_mission(ctx.uid, parts[1])
        return await _missions(ctx, _claim_note(L, st, paid))
    if cmd == "r":
        return await _rewards(ctx, "")
    if cmd == "rc" and len(parts) == 2 and parts[1].isdigit():
        st, paid = await S.claim_milestone(ctx.uid, int(parts[1]))
        return await _rewards(ctx, _claim_note(L, st, paid))
    if cmd == "rs":
        return await _shop(ctx, "")
    if cmd == "rb" and len(parts) == 2 and parts[1].isdigit() and int(parts[1]) < len(X.SHOP):
        iid = X.SHOP[int(parts[1])][0]
        st, left = await S.shop_buy(ctx.uid, iid)
        return await _shop(ctx, tr(L, "xm_buy_" + st, left=fnum(left, L)))
    if cmd == "l":
        return await _board(ctx)
    return await _home(ctx)


def _claim_note(L, st, paid):
    return tr(L, "xm_claim_ok", r=_reward_line(L, paid)) if st == "ok" else tr(L, "xm_claim_" + st)


def _zone_name(L, zid):
    return f"{X.ZONES[zid]['icon']} {tr(L, 'xm_zone_' + zid)}"


def _world(ctx, ev):
    L = ctx.lang
    lines = [tr(L, "xm_world_intro")]
    for zid, z in X.ZONES.items():
        zz = ev["zones"][zid]
        line = tr(L, "xm_zone_line", name=_zone_name(L, zid), corr=fnum(int(zz["corr"]), L), foes=fnum(int(zz["foes"]), L), gifts=fnum(int(zz["gifts"]), L),
                  cleared=fnum(int(zz["cleared"]), L))
        if z["seal"]:
            if zz["seal_down"]:
                line += "\n   " + tr(L, "xm_seal_broken", name=tr(L, "xm_seal_" + z["seal"]))
            else:
                line += "\n   " + tr(L, "xm_seal_line", icon=X.SEAL_ICON[z["seal"]], name=tr(L, "xm_seal_" + z["seal"]), n=fnum(_pct(zz["seal_hp"], zz["seal_max"]), L))
        lines.append(line)
    lines.append(tr(L, "xm_world_effect"))
    return Out(head(ctx, "ttl_xms") + "\n".join(lines), _board_rows(ctx, []))


def _hunt_menu(ctx, ev):
    L = ctx.lang
    rows = [[(f"{X.ZONES[z]['icon']} {tr(L, 'xm_zone_' + z)} · {fnum(int(ev['zones'][z]['foes']), L)}", "xms", f"hz:{z}")] for z in X.ZONE_IDS]
    return Out(head(ctx, "ttl_xms") + tr(L, "xm_hunt_body"), _board_rows(ctx, rows))


async def _hunt_go(ctx, zone):
    st, doc = await S.start_hunt(ctx.uid, ctx.lang, zone)
    if st != "ok":
        return Out(alert=tr(ctx.lang, "xm_e_" + st))
    from handlers_combat import battle_panel
    return await battle_panel(ctx, doc, [])


@action("xmq")
async def xmas_leave(ctx, arg):
    if not await S.leave_hunt(ctx.uid, arg):
        return Out(alert=tr(ctx.lang, "xm_e_nofight"))
    return Out(tr(ctx.lang, "xm_left"), [[(tr(ctx.lang, "xm_b_hunt"), "xms", "h")], nav(ctx, ("xms", ""))])


async def hunt_result(ctx, doc, ev, o):
    """Result screen of a Frozen World fight (called by handlers_combat._pve_result)."""
    from handlers_combat import battle_text
    from i18n import fnum as f
    L = ctx.lang
    x = o["xmas"]
    body = battle_text(L, doc["state"], ev, head(ctx, "ttl_bt"))
    if not x["win"]:
        text = body + "\n\n" + tr(L, "xm_lose")
        return Out(text, [[(tr(L, "xm_b_hunt"), "xms", "h")], nav(ctx, ("xms", ""))])
    lines = [body, ""]
    if x.get("closed"):
        lines.append(tr(L, "xm_closed_mid"))
    elif x.get("capped"):
        lines.append(tr(L, "xm_hunt_capped"))
    else:
        lines.append(tr(L, "xm_win", xp=f(o["xp"], L), coins=f(o["coins"], L), shards=f(x.get("shards", 0), L), wp=f(x.get("wp", 0), L)))
        if o["levels"]:
            lines.append(tr(L, "bt_levelup", n=f(o["levels"], L)))
        if x.get("bonus") and x["bonus"].get("items"):
            lines.append(tr(L, "xm_hidden_bonus", r=_reward_line(L, x["bonus"])))
        if x.get("missions"):
            lines.append(tr(L, "xm_mission_done", n=f(len(x["missions"]), L)))
    lines.append(tr(L, "xm_corr_drop", n=f"{x.get('corr_drop', 0):.2f}"))
    return Out("\n".join(lines), [[(tr(L, "xm_again"), "xms", f"hz:{x['zone']}")], [(tr(L, "xm_b_hunt"), "xms", "h")], nav(ctx, ("xms", ""))])


# ---- the Silent King ------------------------------------------------------------------------------------------------------------------------------
async def _boss(ctx, ev, note):
    L = ctx.lang
    b = ev["boss"]
    ph = X.phase_of(b["hp"], b["max"])
    t = S.now()
    lines = [tr(L, "xm_boss_title"), tr(L, "xm_boss_hp", bar=bar(b["hp"], b["max"], 12), n=fnum(_pct(b["hp"], b["max"]), L), hp=fnum(max(0, b["hp"]), L)),
             tr(L, "xm_boss_phase", ph=fnum(ph, L), name=tr(L, f"xm_phase_{ph}"), sd=fnum(b["sd"], L))]
    if b.get("dead"):
        lines.append(tr(L, "xm_boss_dead"))
    elif b["sd"] < 3:
        lines.append(tr(L, "xm_boss_gate", n=fnum(int(X.GATES[b["sd"]] * 100), L)))
    la = b.get("last_attack")
    if la:
        lines.append(tr(L, "xm_boss_last", atk=tr(L, "xm_atk_" + la["name"]), who=esc(la["by"])))
    m = await S.col("xmas_members").find_one({"_id": X.member_id(ev["year"], ctx.uid)}) or {}
    from database import game_settings
    st = await game_settings()
    chill = X.chill_now(int(m.get("chill", 0)), float(m.get("chill_at", t)), t, float(st.get("xmas_chill_decay_min", 5)))
    lines.append(tr(L, "xm_boss_you", chill=fnum(chill, L), warm=fnum(S.live_warm(ev, t), L)))
    rows = []
    if not b.get("dead"):
        rows.append([(tr(L, "xm_b_strike"), "xms", "bs"), (tr(L, "xm_b_support"), "xms", "bw")])
    rows.append([(tr(L, "xm_b_seals"), "xms", "bz")])
    return Out(head(ctx, "ttl_xms") + (note + "\n\n" if note else "") + "\n".join(lines), _board_rows(ctx, rows))


async def _boss_act(ctx, cmd):
    L = ctx.lang
    st, info = await (S.boss_strike(ctx.uid) if cmd == "bs" else S.boss_support(ctx.uid))
    ev = await S.active_event()
    if not ev:
        return _closed(ctx)
    if st in ("off", "nochar", "level", "miss", "busy", "dead", "sealed", "cool"):
        if st == "cool":
            return Out(alert=tr(L, "xm_e_cool", s=fnum(int(info.get("wait", 1)), L)))
        if st == "sealed":
            return await _boss(ctx, ev, tr(L, "xm_sealed", n=fnum(int(X.GATES[min(3, info.get("sd", 0))] * 100), L)))
        return Out(alert=tr(L, "xm_e_" + st))
    if cmd == "bs":
        note = tr(L, "xm_strike", dmg=fnum(info["dmg"], L)) + (" " + tr(L, "xm_crit") if info["crit"] else "")
        if info["gated"]:
            note += "\n" + tr(L, "xm_gated")
        a = info["attack"]
        if a:
            note += "\n" + (tr(L, "xm_atk_warded", atk=tr(L, "xm_atk_" + a["name"])) if a["warded"] else
                            tr(L, "xm_atk_hit", atk=tr(L, "xm_atk_" + a["name"]), chill=fnum(a["chill"], L)))
        if info["killed"]:
            note += "\n" + tr(L, "xm_killed")
    else:
        note = tr(L, "xm_support", thawed=fnum(info["thawed"], L), allies=fnum(info["allies"], L), pct=fnum(info["pct"], L))
    return await _boss(ctx, ev, note)


def _seals(ctx, ev, note):
    L = ctx.lang
    from database import settings_cached
    need = int(settings_cached().get("xmas_seal_unlock", 25))
    lines, rows = [tr(L, "xm_seals_intro")], []
    for zid in X.seal_zones():
        z, zz = X.ZONES[zid], ev["zones"][zid]
        nmz = tr(L, "xm_seal_" + z["seal"])
        if zz["seal_down"]:
            lines.append(tr(L, "xm_seal_broken", name=nmz))
            continue
        if int(zz["cleared"]) < need:
            lines.append(tr(L, "xm_seal_locked", icon=X.SEAL_ICON[z["seal"]], name=nmz, zone=_zone_name(L, zid), c=fnum(int(zz["cleared"]), L), need=fnum(need, L)))
        else:
            lines.append(tr(L, "xm_seal_line", icon=X.SEAL_ICON[z["seal"]], name=nmz, n=fnum(_pct(zz["seal_hp"], zz["seal_max"]), L)))
            rows.append([(f"{X.SEAL_ICON[z['seal']]} {nmz}", "xms", f"sz:{zid}")])
    return Out(head(ctx, "ttl_xms") + (note + "\n\n" if note else "") + "\n".join(lines), [*rows, nav(ctx, ("xms", "b"))])


async def _seal_hit(ctx, zone):
    L = ctx.lang
    st, info = await S.seal_strike(ctx.uid, zone)
    ev = await S.active_event()
    if not ev:
        return _closed(ctx)
    if st == "cool":
        return Out(alert=tr(L, "xm_e_cool", s=fnum(int(info.get("wait", 1)), L)))
    if st != "ok":
        return _seals(ctx, ev, tr(L, "xm_seal_e_" + st, c=fnum(info.get("cleared", 0), L), need=fnum(info.get("need", 0), L)))
    note = tr(L, "xm_seal_hit", dmg=fnum(info["dmg"], L)) + ("\n" + tr(L, "xm_seal_break") if info["broke"] else "")
    return _seals(ctx, ev, note)


# ---- gifts, missions, rewards, boards ----------------------------------------------------------------------------------------------------------
def _gifts(ctx, ev, note):
    L = ctx.lang
    rows = [[(f"{X.ZONES[z]['icon']} {tr(L, 'xm_zone_' + z)} · {fnum(int(ev['zones'][z]['gifts']), L)} 🎁", "xms", f"gz:{z}")] for z in X.ZONE_IDS]
    return Out(head(ctx, "ttl_xms") + (note + "\n\n" if note else "") + tr(L, "xm_gifts_body"), _board_rows(ctx, rows))


async def _gift_go(ctx, zone):
    L = ctx.lang
    st, info = await S.open_gift(ctx.uid, L, zone)
    ev = await S.active_event()
    if not ev:
        return _closed(ctx)
    if st == "cool":
        return Out(alert=tr(L, "xm_e_cool", s=fnum(int(info.get("wait", 1)), L)))
    if st != "ok":
        return Out(alert=tr(L, "xm_g_e_" + st))
    if info["kind"] == "hidden":
        from handlers_combat import battle_panel
        out = await battle_panel(ctx, info["doc"], [])
        out.text = tr(L, "xm_gift_mimic") + "\n\n" + out.text
        return out
    note = tr(L, "xm_gift_" + info["kind"], r=_reward_line(L, info["paid"]))
    return _gifts(ctx, ev, note)


async def _missions(ctx, note):
    L = ctx.lang
    ev = await S.active_event()
    if not ev:
        return _closed(ctx)
    ch = await S.get_char(ctx.uid)
    if not ch:
        return Out(alert=tr(L, "xm_e_nochar"))
    m = await S.ensure_member(ctx.uid, ch, int(ev["year"]))
    lines, rows = [], []
    for i in sorted(m["missions"]):
        mi = m["missions"][i]
        if mi.get("seen") or mi.get("done"):
            title = tr(L, "xm_mis_" + mi["kind"], n=fnum(mi["target"], L), zone=tr(L, "xm_zone_" + mi["zone"]) if mi.get("zone") else "")
            state = "✅" if mi.get("done") else f"{fnum(mi['prog'], L)}/{fnum(mi['target'], L)}"
        else:
            title, state = tr(L, "xm_mis_secret"), "🔒"
        lines.append(f"{state} {title}")
        if mi.get("done") and f"m{i}" not in (m.get("claimed") or []):
            rows.append([(tr(L, "xm_b_claim") + f" #{fnum(int(i) + 1, L)}", "xms", f"mc:{i}")])
    if int(m.get("missions_done", 0)) >= X.MISSION_COUNT and "mbonus" not in (m.get("claimed") or []):
        rows.append([(tr(L, "xm_b_claim_bonus"), "xms", "mc:bonus")])
    return Out(head(ctx, "ttl_xms") + (note + "\n\n" if note else "") + tr(L, "xm_missions_body") + "\n\n" + "\n".join(lines), _board_rows(ctx, rows))


async def _rewards(ctx, note):
    L = ctx.lang
    ev = await S.active_event()
    if not ev:
        return _closed(ctx)
    ch = await S.get_char(ctx.uid)
    m = await S.ensure_member(ctx.uid, ch, int(ev["year"])) if ch else {}
    wp, lines, rows = int(m.get("wp", 0)), [], []
    for thr, r in X.MILESTONES:
        done = f"ms{thr}" in (m.get("claimed") or [])
        mark = "✅" if done else ("🎁" if wp >= thr else "🔒")
        lines.append(f"{mark} {fnum(thr, L)} WP — {_reward_line(L, r)}")
        if wp >= thr and not done:
            rows.append([(tr(L, "xm_b_claim") + f" {fnum(thr, L)}", "xms", f"rc:{thr}")])
    rows.append([(tr(L, "xm_b_shop"), "xms", "rs")])
    return Out(head(ctx, "ttl_xms") + (note + "\n\n" if note else "") + tr(L, "xm_rewards_body", wp=fnum(wp, L), shards=fnum(int(m.get("shards", 0)), L)) + "\n\n" + "\n".join(lines),
               _board_rows(ctx, rows))


async def _shop(ctx, note):
    L = ctx.lang
    ev = await S.active_event()
    if not ev:
        return _closed(ctx)
    ch = await S.get_char(ctx.uid)
    m = await S.ensure_member(ctx.uid, ch, int(ev["year"])) if ch else {}
    lines, rows = [], []
    for n, (iid, price, lim) in enumerate(X.SHOP):
        lines.append(f"{nm(iid, L)} — {fnum(price, L)} ❄️" + (f" ({tr(L, 'xm_limit', n=fnum(lim, L))})" if lim else ""))
        rows.append([(f"{fnum(price, L)} ❄️ · " + nm(iid, L), "xms", f"rb:{n}")])
    return Out(head(ctx, "ttl_xms") + (note + "\n\n" if note else "") + tr(L, "xm_shop_body", shards=fnum(int(m.get("shards", 0)), L)) + "\n\n" + "\n".join(lines),
               [*rows, nav(ctx, ("xms", "r"))])


async def _board(ctx):
    L = ctx.lang
    pi = S.phase_info()
    ev = await S.get_event(pi["year"])
    if not ev or ev.get("status") == "missed":
        return Out(head(ctx, "ttl_xms") + tr(L, "xm_board_none"), [nav(ctx, ("xms", ""))])
    top = await S.leaderboard(pi["year"], 10)
    medals = ["🥇", "🥈", "🥉"]
    lines = [f"{medals[i] if i < 3 else fnum(i + 1, L) + '.'} {esc(m['name'])} — {fnum(int(m['wp']), L)} WP" for i, m in enumerate(top)] or [tr(L, "xm_board_empty")]
    ov = await S.overview(ctx.uid)
    if ov["member"]:
        lines.append("\n" + tr(L, "xm_board_me", rank=fnum(ov["rank"] or 0, L), wp=fnum(int(ov["member"].get("wp", 0)), L)))
    return Out(head(ctx, "ttl_xms") + tr(L, "xm_board_title") + "\n" + "\n".join(lines), [nav(ctx, ("xms", ""))])


async def _history(ctx):
    L = ctx.lang
    hs = await S.history(3)
    if not hs:
        return Out(head(ctx, "ttl_xms") + tr(L, "xm_hist_none"), [nav(ctx, ("xms", ""))])
    blocks = []
    for h in hs:
        e = h["ending"]
        top = ", ".join(f"{esc(x['name'])} ({fnum(x['bwp'], L)})" for x in h.get("boss_top", [])[:3]) or "—"
        blocks.append(tr(L, "xm_hist_row", year=h["year"], icon=X.ENDINGS[e]["icon"], ending=tr(L, "xm_end_" + e), desc=tr(L, f"xm_end_{e}_d"),
                         players=fnum(h.get("players", 0), L), kills=fnum(h.get("kills", 0), L), corr=fnum(int(h.get("corruption", 0)), L), seals=fnum(h.get("seals", 0), L), top=top))
    return Out(head(ctx, "ttl_xms") + "\n\n".join(blocks), [nav(ctx, ("xms", ""))])


# ---- announcements (each handed out once by service_xmas.tick) ----------------------------------------------------------------------------------
async def _broadcast(bot, text_fn, btn_key=None):
    import asyncio
    from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError, TelegramRetryAfter
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    from database import col
    from handlers_world import _send_groups
    from security import make_cb
    from service_pace import bulk_slot
    await _send_groups(bot, text_fn)
    async for u in col("users").find({"blocked_bot": {"$ne": True}, "banned": {"$ne": True}}, {"telegram_id": 1, "lang": 1}):
        L = u.get("lang") if u.get("lang") in ("fa", "en") else "fa"
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=tr(L, "xm_b_open"), callback_data=make_cb("xms", "", u["telegram_id"]))]])
        try:
            await bot.send_message(u["telegram_id"], text_fn(L), reply_markup=kb)
        except TelegramForbiddenError:
            await col("users").update_one({"telegram_id": u["telegram_id"]}, {"$set": {"blocked_bot": True}})
        except TelegramRetryAfter as e:
            await asyncio.sleep(min(30, e.retry_after + 1))
        except TelegramAPIError:
            pass
        await bulk_slot()


async def announce_start(bot, doc):
    try:
        await _broadcast(bot, lambda L: tr(L, "xm_ann_start"))
    except Exception:
        log.exception("xmas start announcement failed")


async def announce_boss_dead(bot, doc):
    try:
        from handlers_world import _send_groups
        await _send_groups(bot, lambda L: tr(L, "xm_ann_boss_dead"))
    except Exception:
        log.exception("xmas boss announcement failed")


async def announce_end(bot, doc):
    try:
        e = (doc.get("ending") or {}).get("id") or "eternal_winter"
        await _broadcast(bot, lambda L: tr(L, "xm_ann_end", icon=X.ENDINGS[e]["icon"], ending=tr(L, "xm_end_" + e), desc=tr(L, f"xm_end_{e}_d")))
    except Exception:
        log.exception("xmas end announcement failed")
