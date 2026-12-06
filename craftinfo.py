"""Crafting guidance (pure, no I/O): tells a player what a recipe makes, where it is used, which of the materials in the bag fit each
requirement, what will be spent and what is still missing. Used by the crafting screens in handlers_world."""
from data_crafting import MAT_GROUP, MAT_KINDS, RARITIES, _fits, plan_inputs
from data_races import DIFF_DROP, DIFF_FA, DUNGEONS

DIFF_EN = {"normal": "normal", "hard": "hard", "nightmare": "nightmare", "abyss": "abyss", "legendary": "legendary"}
GROUP_FA = {"reishi": "ماده‌ی ریشی", "spirit": "ماده‌ی روحی", "hard": "ماده‌ی سخت", "any": "هر ماده‌ای"}
GROUP_EN = {"reishi": "Reishi material", "spirit": "Spirit material", "hard": "Hardened material", "any": "Any material"}
GROUP_KINDS = {  # what each group is made of, for the guide
    "reishi": ("تکه‌ی ریشی و غبار ریشی", "reishi shards and dust"),
    "spirit": ("نخ، روبان و پارچه‌ی روحی", "spirit thread, ribbon and cloth"),
    "hard": ("سکی‌سکی، استخوان و ماسک هالو، نیش و سنگ‌معدن", "sekkiseki, hollow bone and mask, fangs and ore"),
    "any": ("هر ماده‌ای از هر گروه", "a material from any group"),
}


def _T(L, fa, en):
    return fa if L == "fa" else en


def _stars(t: int) -> str:
    return "★" * (int(t) + 1)


def group_name(g: str, L: str) -> str:
    return (GROUP_FA if L == "fa" else GROUP_EN).get(g, g)


def owned_fitting(req: dict, items: dict, catalog: dict) -> list:
    """[(item_id, qty)] the player owns that satisfy this one requirement, cheapest (the ones that would be spent first) first."""
    out = [(i, int(q)) for i, q in items.items() if q > 0 and i in catalog and _fits(catalog[i], req)]
    out.sort(key=lambda p: (RARITIES.index(catalog[p[0]]["rarity"]), catalog[p[0]]["base_price"], p[0]))
    return out


def have_count(req: dict, items: dict, catalog: dict) -> int:
    return sum(q for _i, q in owned_fitting(req, items, catalog))


def shortage(recipe: dict, items: dict, catalog: dict) -> list:
    """[(requirement, how many more are needed)] counted one requirement at a time. It can be optimistic when two requirements want the same
    items; plan_inputs is the real test (see is_ready)."""
    out = []
    for req in recipe["in"]:
        lack = int(req["n"]) - have_count(req, items, catalog)
        if lack > 0:
            out.append((req, lack))
    return out


def is_ready(recipe: dict, items: dict, catalog: dict) -> bool:
    return plan_inputs(recipe["in"], items, catalog) is not None


