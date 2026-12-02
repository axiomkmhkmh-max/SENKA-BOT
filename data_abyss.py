"""Abyss Raid (رید ورطه): a huge boss (100-200 million HP) you can beat alone over a day or two, or in a group in a few hours.
Also: the Hadō Awakening quest (بیداری هادو), the raid's new items and the big stat-point drops.
Pure data and rules, no database, so the service, the panel and the tests all read the same numbers.

How it plays
  * Anyone at the tier's level can open a raid: SOLO (only you) or OPEN (others join from the list, up to RB_MAX_PARTY).
  * Strikes are limited by charges, not by a timer you must watch: a charge comes back every few minutes and up to a few are stored,
    so a casual player hits in bursts and a diligent one keeps chipping away. A raid lasts RB_HOURS, then it is gone.
  * ⚔️ Strike = your Power. 🔮 Hadō = your Kidō and the best Hadō you know (rarer charges, hits harder). Late in the fight the boss
    shrugs off blades (phase 2 / 3) and Hadō cuts through, so a Kidō build matters at the end.
  * When it falls everyone who really took part is paid by damage share: XP (a share of a level), coins, Essences (permanent stat
    points: Kidō / Hohō / Hakuda), rare raid items, and the quest items of the Hadō Awakening.
Hadō Awakening: for Hadō 90 / 96 / 99. Step 1: a rare item from a raid. Step 2: a rarer one from a harder raid. Step 3: deal tens of
millions of damage with THAT Hadō inside raids. Then the spell is awakened for good: it hits much harder everywhere."""
import random

# ---- the three raids --------------------------------------------------------------------------------------------------
TIERS = {
    1: {"icon": "🕳️", "fa": "نگهبان ورطه", "en": "Abyssal Warden", "hp": 100_000_000, "min_level": 100, "xp_levels": 0.8, "coin_k": 1.0,
        "line_fa": "سنگین‌ترین هالویی که تا حالا از ورطه بیرون آمده؛ تنش مثل دیوار است.",
        "line_en": "The heaviest Hollow ever to crawl out of the Abyss; its body is a wall."},
    2: {"icon": "👁️", "fa": "فرمانروای منوس", "en": "Menos Sovereign", "hp": 150_000_000, "min_level": 200, "xp_levels": 1.3, "coin_k": 2.0,
        "line_fa": "هزاران منوس در او یکی شده‌اند؛ هر زخمش را از دیگری قرض می‌گیرد.",
        "line_en": "A thousand Menos fused into one; every wound is borrowed from another."},
    3: {"icon": "🌑", "fa": "سایه‌ی شاه ارواح", "en": "Shadow of the Soul King", "hp": 200_000_000, "min_level": 300, "xp_levels": 2.0, "coin_k": 4.0,
        "line_fa": "چیزی که شاه ارواح پشت سر می‌گذارد؛ ایستادن جلویش یعنی ایستادن جلوی خود جهان.",
        "line_en": "What the Soul King leaves behind; to stand before it is to stand before the world itself."},
}
RB_HOURS = 72          # how long a raid stays open
RB_MAX_PARTY = 20
RB_DAILY_ENTRIES = 2   # raids a player may OPEN (joining is free) per Tehran day

STRIKE = {"sec": 600, "cap": 6}   # a normal strike charge every 10 min, up to 6 stored
HADO = {"sec": 3600, "cap": 3}    # a Hadō charge every hour, up to 3 stored


def phase(frac: float) -> int:
    return 1 if frac > 0.66 else (2 if frac > 0.33 else 3)


PHASE_NOTE = {
    2: ("⚠️ مرحله‌ی ۲: پوستش سخت شد؛ شمشیر ۱۵٪ کم می‌زند و هادو ۱۰٪ بیشتر.",
        "⚠️ Phase 2: its hide hardens; blades do 15% less and Hadō 10% more."),
    3: ("🔥 مرحله‌ی ۳ (خشم): شمشیر ۳۰٪ کم می‌زند و هادو ۲۵٪ بیشتر!",
        "🔥 Phase 3 (rage): blades do 30% less and Hadō 25% more!"),
}
PHASE_MULT = {  # (blade, hado)
    1: (1.0, 1.0), 2: (0.85, 1.10), 3: (0.70, 1.25),
}


def strike_damage(power: int, k: float, stance: float, frac: float, rng=random) -> int:
    return max(1, int(power * k * stance * PHASE_MULT[phase(frac)][0] * rng.uniform(0.85, 1.15)))


def hado_damage(kido_soft: float, level: int, n: int, hado_k: float, frac: float, awake_mult: float = 1.0, rng=random) -> int:
    from data_kido import hado_factor, hado_params
    base = kido_soft * 3.3 + level * 3.5
    return max(1, int(base * hado_factor(n) * hado_params(n)["mult"] * hado_k * awake_mult * PHASE_MULT[phase(frac)][1] * rng.uniform(0.9, 1.1)))


