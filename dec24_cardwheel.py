"""Dec 24: the Kidō Card Wheel. Stake rare items for a 50/50 chance at a Hadō or Bakudō card.

Installed by dec12_patch.install() (last in its list). The panels are registered a moment after start-up, once every handler module has been
imported (same reason as dec18): the registry is filled by the handlers. Nothing in a core file is edited.

The rule (code `kcw`, a button inside the wheels menu `whl`; Shinigami and Visored only, the two races that cast Kidō)
  * Pick Hadō or Bakudō, then ONE kind of item from the bag and how many copies (1..MAX_STAKE).
  * Only Epic, Legendary and Mythic items of the kinds in STAKE_CATEGORIES can be staked. Unlike the Risk Wheel (dec18) Mythic items
    are allowed here: that is the point of this wheel. Gear (weapons, armour, accessories) and keys never are.
  * Each item is worth STAKE_POINTS[rarity] points; the points of the whole stake pick the card's number band (PRIZE_BANDS):
    1 Mythic is worth an Uncommon card (No. 20-39), 2 Mythic a Rare one, 5 Mythic an Epic one, 10 Mythic a Legendary one (No. 80-99).
  * WIN_P of the time the card is yours (a random number inside the band, of the branch you chose). Otherwise the stake is gone
    (an item sink). DAILY_CAP spins a day.
Every number is a knob below. Card level gates still apply when the card is used (data_kido.card_min_level).
"""
import asyncio
import logging
import random
import sys

log = logging.getLogger("senka.dec24")

# ---- knobs ----------------------------------------------------------------------------------------------------------------
WIN_P = 0.50                      # chance to win the card
MAX_STAKE = 10                    # copies of one item per spin
DAILY_CAP = 10                    # spins per day
STAKE_POINTS = {"Epic": 1, "Legendary": 3, "Mythic": 8}   # what one copy is worth, by colour
# kinds of item that can be staked (never gear or keys)
STAKE_CATEGORIES = ("material", "potion", "book", "charm", "egg", "relic", "cosmetic", "evolution")
# (points needed, lowest card number, highest card number); the first row that fits wins. Card colour follows the number (data_items):
# 1-19 Common, 20-39 Uncommon, 40-59 Rare, 60-79 Epic, 80-99 Legendary.
PRIZE_BANDS = ((80, 80, 99), (40, 60, 79), (16, 40, 59), (3, 20, 39), (0, 1, 19))
STAKE_STEPS = (1, 2, 3, 5, 10)    # the stake sizes offered as buttons (those above what the player holds or MAX_STAKE are left out)
PER_PAGE = 8
BRANCHES = ("had", "bak")
BRANCH_NAME = {"had": ("هادو", "Hadō"), "bak": ("باکودو", "Bakudō")}
_installed = False
_CARDS = None


def T(ctx, fa, en):
    return fa if ctx.lang == "fa" else en


# ---- pure helpers (tests call these) -----------------------------------------------------------------------------------------
def stakeable(it) -> bool:
    """Can this catalog item be staked?"""
    if not it or it.get("rarity") not in STAKE_POINTS or it.get("category") not in STAKE_CATEGORIES:
        return False
    if not it.get("special"):
        return True
    # The ten named Mythic rewards are intentionally special (not random drops), but
    # the Mythic wheel explicitly accepts them as high-value stakes.
    from data_mythic import MYTHIC_ITEM_IDS
    return it.get("_id") in MYTHIC_ITEM_IDS or it.get("item_id") in MYTHIC_ITEM_IDS


def stake_points(it, n: int) -> int:
    return STAKE_POINTS.get((it or {}).get("rarity"), 0) * max(0, int(n))


def prize_band(points: int) -> tuple:
    """(lowest, highest) card number a stake of this many points can win."""
    for need, lo, hi in PRIZE_BANDS:
        if points >= need:
            return lo, hi
    return PRIZE_BANDS[-1][1], PRIZE_BANDS[-1][2]


def card_index() -> dict:
    """{(branch, number): item id} of every Hadō / Bakudō card in the catalog."""
    global _CARDS
    if _CARDS is None:
        import data_items as I
        _CARDS = {}
        for x in I.ITEMS:
            e = x.get("effect") or {}
            if x.get("category") == "kido_card" and e.get("type") == "kido":
                _CARDS[(e["branch"], int(e["num"]))] = x["_id"]
    return _CARDS


def pick_card(branch: str, points: int, rng) -> str:
    """The card a winning stake of this many points pays: a random number inside its band, of this branch."""
    lo, hi = prize_band(points)
    cards = card_index()
    nums = [n for n in range(lo, hi + 1) if (branch, n) in cards]
    return cards[(branch, rng.choice(nums))] if nums else None


def spin_wins(rng) -> bool:
    return rng.random() < WIN_P


def offered_counts(have: int) -> list:
    top = min(int(have), MAX_STAKE)
    return sorted({n for n in STAKE_STEPS if n <= top} | ({top} if top >= 1 else set()))


