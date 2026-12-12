"""Season trophies made visible. Until now a trophy was only a number saved on the character (`trophies`), so players saw nothing
in the bag and thought the prizes were decoration. This module adds:
  * a 🏆 page (action `tro`) that lists the three trophies, the place won, the power it gives, and what it does;
  * the owned trophies as the first rows of the bag (page 1, all / gear filters), each one opens its page;
  * a winner message that tells the truth: the power is always on by itself, nothing has to be worn or equipped.
Imported by handlers_skins, after trophy_patch."""
import logging
import sys

import trophy_patch as TP
from i18n import fnum
from service_player import get_char
from ui import REGISTRY, SEP, Out, action, nav

ORDER = ("battle", "duel", "rich")
LOG = logging.getLogger("senka.trophy")


def _held(ch) -> dict:
    """{category: place} of the trophies this character really owns (bad or unknown values are ignored)."""
    out = {}
    for cat, place in ((ch or {}).get("trophies") or {}).items():
        try:
            p = int(place)
        except (TypeError, ValueError):
            continue
        if cat in TP.TROPHY and p in TP.SCALE:
            out[cat] = p
    return out


def _name(cat, lang) -> str:
    return TP.TROPHY[cat]["fa" if lang == "fa" else "en"]


def _power(place, lang) -> str:
    pct = int(round(TP.SCALE[int(place)] * 100))
    return f"{fnum(pct, lang)}٪ قدرت" if lang == "fa" else f"{pct}% power"


def _title(ctx) -> str:
    return f"⚔️ <b>𝖲𝖤𝖭𝖪𝖠</b> | <b>{'جایزه‌های فصل' if ctx.lang == 'fa' else 'Season trophies'}</b>\n{SEP}\n"


@action("tro")
async def trophies_page(ctx, arg):
    L = ctx.lang
    fa = L == "fa"
    held = _held(await get_char(ctx.uid))
    cat = (arg or "").strip()
    if cat in held:  # one trophy: what it gives, in plain numbers
        place = held[cat]
        t = TP.TROPHY[cat]
        if fa:
            body = (f"{t['icon']} <b>{_name(cat, L)}</b>\n{TP.MEDAL[place]} {TP.PLAY_FA[place]} {TP.CAT_FA[cat]} · {_power(place, L)}\n\n"
                    f"✅ <b>همیشه فعاله</b>؛ لازم نیست چیزی بپوشی یا تجهیز کنی (آرتیفکت هم لازم نیست). "
                    f"قدرتش خودکار توی شکار، دانجن، برج و دوئل‌ها اعمال می‌شه (به‌جز تورنمنت‌هایی که همه کیت یکسان دارن).\n\n"
                    f"{TP.describe(cat, place, 'fa')}\n\n"
                    "هر فصل بهترین جایگاهت نگه داشته می‌شه؛ جایگاه بهتر یعنی قدرت بیشتر.")
        else:
            body = (f"{t['icon']} <b>{_name(cat, L)}</b>\n{TP.MEDAL[place]} #{place} {TP.CAT_EN[cat]} · {_power(place, L)}\n\n"
                    "✅ <b>Always on</b>: nothing to wear or equip (no artifact needed either). It is applied automatically in hunts, "
                    "dungeons, the tower and duels (except tournaments where everyone gets the same kit).\n\n"
                    f"{TP.describe(cat, place, 'en')}\n\nYour best place each season is kept; a better place means more power.")
        return Out(_title(ctx) + body, [nav(ctx, ("tro", ""))])
    lines, rows = [], []
    for c in ORDER:
        t = TP.TROPHY[c]
        if c in held:
            lines.append(f"{t['icon']} <b>{_name(c, L)}</b> — {TP.MEDAL[held[c]]} {_power(held[c], L)} ✅")
            rows.append([(f"{t['icon']} {_name(c, L)} {TP.MEDAL[held[c]]}", "tro", c)])
        else:
            lines.append(f"🔒 {_name(c, L)} — " + (f"فقط برای ۳ نفر اول {TP.CAT_FA[c]}" if fa else f"top 3 of {TP.CAT_EN[c]} only"))
    if held:
        intro = ("🏆 جایزه‌های دائمی تو. روی هرکدوم بزن تا اثرش رو ببینی. همه همیشه فعالن و لازم نیست چیزی تجهیز کنی."
                 if fa else "🏆 Your permanent trophies. Tap one to see what it does. They are always on; nothing to equip.")
    else:
        intro = ("🏆 هنوز جایزه‌ی فصل نداری. نفرات اول تا سوم رنک نبرد، رنکینگ دوئل و پولدارترین‌ها هر فصل یه یادگار دائمی می‌گیرن."
                 if fa else "🏆 No season trophy yet. The top 3 of Battle Rank, Duels and Richest earn a permanent relic each season.")
    rows.append(nav(ctx, ("bag", "0")))
    return Out(_title(ctx) + intro + "\n\n" + "\n".join(lines), rows)


