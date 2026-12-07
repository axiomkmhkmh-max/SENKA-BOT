"""Home, profile, stat upgrades, world map, exploration, quests, ranking, daily,
mini-games, guilds, settings and help."""
import random
import time

from pymongo import ReturnDocument

from data_crafting import cosmetic_tag, player_bonus
from data_items import ALL
from data_races import LOCATIONS, RACES, STAT_ICON, STATS, soft_stat
from database import col, game_settings, try_cooldown
from render import pick
from fmt import effect_text, nm, race_name, rarity_name, stats_block, title_of
from handlers_world import bonus_line, world_line
from service_interact import crowd_counts, find_trace
from service_worldcore import mods_for
from service_worldstate import on_action_bg, territory_income, territory_owners
from i18n import bar, esc, fnum
from security import clean_name
from data_lore import streak_line
from data_misc import LOC_DESC
from service_combat import active_pve, rank_label, rank_letter
from service_economy import inv_add, roll_drop
from service_player import (add_coins, add_xp, claim_daily, claim_quest, energy_now, get_char, max_hp, max_reiatsu,
                            power, quest_list, set_lang, spend_energy, xp_to_next)
from service_social import (guild_create, guild_deposit, guild_join, guild_leave, guild_list, mg_answer, mg_new)
from ui import Out, action, chunk, head, input_handler, nav, pager


async def need_char(ctx):
    ch = await get_char(ctx.uid)
    return ch


def loc_name(loc_id: str, lang: str) -> str:
    return LOCATIONS[loc_id]["fa" if lang == "fa" else "en"]


@action("home")
async def home(ctx, arg):
    ch = await need_char(ctx)
    if not ch:
        return Out(ctx.t("not_registered"))
    st = await game_settings()
    L = ctx.lang
    en, nxt, _ = energy_now(ch, st)
    hp = max_hp(ch["level"], soft_stat(ch["stats"]["hakuda"]), RACES[ch["race"]]["mods"].get("hp", 1.0))
    re = max_reiatsu(ch["level"], soft_stat(ch["stats"]["reiatsu"]))
    need = xp_to_next(ch["level"])
    text = (head(ctx, "ttl_home") +
            ctx.t("home_body", name=esc(ch["name"]), race=race_name(ch["race"], L), title=title_of(ch, L), lvl=fnum(ch["level"], L),
                  xpbar=bar(ch["xp"], need), xp=fnum(ch["xp"], L), need=fnum(need, L), power=fnum(power(ch), L), hp=fnum(hp, L),
                  re=fnum(re, L), loc=loc_name(ch["location"], L), en=fnum(en, L), enmax=fnum(st["energy_max"], L),
                  coins=fnum(ch["coins"], L), pts=fnum(ch.get("points", 0), L)))
    if ch["level"] < 6 and ch.get("wins", 0) < 10:  # newcomers: one line that says what to do next
        text += "\n\n" + ctx.t("home_tip")
    else:
        text += "\n\n" + await world_line(ctx, ch)
    banner = "🌑 ━━━━━━━━━━━━━━━━━━ 🌑\n"
    text = banner + text + "\n🌑 ━━━━━━━━━━━━━━━━━━ 🌑"
    # home: the things people use every minute, in a 2-column grid; everything else lives in "More", grouped
    rows = [[(ctx.t("m_exp"), "exp", ""), (ctx.t("m_bt"), "bt", "")],
            [(ctx.t("m_dgn"), "dgn", ""), (ctx.t("m_gch"), "gch", "")],
            [(ctx.t("m_prof"), "prof", ""), (ctx.t("m_bag"), "bag", "0")],
            [(ctx.t("m_qst"), "qst", ""), (ctx.t("m_mkt"), "mkt", "")],
            [(ctx.t("m_dly"), "dly", ""), (ctx.t("m_rnk"), "rnk", "")],
            [(ctx.t("m_map"), "map", ""), (ctx.t("m_crf"), "crf", "")],
            [(ctx.t("b_more"), "menu2", "")]]
    return Out(text, rows)