def what_it_is(recipe: dict, catalog: dict, L: str, nm=lambda i, L: i) -> list:
    """Plain-language lines: what the result is for and where it is used."""
    out_it = catalog[recipe["out"]]
    eff = out_it.get("effect") or {}
    lines = []
    if recipe["type"] == "key":
        d = DUNGEONS.get(recipe.get("dungeon"), {})
        diff = recipe.get("diff", "normal")
        dn = d.get("fa" if L == "fa" else "en", recipe.get("dungeon", "?"))
        dfn = DIFF_FA.get(diff, diff) if L == "fa" else DIFF_EN.get(diff, diff)
        mult = DIFF_DROP.get(diff, 1.0)
        lines.append(_T(L, f"🗝 <b>کلید دانجن:</b> ورود به «{dn}» در سختی «{dfn}».",
                        f"🗝 <b>Dungeon key:</b> lets you into “{dn}” on {dfn} difficulty."))
        lines.append(_T(L, f"🏰 دانجن از لول {d.get('level', '?')}، {d.get('stages', '?')} مرحله. جایزه‌ها در این سختی حدود ×{mult:g} است.",
                        f"🏰 The dungeon starts at level {d.get('level', '?')} and has {d.get('stages', '?')} stages. Rewards on this difficulty are about ×{mult:g}."))
        lines.append(_T(L, "ℹ️ کلید فقط برای سختی‌های بالاتر لازم است؛ هر ورود یک کلید مصرف می‌کند.",
                        "ℹ️ Keys are only needed for the higher difficulties; every entry uses up one key."))
    elif eff.get("type") == "buff":
        stat = {"def": ("دفاع", "defence"), "dmg": ("آسیب", "damage"), "crit": ("کریتیکال", "crit chance")}.get(eff.get("stat"), (eff.get("stat", "?"),) * 2)
        lines.append(_T(L, f"🧪 <b>معجون تقویتی:</b> {int(round(eff.get('pct', 0) * 100))}٪ {stat[0]} به مدت {eff.get('minutes', '?')} دقیقه.",
                        f"🧪 <b>Buff potion:</b> +{int(round(eff.get('pct', 0) * 100))}% {stat[1]} for {eff.get('minutes', '?')} minutes."))
        lines.append(_T(L, "ℹ️ قبل از نبرد یا دانجن سخت بنوش؛ اثرش با گذر زمان تمام می‌شود.", "ℹ️ Drink it before a hard fight or dungeon; it ends with time."))
    elif eff.get("type") == "reiatsu":
        lines.append(_T(L, f"🧪 <b>معجون ریاتسو:</b> {eff.get('pct', '?')}٪ ریاتسو برمی‌گرداند.", f"🧪 <b>Reiatsu potion:</b> restores {eff.get('pct', '?')}% reiatsu."))
        lines.append(_T(L, "ℹ️ وقتی ریاتسو برای تکنیک‌هایت کم آمد کمک می‌کند.", "ℹ️ Helps when you run short of reiatsu for your techniques."))
    lines.append(_T(L, "📦 ساخته‌شده به کوله‌ات می‌رود و از همان‌جا استفاده می‌شود.", "📦 What you craft goes to your bag and is used from there."))
    return lines


def material_lines(recipe: dict, items: dict, catalog: dict, L: str, nm=lambda i, L: i) -> list:
    """One block per requirement: what it asks for, what the player owns that fits, and a verdict."""
    out = []
    for req in recipe["in"]:
        need = int(req["n"])
        fit = owned_fitting(req, items, catalog)
        have = sum(q for _i, q in fit)
        t = int(req.get("t", 0))
        head = _T(L, f"{'✅' if have >= need else '▫️'} {group_name(req.get('g', 'any'), L)} ×{need}" + (f"، رده‌ی {_stars(t)} یا بالاتر" if t else ""),
                  f"{'✅' if have >= need else '▫️'} {group_name(req.get('g', 'any'), L)} ×{need}" + (f", rarity {_stars(t)} or higher" if t else ""))
        out.append(head + _T(L, f" — داری: {have}", f" — you have: {have}"))
        if fit:
            out.append("   " + _T(L, "از کوله‌ات: ", "In your bag: ") + "، ".join(f"{nm(i, L)} ×{q}" for i, q in fit[:4]) + ("…" if len(fit) > 4 else ""))
        else:
            out.append("   " + _T(L, "هیچ‌کدام در کوله‌ات نیست.", "None in your bag."))
    return out


def spend_lines(recipe: dict, items: dict, catalog: dict, L: str, nm=lambda i, L: i) -> list:
    plan = plan_inputs(recipe["in"], items, catalog)
    if plan is None:
        return []
    return [_T(L, "🧾 این‌ها مصرف می‌شوند (ارزان‌ترین‌ها اول): ", "🧾 These will be used up (cheapest first): ") + "، ".join(f"{nm(i, L)} ×{q}" for i, q in plan.items())]


def missing_lines(recipe: dict, items: dict, catalog: dict, L: str) -> list:
    out = []
    for req, lack in shortage(recipe, items, catalog):
        t = int(req.get("t", 0))
        out.append(_T(L, f"❗ {lack} عدد دیگر {group_name(req.get('g', 'any'), L)}" + (f" (رده‌ی {_stars(t)}+)" if t else "") + " لازم داری",
                      f"❗ {lack} more {group_name(req.get('g', 'any'), L)}" + (f" ({_stars(t)}+)" if t else "") + " needed"))
    if not out and not is_ready(recipe, items, catalog):
        out.append(_T(L, "❗ دو نیاز روی یک مواد می‌افتند؛ چند ماده‌ی دیگر لازم داری.", "❗ Two requirements want the same items; you need a few more materials."))
    return out