def winner_dm(cat, place, season, lang):
    """The private message to a winner. Same numbers as before; it now says the power needs nothing to be worn, and where to look."""
    t = TP.TROPHY[cat]
    place = int(place)
    if lang == "fa":
        return (f"🏆 <b>تبریک! تو {TP.MEDAL[place]} {TP.PLAY_FA[place]} {TP.CAT_FA[cat]} فصل {fnum(season, 'fa')} شدی!</b>\n\n"
                f"{t['icon']} «{t['fa']}» برای همیشه مال توست.\n"
                "این یه آیتم داخل کیف نیست؛ قدرتش <b>خودکار و همیشه فعاله</b> توی همه‌ی مبارزه‌هات (نیازی به پوشیدن یا آرتیفکت نداره):\n"
                f"{TP.describe(cat, place, 'fa')}\n\n"
                "👀 برای دیدنش: 🎒 کیف ← 🏆 جایزه‌های فصل\n"
                "هر فصل بهترین جایگاهت نگه داشته می‌شه؛ اگه جایگاه بهتری بگیری، قدرتش بیشتر می‌شه.")
    return (f"🏆 <b>Congratulations! You placed {TP.MEDAL[place]} #{place} in {TP.CAT_EN[cat]} for season {season}!</b>\n\n"
            f"{t['icon']} {t['en']} is yours forever.\n"
            "It is not a bag item: its power is <b>always on, automatically</b>, in all your fights (nothing to wear, no artifact needed):\n"
            f"{TP.describe(cat, place, 'en')}\n\n"
            "👀 To see it: 🎒 Bag → 🏆 Season trophies\n"
            "Your best place each season is kept; a better place makes it stronger.")


async def _decorate_bag(ctx, arg, out):
    """Put the owned trophies on top of the bag's first page (plain list and the gear filter; not under a rarity filter)."""
    parts = (arg or "0").split(":")
    page = parts[0] or "0"
    flt = parts[1] if len(parts) > 1 and parts[1] else "a"
    rar = parts[3] if len(parts) > 3 else ""
    if out is None or not out.rows or page != "0" or flt not in ("a", "e") or rar:
        return
    held = _held(await get_char(ctx.uid))
    if not held:
        return
    rows = [[(f"{TP.TROPHY[c]['icon']} {_name(c, ctx.lang)} {TP.MEDAL[held[c]]}", "tro", c)] for c in ORDER if c in held]
    out.rows[0:0] = rows
    out.text += "\n\n" + ("🏆 جایزه‌های فصلت بالای لیسته؛ همیشه فعالن و نیازی به تجهیز ندارن." if ctx.lang == "fa"
                          else "🏆 Your season trophies are at the top; always on, nothing to equip.")


def _patch_bag():
    try:
        import handlers_items as HI
    except Exception:
        LOG.exception("trophy_ui: bag not patched (handlers_items missing)")
        return
    old = HI.bag
    if getattr(old, "_trophy_ui", False):
        return

    async def bag(ctx, arg):
        out = await old(ctx, arg)
        try:
            await _decorate_bag(ctx, arg, out)
        except Exception:  # the bag must always open, whatever happens to the trophy rows
            LOG.exception("trophy rows in the bag failed")
        return out
    bag._trophy_ui = True
    HI.bag = bag
    REGISTRY["bag"] = bag
    for _m in list(sys.modules.values()):  # modules that did `from handlers_items import bag`
        if getattr(_m, "bag", None) is old:
            _m.bag = bag


TP.winner_dm = winner_dm  # announce_trophies looks the function up at call time
_patch_bag()