@action("menu2")
async def menu2(ctx, arg):
    rows = [[(ctx.t("mg_adv"), "mg", "adv"), (ctx.t("mg_grow"), "mg", "grow")],
            [(ctx.t("mg_soc"), "mg", "soc"), (ctx.t("mg_fun"), "mg", "fun")],
            [(("✨ امکانات" if ctx.lang == "fa" else "✨ Extras"), "xf", "")],
            [(ctx.t("m_set"), "set", ""), (ctx.t("m_hlp"), "hlp", "")], nav(ctx)]
    return Out(head(ctx, "ttl_menu") + ctx.t("menu_body"), rows)


# "More" is split into four small groups of at most 4 buttons, so no screen ever shows a wall of options.
# m_inf (SENKA 3.0 Infinite World hub) is the entry point for expeditions, Nemesis, the personal domain and raids.
MENU_GROUPS = {
    "adv": [[("m_dgn", "dgn"), ("m_twr", "twr")], [("m_avl", "avl"), ("m_lbs", "lbs")], [("m_war", "war"), ("m_evt", "evt")],
            [("m_rce", "rce"), ("m_map", "map")], [("m_abr", "abr"), ("m_wrd", "wrd")], [("m_mnr", "mnr"), ("m_xms", "xms")],
            [("m_inf", "inf")]],
    "grow": [[("m_abl", "abl"), ("m_gch", "gch")], [("m_crf", "crf"), ("m_dsp", "dsp")], [("m_art", "art"), ("m_inr", "inr")],
             [("m_in2", "in2"), ("m_sat", "sat")], [("m_rsh", "rsh"), ("m_els", "els")], [("m_div", "div"), ("m_hlf", "hlf")]],
    "soc": [[("m_rnk", "rnk"), ("m_gld", "gld")]],
    "fun": [[("m_dly", "dly"), ("m_whl", "whl")], [("m_mgm", "mgm")]],
}


@action("mg")
async def menu_group(ctx, arg):
    if arg not in MENU_GROUPS:
        return await menu2(ctx, "")
    rows = [[(ctx.t(key), code, "") for key, code in row] for row in MENU_GROUPS[arg]]
    rows.append(nav(ctx, ("menu2", "")))
    return Out(head(ctx, "ttl_menu") + ctx.t("mg_" + arg + "_body"), rows)