def summary_line(recipe: dict, catalog: dict, L: str, nm=lambda i, L: i) -> str:
    """The one line shown for a recipe in a list."""
    eff = (catalog[recipe["out"]].get("effect") or {})
    if recipe["type"] == "key":
        d = DUNGEONS.get(recipe.get("dungeon"), {})
        diff = recipe.get("diff", "normal")
        return _T(L, f"{d.get('fa', '?')} · {DIFF_FA.get(diff, diff)} · از لول {d.get('level', '?')}", f"{d.get('en', '?')} · {DIFF_EN.get(diff, diff)} · from level {d.get('level', '?')}")
    if eff.get("type") == "buff":
        return _T(L, f"+{int(round(eff.get('pct', 0) * 100))}٪ {({'def': 'دفاع', 'dmg': 'آسیب', 'crit': 'کریتیکال'}).get(eff.get('stat'), '?')} · {eff.get('minutes')} دقیقه",
                  f"+{int(round(eff.get('pct', 0) * 100))}% {eff.get('stat')} · {eff.get('minutes')} min")
    if eff.get("type") == "reiatsu":
        return _T(L, f"{eff.get('pct')}٪ ریاتسو", f"{eff.get('pct')}% reiatsu")
    return ""


def craftable_now(recipes: list, items: dict, catalog: dict) -> list:
    return [r for r in recipes if is_ready(r, items, catalog)]


def closest(recipes: list, items: dict, catalog: dict, limit: int = 3) -> list:
    """Recipes you cannot make yet, nearest first (fewest missing pieces in total)."""
    scored = []
    for r in recipes:
        if is_ready(r, items, catalog):
            continue
        lack = sum(l for _q, l in shortage(r, items, catalog)) or 1
        scored.append((lack, r["coins"], r["id"], r))
    scored.sort(key=lambda s: s[:3])
    return [s[3] for s in scored[:limit]]


def guide(L: str) -> list:
    """The materials guide: groups, what is in them, rarity, where they come from."""
    lines = [_T(L, "📖 <b>راهنمای مواد ساخت</b>", "📖 <b>Crafting materials guide</b>"), ""]
    for g in ("reishi", "spirit", "hard", "any"):
        fa, en = GROUP_KINDS[g]
        lines.append(f"• <b>{group_name(g, L)}</b> — " + _T(L, fa, en))
    lines += ["", _T(L, "⭐ هر نیاز یک رده‌ی کمینه دارد: «★★★ یا بالاتر» یعنی ماده‌ای از رده‌ی سوم یا بالاتر؛ مواد گران‌تر جای ارزان‌تر را می‌گیرند ولی برعکس نه.",
                      "⭐ Every requirement has a minimum rarity: “★★★ or higher” accepts that colour or better; a better material can stand in for a cheaper one, not the other way round."),
              _T(L, "🎒 مواد از شکار، دانجن، رویدادها و جایزه‌ها می‌ریزند؛ هرچه بالاتر برای رده‌ی بیشتر، شانس بهتر.",
                 "🎒 Materials drop from hunts, dungeons, events and rewards; harder content gives better colours."),
              _T(L, "🧾 هنگام ساخت، ارزان‌ترین موادِ مناسب مصرف می‌شود تا مواد خوبت هدر نرود.",
                 "🧾 When you craft, the cheapest fitting materials are used first, so your good ones are not wasted."),
              _T(L, "🗝 کلید دانجن برای سختی‌های بالاتر لازم است؛ معجون‌ها برای تقویت قبل از نبرد و بازیابی ریاتسو.",
                 "🗝 Dungeon keys unlock the higher difficulties; potions are for buffs before a fight and for restoring reiatsu.")]
    return lines


assert set(MAT_GROUP.values()) <= {"reishi", "spirit", "hard"} and MAT_KINDS