def charges(member: dict, now: float, kind: str) -> tuple:
    """(stored charges now, seconds until the next one). member = {"t": last update, "c": stored, "ht": ..., "hc": ...}."""
    cfg = STRIKE if kind == "strike" else HADO
    tk, ck = ("t", "c") if kind == "strike" else ("ht", "hc")
    last = float(member.get(tk) or now)
    have = member.get(ck)
    have = cfg["cap"] if have is None else int(have)
    if have >= cfg["cap"]:
        return cfg["cap"], 0
    gained = int((now - last) // cfg["sec"])
    have = min(cfg["cap"], have + gained)
    if have >= cfg["cap"]:
        return cfg["cap"], 0
    return have, int(cfg["sec"] - ((now - last) - gained * cfg["sec"]))


def after_use(member: dict, now: float, kind: str) -> dict:
    """The member fields after spending one charge (the timer keeps its leftover, so a half-way charge is not lost)."""
    cfg = STRIKE if kind == "strike" else HADO
    tk, ck = ("t", "c") if kind == "strike" else ("ht", "hc")
    have, _ = charges(member, now, kind)
    full_before = have >= cfg["cap"]
    last = float(member.get(tk) or now)
    gained = int((now - last) // cfg["sec"]) if not full_before else 0
    new_t = now if full_before else last + gained * cfg["sec"]
    return {tk: new_t, ck: have - 1}


# ---- items: ten new Mythic raid items (they never enter a random drop) -----------------------------------------------------
def _r(iid, en, fa, d_en, d_fa, level_req, price, kind, v):
    return {"_id": iid, "item_id": iid, "category": "relic", "subtype": "relic", "name_en": en, "name_fa": fa, "desc_en": d_en, "desc_fa": d_fa,
            "rarity": "Mythic", "stats": {}, "effect": {"type": "relic", "kind": kind, "loc": None, "v": v}, "slot": None, "level_req": level_req,
            "base_price": price, "sell_price": int(price * 0.4), "tradeable": False, "stack_max": 99, "special": True}


_QD = {"fa": "آیتم کوئست بیداری هادو؛ در پنل رید «بیداری» تقدیمش کن. ", "en": "A Hadō Awakening quest item; offer it in the raid panel under “Awakening”. "}
RAID_ITEMS = [
    # quest items of the Hadō Awakening (a tiny XP bonus if attuned, but they are meant to be offered)
    _r("it_ab01", "Coffin Nail of the Abyss", "میخ تابوت ورطه", _QD["en"] + "Hadō 90.", _QD["fa"] + "هادو ۹۰.", 150, 40000, "xp", 0.01),
    _r("it_ab02", "Black Lacquer Seal", "مهر لاک سیاه", _QD["en"] + "Hadō 90.", _QD["fa"] + "هادو ۹۰.", 200, 60000, "xp", 0.01),
    _r("it_ab03", "Pillar Ember", "اخگر ستون", _QD["en"] + "Hadō 96.", _QD["fa"] + "هادو ۹۶.", 250, 50000, "xp", 0.01),
    _r("it_ab04", "Heart of the Red Flame", "قلب شعله‌ی سرخ", _QD["en"] + "Hadō 96.", _QD["fa"] + "هادو ۹۶.", 300, 80000, "xp", 0.01),
    _r("it_ab05", "Seal Shard of the Abyss", "پاره‌ی مهر ورطه", _QD["en"] + "Hadō 99.", _QD["fa"] + "هادو ۹۹.", 300, 70000, "xp", 0.01),
    _r("it_ab06", "Heart of the Black Flame", "قلب شعله‌ی سیاه", _QD["en"] + "Hadō 99.", _QD["fa"] + "هادو ۹۹.", 400, 120000, "xp", 0.01),
    # the big ones: very high level requirements
    _r("it_ab11", "Abyssal Warden's Sigil", "مهر نگهبان ورطه",
       "Pressed out of the Warden's chest. An old power that answers when attuned: a great boost to damage. Needs level 300.",
       "از سینه‌ی نگهبان بیرون کشیده شده. قدرتی کهن که با هم‌سازی بیدار می‌شود: افزایش بزرگ آسیب. لول ۳۰۰ لازم است.", 300, 90000, "dmg", 0.08),
    _r("it_ab12", "Menos Sovereign's Crown Shard", "تکه‌تاج فرمانروای منوس",
       "A shard of the crown a thousand Menos wore together. Attuned, it is a huge boost to damage. Needs level 450.",
       "تکه‌ای از تاجی که هزار منوس با هم بر سر داشتند. هم‌سازی‌اش افزایش بسیار بزرگ آسیب می‌دهد. لول ۴۵۰ لازم است.", 450, 150000, "dmg", 0.11),
    _r("it_ab13", "Mantle of the Soul King's Shadow", "ردای سایه‌ی شاه ارواح",
       "Cut from the shadow itself, and it stays dark in daylight. Attuned, the strongest damage boost in the game. Needs level 600.",
       "از خودِ سایه بریده شده و در روز هم تاریک می‌ماند. هم‌سازی‌اش قوی‌ترین افزایش آسیب بازی است. لول ۶۰۰ لازم است.", 600, 300000, "dmg", 0.14),
    _r("it_ab14", "Ledger of the Void", "دفتر خلأ",
       "Every soul the shadow swallowed, counted. Attuned, you learn far faster. Needs level 500.",
       "شمارش هر روحی که سایه بلعیده. هم‌سازی‌اش یادگیری را بسیار سریع می‌کند. لول ۵۰۰ لازم است.", 500, 200000, "xp", 0.22),
]
RAID_ITEM_IDS = [x["_id"] for x in RAID_ITEMS]
# big drops, per tier: (item, chance for the top damage dealer; everyone else gets a third of it)
BIG_DROPS = {1: [("it_ab11", 0.10)], 2: [("it_ab12", 0.08)], 3: [("it_ab13", 0.06), ("it_ab14", 0.06)]}


# ---- Essences: permanent stat points ---------------------------------------------------------------------------------------
ESSENCE_STATS = ("kido", "hoho", "hakuda")
ESSENCE_NAME = {"kido": ("هادو (کیدو)", "Hadō (Kidō)"), "hoho": ("هوهو", "Hohō"), "hakuda": ("هاکودا", "Hakuda")}
ESSENCE_RANGE = {1: (4, 8), 2: (8, 14), 3: (14, 22)}          # a guaranteed Essence for everyone who took part
GRAND_CHANCE = {1: 0.04, 2: 0.08, 3: 0.15}                    # the jackpot: one Grand Essence ...
GRAND = {"kido": 40, "hoho": 50, "hakuda": 40}                # ... +40 Hadō, +50 Hohō or +40 Hakuda, for good


def roll_essence(tier: int, rng=random) -> tuple:
    """(stat, points, grand) for one participant."""
    if rng.random() < GRAND_CHANCE[tier]:
        stat = rng.choice(ESSENCE_STATS)
        return stat, GRAND[stat], True
    lo, hi = ESSENCE_RANGE[tier]
    return rng.choice(ESSENCE_STATS), rng.randint(lo, hi), False


# ---- the Hadō Awakening quest -------------------------------------------------------------------------------------------------
# number -> items for step 1 and step 2, the lowest raid tier each item drops from, damage to deal with that Hadō in raids, and the
# awakened spell's damage factor (used by the fight engine everywhere, and by the raid).
AWAKEN = {
    90: {"fa": "کوروهیتسوگی", "en": "Kurohitsugi", "items": ("it_ab01", "it_ab02"), "tier": (1, 2), "dmg": 20_000_000, "mult": 1.35},
    96: {"fa": "ایتّو کاسو", "en": "Ittō Kasō", "items": ("it_ab03", "it_ab04"), "tier": (2, 3), "dmg": 35_000_000, "mult": 1.45},
    99: {"fa": "هادوی ۹۹", "en": "Hadō 99", "items": ("it_ab05", "it_ab06"), "tier": (2, 3), "dmg": 50_000_000, "mult": 1.60},
}
QUEST_DROP = {1: 0.10, 2: 0.18, 3: 0.30}   # chance per kill for a member on that step (the top damage dealer gets x1.5)
AWAKEN_MULT_DEFAULT = 1.35


def awake_mult(awakened, n: int) -> float:
    return AWAKEN.get(int(n), {}).get("mult", AWAKEN_MULT_DEFAULT) if int(n) in {int(x) for x in (awakened or [])} else 1.0


def drop_chance(tier: int, stage: int, top: bool) -> float:
    return min(0.95, QUEST_DROP[tier] * (1.5 if top else 1.0))


def quest_item_for(n: int, stage: int, tier: int):
    """The item a member on this step can find in a raid of this tier (None: the step is not an item step or the tier is too low)."""
    q = AWAKEN.get(int(n))
    if not q or stage not in (1, 2):
        return None
    return q["items"][stage - 1] if tier >= q["tier"][stage - 1] else None


# ---- who is paid and how much -----------------------------------------------------------------------------------------------
def paid_weight(share: float) -> float:
    """0 when the member did almost nothing; 0.5 for a small share; 1.0 from a quarter of the party's damage up (a solo player is 1.0)."""
    if share <= 0:
        return 0.0
    return min(1.0, 0.5 + 0.5 * min(1.0, share * 4))


def reward(tier: int, level: int, xp_next: int, weight: float) -> tuple:
    t = TIERS[tier]
    return int(t["xp_levels"] * xp_next * weight), int((5000 + 80 * max(1, level)) * t["coin_k"] * weight)