# ---- profile & upgrades -------------------------------------------------------------
@action("prof")
async def profile(ctx, arg):
    ch = await need_char(ctx)
    L = ctx.lang
    hp = max_hp(ch["level"], soft_stat(ch["stats"]["hakuda"]), RACES[ch["race"]]["mods"].get("hp", 1.0))
    re_max = max_reiatsu(ch["level"], soft_stat(ch["stats"]["reiatsu"]))
    need = xp_to_next(ch["level"])
    vitals = f"<code>{bar(ch['xp'], need)}</code> ⭐ {fnum(ch['xp'], L)}/{fnum(need, L)}   ❤️ {fnum(hp, L)}   🔵 {fnum(re_max, L)}"
    lines = [head(ctx, "ttl_prof"), vitals,
             ctx.t("prof_body", name=esc(ch["name"]), race=race_name(ch["race"], L), title=title_of(ch, L), lvl=fnum(ch["level"], L),
                   rank=rank_label(ch["rating"], L), rating=fnum(ch["rating"], L), bond=fnum(min(100, __import__("data_zanpakuto").bond_value(ch) // 5), L), plus=fnum((ch.get("weapon_plus") or {}).get(ch.get("weapon_id"), 0), L), w=fnum(ch["wins"], L), l=fnum(ch["losses"], L),
                   pw=fnum(ch["pvp_w"], L), pl=fnum(ch["pvp_l"], L), power=fnum(power(ch), L)),
             stats_block(ctx, ch["stats"]),
             "🧿 " + bonus_line(ctx, player_bonus(ch, ALL, await game_settings())),
             f"⚔️ {nm(ch['weapon_id'], L)}\n🛡️ {nm(ch.get('armor_id'), L)}\n💍 {nm(ch.get('acc_id'), L)}\n📿 {nm(ch.get('charm_id'), L)}"]
    from handlers_battlerank import rank_title
    lines.insert(3, ctx.t("prof_rank_line", t=await rank_title(ch, L)))  # the battle-rank title, beside the race title
    if ch.get("artifact"):
        from data_artifacts import art_name
        lines.append("🔱 " + art_name(ch["artifact"], L))
    if ch.get("final_judgment_cleared"):
        lines.append(ctx.t("fj_clear_title"))
    if ch.get("kenpachi_art"):
        from data_battlerank import KENPACHI_ART
        lines.append("👁 " + KENPACHI_ART["name"][0 if L == "fa" else 1])
    if ch.get("points", 0) > 0:
        lines.append("💡 " + ("امتیاز ارتقا داری؛ از دکمه‌ی ارتقا استفاده کن." if L == "fa" else "You have upgrade points; open Upgrade to spend them."))
    if ch.get("guild_id"):
        g = await col("guilds").find_one({"_id": ch["guild_id"]})
        if g:
            lines.append("🛡️ " + esc(g["name_fa" if L == "fa" else "name_en"]))
    rows = [[(ctx.t("b_upgrade") + f" ({ch.get('points', 0)})", "upg", "")], [(ctx.t("m_bag"), "bag", "0"), (ctx.t("m_pty"), "pty", "0")], [(ctx.t("b_forge"), "frg", ""), (ctx.t("m_eqp"), "eqp", "")],
            [("🧍 " + ("تن من" if L == "fa" else "What I wear"), "worn", ""), ("🗡 " + ("سلاح نژاد" if L == "fa" else "Race weapon"), "rwp", "")],
            [("🎖 " + ("رنک نبرد" if L == "fa" else "Battle Rank"), "brk", "")]]
    gen = ch.get("gen_skill")  # general skill: any race can equip one (see data_race_rules.GENERAL_SKILLS)
    gen_name = {"guard": ("گارد", "Guard"), "strike": ("ضربه‌ی عمومی", "General strike"), "focus": ("تمرکز", "Focus")}.get(gen, ("هیچ", "None"))
    rows.append([("🧩 " + ("مهارت عمومی: " if L == "fa" else "General skill: ") + gen_name[0 if L == "fa" else 1], "gsp", "")])
    if ch.get("race") in ("shinigami", "visored"):  # the boss attack switch, reachable from the profile too
        kido = ch.get("boss_style") == "kido"
        if L == "fa":
            lbl = "🔁 حمله به باس: " + ("هادو" if kido else "زانپاکتو")
        else:
            lbl = "🔁 Boss attack: " + ("Hadō" if kido else "Zanpakutō")
        rows.append([(lbl, "bsp", "")])
    rows.append(nav(ctx))
    return Out("\n".join(lines), rows)


@action("bsp")
async def boss_style_profile(ctx, arg):
    me = await get_char(ctx.uid)
    if not me or me.get("race") not in ("shinigami", "visored"):
        return Out(alert=("فقط شینیگامی و ویزرد می‌تونن با هادو به باس حمله کنن." if ctx.lang == "fa"
                          else "Only Shinigami and Visored can strike bosses with Hadō."))
    new = "blade" if me.get("boss_style") == "kido" else "kido"
    await col("characters").update_one({"user_id": ctx.uid}, {"$set": {"boss_style": new}})
    return await profile(ctx, "")


@action("gsp")
async def general_skill_switch(ctx, arg):
    from data_race_rules import GEN_ORDER
    me = await get_char(ctx.uid)
    if not me:
        return Out(alert=ctx.t("not_registered"))
    cur = me.get("gen_skill")
    new = GEN_ORDER[(GEN_ORDER.index(cur) + 1) % len(GEN_ORDER)] if cur in GEN_ORDER else GEN_ORDER[1]
    await col("characters").update_one({"user_id": ctx.uid}, {"$set": {"gen_skill": new}})
    return await profile(ctx, "")


@action("upg")
async def upgrade(ctx, arg):
    L = ctx.lang
    from service_soul import AWK_LEVEL, AWK_SLOTS, stat_cap
    base_max = int((await game_settings()).get("stat_max", 500))  # Nov 23: no stat goes above this by spending points
    k, _, many = (arg or "").partition(":")  # "zanjutsu" = +1, "zanjutsu:10" = +10 (or all points left when fewer)
    if k == "awk" and many in STATS:  # level 300+: mark a stat as Awakened (its cap grows with every level past 300)
        me = await get_char(ctx.uid)
        awk = list(me.get("awk_stats") or [])
        if int(me["level"]) < AWK_LEVEL:
            return Out(alert=(f"🔒 از لول {fnum(AWK_LEVEL, L)} باز می‌شود." if L == "fa" else f"🔒 Opens at level {AWK_LEVEL}."))
        if many not in awk:
            if len(awk) >= AWK_SLOTS:
                return Out(alert=("هر دو استت بیدار انتخاب شده‌اند (با ریست استت آزاد می‌شوند)." if L == "fa"
                                  else "Both Awakened stats are chosen (a stat reset frees them)."))
            await col("characters").update_one({"user_id": ctx.uid, "awk_stats.1": {"$exists": False}}, {"$addToSet": {"awk_stats": many}})
        k = ""
    if k in STATS:
        want = 10 if many == "10" else 1
        doc = (await col("characters").find_one({"user_id": ctx.uid}, {"points": 1, f"stats.{k}": 1, "level": 1, "awk_stats": 1})) or {}
        have, cur = int(doc.get("points", 0)), int((doc.get("stats") or {}).get(k, 0))
        smax = stat_cap(doc, k, base_max)
        if cur >= smax:
            return Out(alert=(f"⭐ این استت به سقف {fnum(smax, L)} رسیده." if L == "fa" else f"⭐ This stat is at the cap ({smax})."))
        n = min(want, have, smax - cur)
        r = await col("characters").update_one({"user_id": ctx.uid, "points": {"$gte": n}, f"stats.{k}": {"$lte": smax - n}}, {"$inc": {"points": -n, f"stats.{k}": n}}) if n >= 1 else None
        if not r or not r.modified_count:
            return Out(alert=ctx.t("no_points"))
    ch = await get_char(ctx.uid)
    awk = list(ch.get("awk_stats") or [])
    rows = [[(f"➕ {STAT_ICON[s]}{'🌟' if s in awk else ''} {ctx.t('stat_' + s)}: {fnum(int(ch['stats'][s]), L)}/{fnum(stat_cap(ch, s, base_max), L)}", "upg", s),
             ("+" + fnum(10, L), "upg", s + ":10")]
            for s in STATS]
    body = ctx.t("upg_body", pts=fnum(ch.get("points", 0), L))
    if int(ch["level"]) >= AWK_LEVEL:
        body += ("\n\n🌟 <b>استت بیدار</b>: از لول ۳۰۰ دو استت انتخاب کن؛ سقف آن‌ها به ازای هر لول بالای ۳۰۰ یکی بالا می‌رود."
                 if L == "fa" else "\n\n🌟 <b>Awakened stats</b>: from level 300 pick two stats; their cap rises by 1 for every level past 300.")
        if len(awk) < AWK_SLOTS:
            pick = [(f"🌟 {ctx.t('stat_' + s)}", "upg", "awk:" + s) for s in STATS if s not in awk]
            rows += [pick[i:i + 3] for i in range(0, len(pick), 3)]
    rows.append(nav(ctx, ("prof", "")))
    return Out(head(ctx, "ttl_upg") + body, rows)
