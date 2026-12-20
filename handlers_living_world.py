"""Player-facing Living World hub and actions."""
import time

from data_races import LOCATIONS
from service_player import get_char
from service_living_world import (
    BUILDINGS, RESOURCE_NAMES, TRAITS, archive, discover, gather, hideout_upgrade, set_trait, world_status,
)
from ui import Out, action, head, nav


def _loc(loc, lang):
    row = LOCATIONS.get(loc) or {}
    return row.get("fa" if lang == "fa" else "en", loc) if isinstance(row, dict) else loc


def _resource(key, lang):
    pair = RESOURCE_NAMES.get(key, (key, key))
    return pair[0 if lang == "fa" else 1]


@action("lwv")
async def living_world(ctx, arg):
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"))
    data = await world_status(ctx.uid)
    mats = data["materials"]
    home = data["hideout"]
    fa = ctx.lang == "fa"
    loc = _loc(ch.get("location", "soul_society"), ctx.lang)
    lines = [
        head(ctx, "ttl_wrd"),
        ctx.t("living_title"),
        ctx.t("living_location", loc=loc),
        "",
        ctx.t("living_materials"),
    ]
    found = False
    for key, amount in sorted(mats.items()):
        amount = int(amount or 0)
        if amount > 0:
            found = True
            lines.append(f"▪️ {_resource(key, ctx.lang)}: {amount}")
    if not found:
        lines.append("—")
    lines.extend([
        "",
        ctx.t("living_hideout"),
        ctx.t("living_hideout_level", level=int(home.get("level", 1))),
    ])
    buildings = home.get("buildings") or {}
    for key, spec in BUILDINGS.items():
        level = int(buildings.get(key, 0))
        lines.append(ctx.t("living_building_level", name=spec["fa" if fa else "en"], level=level))
        if key == "archive":
            effect = ctx.t("living_perk_archive", level=level)
        elif key == "forge":
            effect = ctx.t("living_perk_forge", level=level)
        else:
            effect = ctx.t("living_perk_garden", level=level)
        lines.append(f"   <i>{effect}</i>")

    if fa:
        rows = [
            [(ctx.t("living_btn_explore"), "lwd", ""), (ctx.t("living_btn_gather"), "lwg", "")],
            [(ctx.t("living_btn_archive"), "lwu", "archive"), (ctx.t("living_btn_forge"), "lwu", "forge")],
            [(ctx.t("living_btn_garden"), "lwu", "garden"), (ctx.t("living_btn_log"), "lwa", "")],
            [(ctx.t("living_btn_zanpakuto"), "znp", ""), (ctx.t("living_btn_awakening"), "awk", "")],
            [(ctx.t("living_btn_market"), "mkt", ""), (ctx.t("living_btn_auction"), "mka", "")],
            [(ctx.t("living_btn_territory"), "ter", ""), (ctx.t("living_btn_organization"), "os", "")],
            [(ctx.t("living_btn_tournament"), "tour", ""), (ctx.t("living_btn_chronicle"), "chr", "")],
            [(ctx.t("living_btn_trait"), "ltr", ""), (ctx.t("living_btn_rank"), "brk", "")],
            [(ctx.t("living_btn_hof"), "hof", "")],
            nav(ctx),
        ]
    else:
        rows = [
            [(ctx.t("living_btn_explore"), "lwd", ""), (ctx.t("living_btn_gather"), "lwg", "")],
            [(ctx.t("living_btn_archive"), "lwu", "archive"), (ctx.t("living_btn_forge"), "lwu", "forge")],
            [(ctx.t("living_btn_garden"), "lwu", "garden"), (ctx.t("living_btn_log"), "lwa", "")],
            [(ctx.t("living_btn_zanpakuto"), "znp", ""), (ctx.t("living_btn_awakening"), "awk", "")],
            [(ctx.t("living_btn_market"), "mkt", ""), (ctx.t("living_btn_auction"), "mka", "")],
            [(ctx.t("living_btn_territory"), "ter", ""), (ctx.t("living_btn_organization"), "os", "")],
            [(ctx.t("living_btn_tournament"), "tour", ""), (ctx.t("living_btn_chronicle"), "chr", "")],
            [(ctx.t("living_btn_trait"), "ltr", ""), (ctx.t("living_btn_rank"), "brk", "")],
            [(ctx.t("living_btn_hof"), "hof", "")],
            nav(ctx),
        ]
    return Out("\n".join(lines), rows)


