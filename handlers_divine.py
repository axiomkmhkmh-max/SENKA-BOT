"""Divine forge panel and bilingual item requirements."""
from data_divine import CATEGORIES as ITEM_CATEGORIES, DIVINE_BY_CATEGORY
CATEGORIES = ITEM_CATEGORIES + (("weapon", "زانپاکتوهای الهی", "Divine Zanpakutō"),)
from fmt import nm
from i18n import esc, fnum
from service_divine import forge, forge_status, requirements
from ui import SEP, Out, action, nav

def _t(ctx, fa, en):
    return fa if ctx.lang == "fa" else en

@action("dvn")
async def divine_panel(ctx, arg):
    if not arg:
        rows = []
        for cat, fa, en in CATEGORIES:
            rows.append([(_t(ctx, fa, en), "dvn", "cat:" + cat)])
        rows.append(nav(ctx, ("skm", "")))
        return Out("<b>👑 " + _t(ctx, "کارگاه ساخت الهی", "Divine Forge") + "</b>\n" + SEP + "\n" +
                   _t(ctx, "۲۸۰ آیتم الهی در ۱۴ خانواده؛ هیچ‌کدام از دراپ تصادفی به دست نمی‌آیند.", 
                      "280 Divine items across 14 families; none can be obtained from random drops."), rows)
    parts = (arg or "").split(":")
    if len(parts) != 2 or parts[0] != "cat":
        return Out(alert=_t(ctx, "دسته نامعتبر است.", "Invalid category."))
    cat = parts[1]
    items = DIVINE_BY_CATEGORY.get(cat)
    if not items:
        return Out(alert=_t(ctx, "این دسته پیدا نشد.", "Category not found."))
    lines = ["<b>👑 " + next((fa if ctx.lang == "fa" else en for c, fa, en in CATEGORIES if c == cat), cat) + "</b>", SEP]
    rows = []
    for item in items:
        st = await forge_status(ctx.uid, item["_id"])
        req = requirements(item)
        owned = bool(st and st["owned"])
        name = item["name_fa" if ctx.lang == "fa" else "name_en"]
        power = item["divine_power"]["name_fa" if ctx.lang == "fa" else "name_en"]
        lines.append(("✅ " if owned else "▫️ ") + f"<b>{esc(name)}</b>\n{esc(item['desc_fa' if ctx.lang == 'fa' else 'desc_en'])}\n"
                     + _t(ctx, f"قدرت اختصاصی: {power} · لول {req['level']} · {fnum(req['wins'], ctx.lang)} پیروزی · {fnum(req['coins'], ctx.lang)} سکه",
                          f"Unique power: {power} · Lv.{req['level']} · {req['wins']} wins · {req['coins']} coins"))
        if not owned:
            rows.append([(f"⚒ {name}", "dvc", item["_id"])])
    rows.append(nav(ctx, ("dvn", "")))
    return Out("\n\n".join(lines), rows)

@action("dvc")
async def divine_craft(ctx, arg):
    status, data = await forge(ctx.uid, arg)
    if status == "ok":
        out = await divine_panel(ctx, "")
        out.alert = _t(ctx, "آیتم الهی ساخته شد و به کیفت اضافه شد.", "Divine item forged and added to your inventory.")
        return out
    messages = {
        "bad": _t(ctx, "درخواست نامعتبر است.", "Invalid request."),
        "owned": _t(ctx, "این آیتم را از قبل داری.", "You already own this item."),
        "level": _t(ctx, f"برای ساخت به لول {data} نیاز داری.", f"Requires level {data}."),
        "wins": _t(ctx, f"برای ساخت به {data} پیروزی نیاز داری.", f"Requires {data} victories."),
        "coins": _t(ctx, f"سکه‌ی کافی نداری؛ هزینه {data} است.", f"Not enough coins; cost is {data}."),
        "materials": _t(ctx, "مواد اسطوره‌ای موردنیاز را کامل جمع نکرده‌ای.", "You do not have all required Mythic materials."),
        "cooldown": _t(ctx, f"ساخت بعدی تا {data} ثانیه دیگر ممکن نیست.", f"Next forge is available in {data} seconds."),
    }
    return Out(alert=messages.get(status, _t(ctx, "ساخت انجام نشد.", "Forge failed.")))
