"""Compact Telegram panels for SENKA 3.0. Buttons carry only the player's choice (never a document id):
the server resolves the clicking player's own expedition / raid, so callback data stays far under 64 bytes
and cannot point at another player's document."""
from i18n import esc, fnum
from ui import Out, action, head, nav
import service_infinite_world as S
from service_player import get_char
from data_infinite_world import FACILITIES, SPECIALIZATIONS

EXP_PATHS = ("safe", "balanced", "deep")
EXP_CHOICES = ("cautious", "advance", "hazard", "extract")
RAID_ACTIONS = ("strike", "guard", "support")


@action("inf")
async def infinite_home(ctx, arg):
    ch = await get_char(ctx.uid)
    loc = (ch or {}).get("location", "karakura")
    r = await S.region_tick(loc)
    text = head(ctx, "iw_title") + ctx.t("iw_home", loc=esc(loc), danger=fnum(int(r["danger"]), ctx.lang),
                                         corr=fnum(int(r["corruption"]), ctx.lang), res=fnum(int(r["resources"]), ctx.lang))
    rows = [[(ctx.t("iw_expedition"), "ixp", ""), (ctx.t("iw_domain"), "idm", "")],
            [(ctx.t("iw_nemesis"), "inm", ""), (ctx.t("iw_raid"), "ird", "")],
            [(ctx.t("iw_specialize"), "isp", "")], nav(ctx)]
    return Out(text, rows)


@action("ixp")
async def expedition(ctx, arg):
    a = arg or ""
    if a in EXP_PATHS:
        st, d = await S.start_expedition(ctx.uid, a)
        return Out(alert=ctx.t("iw_" + st)) if st != "ok" else _exp(ctx, d, ctx.t("iw_started"))
    if a in EXP_CHOICES:
        cur = await S.active_expedition(ctx.uid)
        if not cur:
            return Out(alert=ctx.t("iw_missing"))
        st, d = await S.expedition_step(ctx.uid, cur["_id"], a)
        if st == "extracted":
            return Out(head(ctx, "iw_expedition") + ctx.t("iw_extracted"), [nav(ctx, ("inf", ""))])
        return Out(alert=ctx.t("iw_" + st)) if not d else _exp(ctx, d, ctx.t("iw_step_" + st))
    cur = await S.active_expedition(ctx.uid)
    if cur:
        return _exp(ctx, cur)
    return Out(head(ctx, "iw_expedition") + ctx.t("iw_exp_intro"),
               [[(ctx.t("iw_" + p), "ixp", p) for p in EXP_PATHS], nav(ctx, ("inf", ""))])


def _exp(ctx, d, note=""):
    text = head(ctx, "iw_expedition") + (note + "\n" if note else "") + ctx.t(
        "iw_exp_state", stage=fnum(d.get("stage", 0), ctx.lang), total=fnum(d.get("max_stage", 0), ctx.lang),
        risk=fnum(d.get("risk", 0), ctx.lang))
    if d.get("status") in ("lost", "extracted"):
        return Out(text, [nav(ctx, ("inf", ""))])
    if d.get("status") == "ready":
        return Out(text, [[(ctx.t("iw_extract"), "ixp", "extract")], nav(ctx, ("inf", ""))])
    return Out(text, [[(ctx.t("iw_cautious"), "ixp", "cautious"), (ctx.t("iw_advance"), "ixp", "advance")],
                      [(ctx.t("iw_hazard"), "ixp", "hazard"), (ctx.t("iw_extract"), "ixp", "extract")],
                      nav(ctx, ("inf", ""))])


@action("inm")
async def nemesis(ctx, arg):
    n = await S.nemesis(ctx.uid)
    a = n.get("adapt") or {}
    return Out(head(ctx, "iw_nemesis") + ctx.t(
        "iw_nemesis_state", name=esc(n["name"]), arch=ctx.t("iw_arch_" + n["archetype"]), level=fnum(n["level"], ctx.lang),
        evo=fnum(n["evolution"], ctx.lang), mat=fnum(n["materials"], ctx.lang), counter=esc(a.get("counter") or "—")),
        [nav(ctx, ("inf", ""))])


@action("idm")
async def domain(ctx, arg):
    if arg in FACILITIES:
        st, _ = await S.upgrade_facility(ctx.uid, arg)
        if st != "ok":
            return Out(alert=ctx.t("iw_domain_" + st))
    d = await S.get_domain(ctx.uid)
    fs = d.get("facilities") or {}
    lines = [ctx.t("iw_facility_line", name=ctx.t("iw_f_" + k), level=fnum(fs.get(k, 0), ctx.lang), max=fnum(v["max"], ctx.lang))
             for k, v in FACILITIES.items()]
    rows = [[(ctx.t("iw_f_" + k), "idm", k)] for k in FACILITIES]
    return Out(head(ctx, "iw_domain") + "\n".join(lines), rows + [nav(ctx, ("inf", ""))])


@action("isp")
async def specialize(ctx, arg):
    if arg:
        st = await S.specialization(ctx.uid, arg)
        if st != "ok":
            return Out(alert=ctx.t("iw_spec_" + st))
    cur = await S.specialization(ctx.uid)
    text = head(ctx, "iw_specialize") + ctx.t("iw_spec_current", name=ctx.t("iw_s_" + cur) if cur else "—")
    rows = [] if cur else [[(ctx.t("iw_s_" + k), "isp", k)] for k in SPECIALIZATIONS]
    return Out(text, rows + [nav(ctx, ("inf", ""))])


@action("ird")
async def raid(ctx, arg):
    a = arg or ""
    if a == "new":
        d = await S.my_raid(ctx.uid) or await S.create_raid(ctx.uid, 1)
        return _raid(ctx, d)
    if a in RAID_ACTIONS:
        cur = await S.my_raid(ctx.uid)
        if not cur:
            return Out(alert=ctx.t("iw_missing"))
        st, d = await S.raid_action(ctx.uid, cur["_id"], a)
        return Out(alert=ctx.t("iw_" + st)) if not d else _raid(ctx, d, ctx.t("iw_raid_" + st), done=(st == "won"))
    cur = await S.my_raid(ctx.uid)
    if cur:
        return _raid(ctx, cur)
    return Out(head(ctx, "iw_raid") + ctx.t("iw_raid_intro"), [[(ctx.t("iw_raid_create"), "ird", "new")], nav(ctx, ("inf", ""))])


def _raid(ctx, d, note="", done=False):
    text = head(ctx, "iw_raid") + (note + "\n" if note else "") + ctx.t(
        "iw_raid_state", hp=fnum(max(0, d["hp"]), ctx.lang), max=fnum(d["max_hp"], ctx.lang),
        phase=fnum(d.get("phase", 1), ctx.lang), tele=ctx.t("iw_tele_" + d.get("telegraph", "spiritual_storm")))
    if done or d.get("hp", 1) <= 0:
        return Out(text, [nav(ctx, ("inf", ""))])
    return Out(text, [[(ctx.t("iw_" + x), "ird", x) for x in RAID_ACTIONS], nav(ctx, ("inf", ""))])