def _stakeable_items(items: dict):
    """[(points per copy, item id, count)] of what the bag can stake, best first."""
    from data_items import ALL
    out = []
    for iid, q in items.items():
        it = ALL.get(iid)
        if q > 0 and stakeable(it):
            out.append((STAKE_POINTS[it["rarity"]], iid, int(q)))
    out.sort(key=lambda x: (-x[0], x[1]))
    return out


# ---- panels ------------------------------------------------------------------------------------------------------------------
def _title():
    from ui import SEP
    return f"⚔️ <b>𝖲𝖤𝖭𝖪𝖠</b> | <b>گردونه‌ها / Wheels</b>\n{SEP}\n"


def _can_cast(ch) -> bool:
    return (ch or {}).get("race") in ("shinigami", "visored")


async def wheel_home(ctx, arg):
    from data_items import iname
    from i18n import fnum
    from service_economy import inv_get
    from service_player import get_char
    from ui import Out, nav, pager
    L = ctx.lang
    back = nav(ctx, ("whl", ""))
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"), [back])
    if not _can_cast(ch):
        return Out(_title() + T(ctx, "کیدو فقط برای شینیگامی و ویزورد است؛ این گردونه برای نژاد شما نیست.",
                                           "Kidō is for Shinigami and Visored only; this wheel is not for your race."), [back])
    br, _, rest = str(arg or "").partition(":")
    if br not in BRANCHES:
        pts = "\n".join(
            f"• {fnum(need, L)}+ → {fnum(lo, L)}-{fnum(hi, L)}" for need, lo, hi in PRIZE_BANDS[:-1])
        text = T(
            ctx,
            f"🃏 <b>گردونه‌ی کارت کیدو</b>\nآیتم‌های کمیاب (حماسی، افسانه‌ای، اسطوره‌ای) را گرو بگذار؛ با شانس {round(WIN_P * 100)}٪ یک کارت هادو یا باکودو برمی‌داری، وگرنه گرو سوخته است.\n"
            f"امتیاز هر عدد: حماسی {STAKE_POINTS['Epic']}، افسانه‌ای {STAKE_POINTS['Legendary']}، اسطوره‌ای {STAKE_POINTS['Mythic']}. امتیاز کل گرو، شمارهٔ کارت را مشخص می‌کند:\n{pts}\n"
            f"(کمتر از این‌ها کارت یک تا {fnum(PRIZE_BANDS[-1][2], L)}). حداکثر {fnum(MAX_STAKE, L)} عدد در هر چرخش، {fnum(DAILY_CAP, L)} چرخش در روز.\n\nکدام شاخه؟",
            f"🃏 <b>Kidō Card Wheel</b>\nStake rare items (Epic, Legendary, Mythic): {round(WIN_P * 100)}% you win a Hadō or Bakudō card, otherwise the stake is gone.\n"
            f"Points per copy: Epic {STAKE_POINTS['Epic']}, Legendary {STAKE_POINTS['Legendary']}, Mythic {STAKE_POINTS['Mythic']}. The points of the whole stake set the card number:\n{pts}\n"
            f"(less than that: a card from 1 to {PRIZE_BANDS[-1][2]}). Up to {MAX_STAKE} copies per spin, {DAILY_CAP} spins a day.\n\nWhich branch?")
        rows = [[(f"📜 {BRANCH_NAME['had'][0 if L == 'fa' else 1]}", "kcw", "had:0"), (f"🛡 {BRANCH_NAME['bak'][0 if L == 'fa' else 1]}", "kcw", "bak:0")], back]
        return Out(_title() + text, rows)
    lst = _stakeable_items((await inv_get(ctx.uid))["items"])
    pages = max(1, -(-len(lst) // PER_PAGE))
    page = min(int(rest), pages - 1) if rest.isdigit() else 0
    text = T(ctx, f"🃏 {BRANCH_NAME[br][0]} — کدام آیتم را گرو می‌گذاری؟", f"🃏 {BRANCH_NAME[br][1]} — which item do you stake?")
    rows = []
    if not lst:
        text += "\n\n" + T(ctx, "آیتم مناسبی در کوله‌ات نیست (حماسی به بالا).", "You have no suitable item in your bag (Epic or better).")
    for pts, iid, q in lst[page * PER_PAGE:(page + 1) * PER_PAGE]:
        rows.append([(f"{iname(iid, L)} ×{fnum(q, L)} ({fnum(pts, L)})", "kcp", f"{br}:{iid}")])
    if pages > 1:
        nav_row = []
        if page > 0:
            nav_row.append(("◀️", "kcw", f"{br}:{page - 1}"))
        nav_row.append((f"{page + 1}/{pages}", "kcw", f"{br}:{page}"))
        if page < pages - 1:
            nav_row.append(("▶️", "kcw", f"{br}:{page + 1}"))
        rows.append(nav_row)
    rows.append(nav(ctx, ("kcw", "")))
    return Out(_title() + text, rows)


async def wheel_pick(ctx, arg):
    from data_items import ALL, iname
    from i18n import fnum
    from service_economy import inv_get
    from ui import Out, nav
    L = ctx.lang
    br, _, iid = str(arg or "").partition(":")
    it = ALL.get(iid)
    have = int((await inv_get(ctx.uid))["items"].get(iid, 0)) if br in BRANCHES else 0
    if br not in BRANCHES or not stakeable(it) or have <= 0:
        return await wheel_home(ctx, "")
    rows = []
    for n in offered_counts(have):
        lo, hi = prize_band(stake_points(it, n))
        rows.append([(T(ctx, f"{fnum(n, L)} عدد → کارت {fnum(lo, L)}-{fnum(hi, L)}", f"{n} → card {lo}-{hi}"), "kcg", f"{br}:{iid}:{n}")])
    rows.append(nav(ctx, ("kcw", f"{br}:0")))
    text = T(ctx, f"🃏 {BRANCH_NAME[br][0]}: {iname(iid, L)} — داری: {fnum(have, L)}\nچند عدد گرو می‌گذاری؟ (شانس برد {round(WIN_P * 100)}٪)",
             f"🃏 {BRANCH_NAME[br][1]}: {iname(iid, L)} — you have {have}\nHow many do you stake? ({round(WIN_P * 100)}% to win)")
    return Out(_title() + text, rows)


async def wheel_go(ctx, arg):
    from data_items import ALL, iname
    from data_world import day_id
    from database import bump_counter, try_cooldown
    from i18n import fnum
    from service_economy import inv_add, inv_remove
    from service_player import get_char
    from ui import Out, nav
    L = ctx.lang
    br, _, rest = str(arg or "").partition(":")
    iid, _, n = rest.partition(":")
    it = ALL.get(iid)
    try:
        n = int(n)
    except ValueError:
        n = 0
    if br not in BRANCHES or not stakeable(it) or not (1 <= n <= MAX_STAKE):
        return Out(alert=T(ctx, "این آیتم قابل گرو گذاشتن نیست.", "This item cannot be staked."))
    if not _can_cast(await get_char(ctx.uid)):
        return Out(alert=T(ctx, "کیدو فقط برای شینیگامی و ویزورد است.", "Kidō is for Shinigami and Visored only."))
    if await try_cooldown(f"kcw:{ctx.uid}", 2):
        return Out(alert=T(ctx, "⏳ یک لحظه صبر کن.", "⏳ One moment."))
    if not await bump_counter(f"kcw:{ctx.uid}:{day_id()}", 1, DAILY_CAP):
        return Out(alert=T(ctx, "سقف چرخش امروز پر است.", "Today's spin limit is reached."))
    rng = random.Random()
    card = pick_card(br, stake_points(it, n), rng)
    if not card:
        return Out(alert=T(ctx, "کارتی برای این گرو پیدا نشد.", "No card found for this stake."))   # nothing was taken
    if not await inv_remove(ctx.uid, iid, n):
        return Out(alert=T(ctx, "به اندازهٔ کافی از این آیتم نداری.", "You do not have enough of this item."))
    if spin_wins(rng):
        await inv_add(ctx.uid, card, 1, force=True)
        text = T(ctx, f"🃏 <b>برنده شدی!</b>\n{iname(card, L)} به کوله‌ات اضافه شد. (گرو: {iname(iid, L)} ×{fnum(n, L)})",
                 f"🃏 <b>You won!</b>\n{iname(card, L)} was added to your bag. (stake: {iname(iid, L)} ×{n})")
    else:
        text = T(ctx, f"🃏 <b>باختی.</b>\n{iname(iid, L)} ×{fnum(n, L)} از دست رفت.", f"🃏 <b>You lost.</b>\n{iname(iid, L)} ×{n} is gone.")
    rows = [[(T(ctx, "🃏 دوباره", "🃏 Again"), "kcw", f"{br}:0")], nav(ctx, ("whl", ""))]
    return Out(text, rows)


# ---- install -----------------------------------------------------------------------------------------------------------------
async def _late_install():
    try:
        for _ in range(240):
            if all(m in sys.modules for m in ("scheduler", "handlers_wheel")):
                break
            await asyncio.sleep(0.5)
        await asyncio.sleep(1.0)
        import ui
        from dec18_patch import _wrap_rows
        reg = ui.REGISTRY
        reg["kcw"], reg["kcp"], reg["kcg"] = wheel_home, wheel_pick, wheel_go
        if "whl" in reg:
            reg["whl"] = _wrap_rows(reg["whl"], "🃏 گردونه‌ی کارت کیدو", "🃏 Kidō Card Wheel", "kcw")
        log.info("dec24 card wheel installed")
    except Exception:
        log.exception("dec24 card wheel failed; the wheel is off")


def install() -> bool:
    global _installed
    if _installed:
        return False
    try:
        asyncio.get_running_loop().create_task(_late_install())
    except RuntimeError:
        log.warning("dec24: no running loop; card wheel not installed")
    _installed = True
    log.info("dec24 card wheel hooks installed")
    return True