@action("lwg")
async def living_gather(ctx, arg):
    status, data = await gather(ctx.uid)
    fa = ctx.lang == "fa"
    if status == "ok":
        msg = f"{_resource(data['resource'], ctx.lang)}: +{data['amount']}"
    elif status == "cooldown":
        msg = ctx.t("living_gather_cooldown", seconds=data["seconds"])
    elif status == "cap":
        msg = ctx.t("living_gather_cap")
    else:
        msg = ctx.t("not_registered")
    out = await living_world(ctx, "")
    out.alert = msg
    return out


@action("lwd")
async def living_discover(ctx, arg):
    status, data = await discover(ctx.uid)
    fa = ctx.lang == "fa"
    if status == "ok":
        msg = (
            f"مکان تازه کشف شد: {data['fa']}\n+{data['amount']} {_resource(data['resource'], ctx.lang)}"
            if fa else
            f"New site discovered: {data['en']}\n+{data['amount']} {_resource(data['resource'], ctx.lang)}"
        )
    elif status == "cooldown":
        msg = ctx.t("living_discover_cooldown", seconds=data["seconds"])
    elif status == "cap":
        msg = ctx.t("living_discover_cap")
    else:
        msg = ctx.t("not_registered")
    out = await living_world(ctx, "")
    out.alert = msg
    return out


@action("lwu")
async def living_upgrade(ctx, arg):
    status, data = await hideout_upgrade(ctx.uid, arg)
    fa = ctx.lang == "fa"
    if status == "ok":
        spec = BUILDINGS[arg]
        msg = ctx.t("living_upgrade_success", name=spec["fa" if fa else "en"], level=data["level"])
    elif status == "materials":
        msg = (
            f"منابع کافی نیست؛ {data['need']} عدد {_resource(data['resource'], ctx.lang)} لازم است."
            if fa else
            f"Not enough materials; need {data['need']} {_resource(data['resource'], ctx.lang)}."
        )
    elif status == "coins":
        msg = ctx.t("living_need_coins", cost=data["cost"])
    elif status == "max":
        msg = ctx.t("living_upgrade_max")
    elif status == "cooldown":
        msg = ctx.t("living_wait")
    else:
        msg = ctx.t("living_invalid")
    out = await living_world(ctx, "")
    out.alert = msg
    return out


@action("lwa")
async def living_archive(ctx, arg):
    records = await archive(ctx.uid, 10)
    fa = ctx.lang == "fa"
    lines = [
        head(ctx, "ttl_chr"),
        ctx.t("living_log_title"),
    ]
    for record in records:
        stamp = time.strftime("%Y-%m-%d", time.gmtime(int(record.get("at", 0))))
        title = record.get("fa" if fa else "en", "—")
        lines.append(f"▪️ {title} — {_loc(record.get('loc'), ctx.lang)} · {stamp}")
    if not records:
        lines.append(ctx.t("living_log_empty"))
    return Out("\n".join(lines), [nav(ctx, ("lwv", ""))])



@action("ltr")
async def living_trait_panel(ctx, arg):
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"))
    fa = ctx.lang == "fa"
    current = ch.get("living_trait")
    lines = [
        head(ctx, "ttl_wrd"),
        ctx.t("living_trait_title"),
        "از سطح ۳۰ می‌توانی یک ویژگی را فعال کنی. تغییر ویژگی پس از انتخاب اول ۱۰٬۰۰۰ سکه هزینه دارد."
        if fa else "Unlocks at level 30. Your first choice is free; changing it later costs 10,000 coins.",
        "",
        ctx.t("living_trait_current", name=TRAITS[current]["fa" if fa else "en"] if current in TRAITS else ctx.t("living_trait_none")),
    ]
    rows = []
    for key, spec in TRAITS.items():
        name = spec["fa" if fa else "en"]
        desc = spec["desc_fa" if fa else "desc_en"]
        mark = "✓ " if current == key else ""
        rows.append([(f"{mark}{name} — {desc}", "lta", key)])
    rows.append(nav(ctx, ("lwv", "")))
    return Out("\n".join(lines), rows)


@action("lta")
async def living_trait_choose(ctx, arg):
    status, data = await set_trait(ctx.uid, arg)
    fa = ctx.lang == "fa"
    if status == "ok":
        name = TRAITS[arg]["fa" if fa else "en"]
        msg = ctx.t("living_trait_success", name=name)
        if data.get("cost"):
            msg += ctx.t("living_trait_cost", cost=data["cost"])
    elif status == "locked":
        msg = ctx.t("living_trait_locked")
    elif status == "coins":
        msg = ctx.t("living_trait_need_coins", cost=data["cost"])
    elif status == "same":
        msg = ctx.t("living_trait_same")
    elif status == "cooldown":
        msg = "چند لحظه صبر کن." if fa else "Please wait a moment."
    else:
        msg = ctx.t("living_trait_invalid")
    out = await living_trait_panel(ctx, "")
    out.alert = msg
    return out
