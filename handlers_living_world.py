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
        "<b>جهان زنده</b>" if fa else "<b>Living World</b>",
        f"موقعیت فعلی: <b>{loc}</b>" if fa else f"Current region: <b>{loc}</b>",
        "",
        "<b>منابع جمع‌آوری‌شده</b>" if fa else "<b>Gathered resources</b>",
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
        "<b>اقامتگاه شخصی</b>" if fa else "<b>Personal hideout</b>",
        f"سطح اقامتگاه: {int(home.get('level', 1))}" if fa else f"Hideout level: {int(home.get('level', 1))}",
    ])
    buildings = home.get("buildings") or {}
    for key, spec in BUILDINGS.items():
        level = int(buildings.get(key, 0))
        lines.append(f"▪️ {spec['fa' if fa else 'en']}: {level}/3")
        if key == "archive":
            effect = f"+{level} سهمیه‌ی اکتشاف و +{level} منبع در هر کشف" if fa else f"+{level} daily discoveries and +{level} resource per discovery"
        elif key == "forge":
            effect = f"+{level} منبع در هر جمع‌آوری" if fa else f"+{level} resource per gathering"
        else:
            effect = f"+{level} جمع‌آوری روزانه" if fa else f"+{level} daily gathering attempts"
        lines.append(f"   <i>{effect}</i>")

    if fa:
        rows = [
            [("کاوش منطقه", "lwd", ""), ("جمع‌آوری منابع", "lwg", "")],
            [("ارتقای آرشیو", "lwu", "archive"), ("ارتقای کارگاه", "lwu", "forge")],
            [("ارتقای باغ روح", "lwu", "garden"), ("دفتر اکتشافات", "lwa", "")],
            [("تسلط زانپاکتو", "znp", ""), ("بیداری قدرت", "awk", "")],
            [("بازار بازیکنان", "mkt", ""), ("مزایده", "mka", "")],
            [("قلمروها", "ter", ""), ("رقابت سازمان‌ها", "os", "")],
            [("تورنمنت", "tour", ""), ("سالنامه جهان", "chr", "")],
            [("ویژگی ذاتی", "ltr", ""), ("رنک نبرد و عناوین", "brk", "")],
            [("تالار افتخارات", "hof", "")],
            nav(ctx),
        ]
    else:
        rows = [
            [("Explore Region", "lwd", ""), ("Gather Resources", "lwg", "")],
            [("Upgrade Archive", "lwu", "archive"), ("Upgrade Forge", "lwu", "forge")],
            [("Upgrade Spirit Garden", "lwu", "garden"), ("Discovery Log", "lwa", "")],
            [("Zanpakuto Mastery", "znp", ""), ("Awakening", "awk", "")],
            [("Player Market", "mkt", ""), ("Auction", "mka", "")],
            [("Territories", "ter", ""), ("Organization Rivalry", "os", "")],
            [("Tournament", "tour", ""), ("World Chronicle", "chr", "")],
            [("Passive Trait", "ltr", ""), ("Battle Rank & Titles", "brk", "")],
            [("Hall of Fame", "hof", "")],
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
        msg = f"برای جمع‌آوری بعدی {data['seconds']} ثانیه صبر کن." if fa else f"Gathering is available in {data['seconds']} seconds."
    elif status == "cap":
        msg = "سهمیه‌ی روزانه‌ی جمع‌آوری تمام شده." if fa else "Your daily gathering limit has been reached."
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
        msg = f"زمان باقی‌مانده: {data['seconds']} ثانیه" if fa else f"Cooldown: {data['seconds']} seconds."
    elif status == "cap":
        msg = "سهمیه‌ی روزانه‌ی اکتشاف تمام شده." if fa else "Your daily discovery limit has been reached."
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
        msg = f"{spec['fa']} به سطح {data['level']} ارتقا یافت." if fa else f"{spec['en']} upgraded to level {data['level']}."
    elif status == "materials":
        msg = (
            f"منابع کافی نیست؛ {data['need']} عدد {_resource(data['resource'], ctx.lang)} لازم است."
            if fa else
            f"Not enough materials; need {data['need']} {_resource(data['resource'], ctx.lang)}."
        )
    elif status == "coins":
        msg = f"به {data['cost']} سکه نیاز داری." if fa else f"You need {data['cost']} coins."
    elif status == "max":
        msg = "این بخش به بالاترین سطح رسیده." if fa else "This building is already at max level."
    elif status == "cooldown":
        msg = "چند لحظه صبر کن و دوباره تلاش کن." if fa else "Wait a moment before trying again."
    else:
        msg = "درخواست نامعتبر است." if fa else "Invalid upgrade."
    out = await living_world(ctx, "")
    out.alert = msg
    return out


@action("lwa")
async def living_archive(ctx, arg):
    records = await archive(ctx.uid, 10)
    fa = ctx.lang == "fa"
    lines = [
        head(ctx, "ttl_chr"),
        "<b>دفتر اکتشافات</b>" if fa else "<b>Discovery Log</b>",
    ]
    for record in records:
        stamp = time.strftime("%Y-%m-%d", time.gmtime(int(record.get("at", 0))))
        title = record.get("fa" if fa else "en", "—")
        lines.append(f"▪️ {title} — {_loc(record.get('loc'), ctx.lang)} · {stamp}")
    if not records:
        lines.append("هنوز مکانی کشف نکرده‌ای." if fa else "You have not discovered any sites yet.")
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
        "<b>ویژگی ذاتی</b>" if fa else "<b>Passive Trait</b>",
        "از سطح ۳۰ می‌توانی یک ویژگی را فعال کنی. تغییر ویژگی پس از انتخاب اول ۱۰٬۰۰۰ سکه هزینه دارد."
        if fa else "Unlocks at level 30. Your first choice is free; changing it later costs 10,000 coins.",
        "",
        ("ویژگی فعلی: " if fa else "Equipped trait: ") + (TRAITS[current]["fa" if fa else "en"] if current in TRAITS else ("نداری" if fa else "None")),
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
        msg = f"ویژگی {name} فعال شد." if fa else f"{name} trait equipped."
        if data.get("cost"):
            msg += f" هزینه: {data['cost']} سکه." if fa else f" Cost: {data['cost']} coins."
    elif status == "locked":
        msg = "برای انتخاب ویژگی باید به سطح ۳۰ برسی." if fa else "Reach level 30 to unlock passive traits."
    elif status == "coins":
        msg = f"برای تغییر ویژگی به {data['cost']} سکه نیاز داری." if fa else f"You need {data['cost']} coins to change traits."
    elif status == "same":
        msg = "این ویژگی از قبل فعال است." if fa else "That trait is already equipped."
    elif status == "cooldown":
        msg = "چند لحظه صبر کن." if fa else "Please wait a moment."
    else:
        msg = "ویژگی نامعتبر است." if fa else "Invalid trait."
    out = await living_trait_panel(ctx, "")
    out.alert = msg
    return out
