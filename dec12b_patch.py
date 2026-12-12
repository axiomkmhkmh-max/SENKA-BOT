"""Dec 12, part 2: everything that was still open after dec12_patch.py. Like dec12_patch it lives in one small file of hooks, so the
big engine / service files stay as they are and every change can be tuned or switched off here. install() is called from
dec12_patch.install() (which main.py already calls before the handlers are imported).

What it does
  1. Revival is a CHANCE now. Every revival life built by service_combat.build_player carries a probability
     (artifact revives REVIVE_P_ARTIFACT, the true Hogyoku REVIVE_P_HOGYOKU); engine._check_end rolls it when the fighter would die.
     A failed roll uses that life up and the fighter dies. Fighters built any other way (wild foes, tournament kits) are unchanged.
  2. Gotei missions (service_player quests): XP and coins grow with the player's level (quest_list shows the scaled numbers,
     claim_quest pays them), and 13 new missions are added (some count the new Division missions).
  3. Division missions (the guild quest board):
       - a 6th "unknown" mission every day. Its level and rank are rolled when it starts (B ... SSS); SS and SSS are rare and pay
         very strong drops, and their enemies are stronger.
       - weekly and monthly missions (panel "wkm"), counted from every cleared board quest.
       - the Level Dungeon (panel "ldg"): once a day, 5 stages at the player's level, and the boss is built from the player's level,
         race and stats (five archetypes, each with its own attack style and powers).
  4. Craft screens: every material requirement also lists a few items that satisfy it, so nobody has to guess what to bring.

Nothing here touches the database schema except one new small collection (gq_period) and counters.
"""
import contextvars
import logging
import random
import sys
from datetime import datetime, timedelta, timezone

log = logging.getLogger("senka.dec12b")

# ====================================================== knobs ======================================================
REVIVE_P_ARTIFACT = 0.70   # Armor of the Undying King and the other revive artifacts: chance that the revival works
REVIVE_P_HOGYOKU = 0.60    # the true Hogyoku: chance that its one revival works

QUEST_XP_REF_LEVEL = 12    # a quest pays its listed XP at this level; above it the XP grows with the XP a level needs
QUEST_XP_MAX_K = 40.0      # ... at most this many times the listed XP
QUEST_XP_CAP_SHARE = 0.35  # ... and never more than this share of the XP of the player's next level
QUEST_COIN_STEP = 8.0      # coins: listed value x (1 + (level - 1) / QUEST_COIN_STEP)
QUEST_COIN_MAX_K = 25.0

# the unknown mission: rank index (4 = B, 5 = A, 6 = S, 7 = SS, 8 = SSS) -> weight, and the level gap it gets
MYSTERY_ODDS = {4: 24, 5: 30, 6: 25, 7: 15, 8: 6}
MYSTERY_OFFSET = {4: (4, 5), 5: (6, 7), 6: (8, 10), 7: (11, 13), 8: (14, 17)}
RANK_HP_K = {7: 1.30, 8: 1.60}    # SS / SSS enemies: more HP ...
RANK_DMG_K = {7: 1.10, 8: 1.20}   # ... and harder blows

LDG_MIN_LEVEL = 10
LDG_STAGES = 5
LDG_DAILY = 1

_CTX = contextvars.ContextVar("dec12b_ctx", default=None)


# ==================================================== pure helpers ====================================================
def coin_k(level: int) -> float:
    return min(QUEST_COIN_MAX_K, 1.0 + max(0, int(level) - 1) / QUEST_COIN_STEP)


def scale_reward(xp: int, coins: int, level: int, xp_to_next) -> tuple:
    """(xp, coins) of a mission for a player of this level. At low levels nothing changes; XP follows the XP curve, coins grow linearly."""
    nxt = max(1, int(xp_to_next(max(1, int(level)))))
    ref = max(1, int(xp_to_next(QUEST_XP_REF_LEVEL)))
    k = max(1.0, min(QUEST_XP_MAX_K, nxt / ref))
    sx = int(xp * k)
    sx = max(int(xp), min(sx, int(nxt * QUEST_XP_CAP_SHARE)))
    return sx, int(coins * coin_k(level))


def revive_probs(lives: int, hogyoku: bool) -> list:
    """One probability per revival life, in the order they are used: artifact lives first, the Hogyoku's life last."""
    lives = max(0, int(lives))
    n_hog = 1 if (hogyoku and lives > 0) else 0
    return [REVIVE_P_ARTIFACT] * max(0, lives - n_hog) + [REVIVE_P_HOGYOKU] * n_hog


def mystery_roll(level: int, rng=random) -> tuple:
    """(rank index, quest level) of an unknown mission once it starts."""
    ranks = list(MYSTERY_ODDS)
    r = rng.choices(ranks, [MYSTERY_ODDS[x] for x in ranks])[0]
    lo, hi = MYSTERY_OFFSET[r]
    return r, max(1, int(level) + rng.randint(lo, hi))


def period_id(kind: str, now=None) -> str:
    now = now or datetime.now(timezone.utc)
    if kind == "week":
        y, w, _ = now.isocalendar()
        return f"w{y}-{w:02d}"
    return "m" + now.strftime("%Y-%m")


def period_days_left(kind: str, now=None) -> int:
    now = now or datetime.now(timezone.utc)
    if kind == "week":
        end = (now + timedelta(days=7 - now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        end = (now.replace(day=28) + timedelta(days=4)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return max(0, (end - now).days + 1)


# ---- weekly / monthly Division missions ----------------------------------------------------------------------------------
# goal -> what a cleared board quest adds: clear (any), b (rank B+), a (rank A+), ss (rank SS+), gaunt (Gauntlet type), myst (unknown mission), ldg (Level Dungeon)
# xp / coins are the values at level 12; the real payout is scale_reward(). items = [(item colour index 0..5, how many)], stones = Tempering Stones, keys = Inner World Keys
PERIOD_MISSIONS = [
    {"id": "pw_clear8", "period": "week", "goal": "clear", "n": 8, "xp": 1200, "coins": 1000, "items": [(3, 2)], "stones": 0, "keys": 0,
     "fa": "هشت ماموریت تابلو", "en": "Eight board missions"},
    {"id": "pw_rankb3", "period": "week", "goal": "b", "n": 3, "xp": 1800, "coins": 1500, "items": [(4, 1)], "stones": 0, "keys": 0,
     "fa": "سه ماموریت رنک B یا بالاتر", "en": "Three missions of rank B or higher"},
    {"id": "pw_gaunt1", "period": "week", "goal": "gaunt", "n": 1, "xp": 1500, "coins": 1200, "items": [(3, 1)], "stones": 1, "keys": 0,
     "fa": "یک آزمون سخت", "en": "One Gauntlet"},
    {"id": "pw_ldg3", "period": "week", "goal": "ldg", "n": 3, "xp": 2000, "coins": 1600, "items": [(4, 1)], "stones": 1, "keys": 0,
     "fa": "سه بار دانجن سطح", "en": "Clear the Level Dungeon three times"},
    {"id": "pm_clear30", "period": "month", "goal": "clear", "n": 30, "xp": 6000, "coins": 5000, "items": [(4, 2)], "stones": 2, "keys": 0,
     "fa": "سی ماموریت تابلو", "en": "Thirty board missions"},
    {"id": "pm_ranka8", "period": "month", "goal": "a", "n": 8, "xp": 9000, "coins": 7500, "items": [(4, 2), (5, 1)], "stones": 2, "keys": 0,
     "fa": "هشت ماموریت رنک A یا بالاتر", "en": "Eight missions of rank A or higher"},
    {"id": "pm_myst3", "period": "month", "goal": "myst", "n": 3, "xp": 12000, "coins": 10000, "items": [(5, 1)], "stones": 3, "keys": 0,
     "fa": "سه ماموریت نامعلوم", "en": "Three unknown missions"},
    {"id": "pm_ss1", "period": "month", "goal": "ss", "n": 1, "xp": 18000, "coins": 15000, "items": [(5, 2)], "stones": 3, "keys": 1,
     "fa": "یک ماموریت رنک SS یا SSS", "en": "One mission of rank SS or SSS"},
]
MISSION_BY_ID = {m["id"]: m for m in PERIOD_MISSIONS}


# ---- the Level Dungeon: boss archetypes -------------------------------------------------------------------------------------
# stat -> archetype. The weights of the daily roll follow the player's stats, so the boss usually answers the build that walks in.
STAT_ARCH = {"zanjutsu": "guardian", "kido": "caster", "hakuda": "executioner", "hoho": "hunter", "reiatsu": "titan"}
ARCHETYPES = {
    "guardian": {"fa": "نگهبان آهنین", "en": "Iron Warden", "icon": "🛡️", "hp": 1.45, "dmg": 0.95, "armor": 1.5, "crit": 0.0, "pierce": 0.0,
                 "dodge": 0.0, "hoho": 1.0, "sig": "guts",
                 "style_fa": "دفاع سنگین و سپر؛ ضربه‌های تکراری کار نمی‌کنند، نفوذ و آسیب‌های بزرگ لازم است.",
                 "style_en": "Heavy armour and a barrier; plain blows crawl, you need pierce and big hits."},
    "caster": {"fa": "شکننده‌ی طلسم", "en": "Spell-Breaker", "icon": "🔮", "hp": 1.0, "dmg": 1.15, "armor": 1.0, "crit": 0.0, "pierce": 0.35,
               "dodge": 0.05, "hoho": 1.0, "sig": "cero",
               "style_fa": "سرو (Cero) از دور و ضربه‌هایی که زره را می‌شکافند؛ نزدیک شو و سپر بگذار.",
               "style_en": "Cero from range and blows that cut through armour; close in and keep a barrier up."},
    "executioner": {"fa": "جلاد", "en": "Executioner", "icon": "🪓", "hp": 1.1, "dmg": 1.30, "armor": 1.0, "crit": 0.10, "pierce": 0.0,
                    "dodge": 0.0, "hoho": 1.0, "sig": "bring",
                    "style_fa": "ضربه‌های خونریزی‌دهنده و کریتیکال زیاد؛ هرچه طولانی‌تر بجنگی بیشتر زخم می‌خوری.",
                    "style_en": "Bleeding strikes and many crits; the longer you take, the more you bleed."},
    "hunter": {"fa": "شکارچی سایه", "en": "Shadow Hunter", "icon": "🌑", "hp": 1.0, "dmg": 1.10, "armor": 1.0, "crit": 0.05, "pierce": 0.0,
               "dodge": 0.12, "hoho": 1.5, "sig": "hiren",
               "style_fa": "سرعت بالا و جاخالی زیاد؛ ضربه‌ی دقیق و بستن‌اش (باکودو) بهترین جواب است.",
               "style_en": "Fast, hard to hit; precise strikes and binding (Bakudō) answer it best."},
    "titan": {"fa": "غول ریاتسو", "en": "Reiatsu Titan", "icon": "🗿", "hp": 1.70, "dmg": 1.0, "armor": 1.0, "crit": 0.0, "pierce": 0.0,
              "dodge": 0.0, "hoho": 0.9, "sig": "cero",
              "style_fa": "HP خیلی زیاد و سرو سنگین؛ نبرد طولانی است، منابع‌ات را حساب کن.",
              "style_en": "Huge HP and a heavy Cero; a long fight, count your resources."},
}
TIERS = [(0, "نگهبان", "Warden", 1.00), (30, "فرمانده", "Commander", 1.10), (80, "فرمانروا", "Overlord", 1.25),
         (150, "پادشاه", "King", 1.40), (250, "ایزد", "Deity", 1.60)]


def tier_of(level: int) -> tuple:
    out = TIERS[0]
    for t in TIERS:
        if int(level) >= t[0]:
            out = t
    return out


def ldg_profile(uid: int, level: int, race: str, stats: dict, day: str) -> dict:
    """The boss of today's Level Dungeon for this player: the same answer for the panel preview and for the fight."""
    vals = {k: max(1.0, float((stats or {}).get(k, 1))) for k in STAT_ARCH}
    tot = sum(vals.values())
    names = list(STAT_ARCH.values())
    weights = [1.0 + 4.0 * vals[k] / tot for k in STAT_ARCH]
    rng = random.Random(f"ldg:{uid}:{day}:{int(level) // 10}")
    return {"arch": rng.choices(names, weights)[0], "level": int(level), "race": race}


def ldg_rank(level: int) -> int:
    return 4 if level < 40 else 5 if level < 120 else 6


def boss_name(prof: dict, race_fa: str, race_en: str, lang: str) -> str:
    a, t = ARCHETYPES[prof["arch"]], tier_of(prof["level"])
    if lang == "fa":
        return f"👑 {a['icon']} {t[1]} {a['fa']} ({race_fa})"
    return f"👑 {a['icon']} {t[2]} {a['en']} ({race_en})"


def apply_archetype(foe: dict, prof: dict, race_fa: str = "", race_en: str = "", lang: str = "fa") -> dict:
    """Shape the boss: HP, damage, armour, crit, pierce, dodge, speed and its signature attack. Plain dict maths."""
    a, t = ARCHETYPES[prof["arch"]], tier_of(prof["level"])
    tk = t[3]
    foe["max_hp"] = max(1, int(foe["max_hp"] * a["hp"] * tk))
    foe["hp"] = foe["max_hp"]
    m = foe.setdefault("mods", {})
    m["dmg"] = float(m.get("dmg", 1.0)) * a["dmg"] * (1.0 + (tk - 1.0) * 0.5)
    m["crit"] = float(m.get("crit", 0.0)) + a["crit"]
    m["pierce"] = float(m.get("pierce", 0.0)) + a["pierce"]
    m["dodge"] = float(m.get("dodge", 0.0)) + a["dodge"]
    foe["armor"] = float(foe.get("armor", 0)) * a["armor"]
    st = foe.setdefault("stats", {})
    st["hoho"] = float(st.get("hoho", 1)) * a["hoho"]
    foe["sig"] = a["sig"]
    foe["name"] = boss_name(prof, race_fa, race_en, lang)
    return foe


def loot_plan(kind: str, rank: int, level: int = 1, rng=random) -> dict:
    """Extra drops of the unknown mission ('mystery') and the Level Dungeon ('ldg'). idx = item colour 0 Common .. 5 Mythic."""
    p = {"idx": [], "stone": 0, "key": False, "egg": False, "mythic_acc": False, "mythic_item": False}
    if kind == "ldg":
        p["idx"] = [3 if level < 150 else 4]
        p["stone"] = 1 if rng.random() < 0.35 else 0
        p["key"] = rng.random() < 0.03
    elif kind == "mystery":
        if rank >= 8:  # SSS: the jackpot
            p["idx"] = [5, 4]
            p["stone"] = 2
            p["key"] = rng.random() < 0.50
            p["egg"] = rng.random() < 0.40
            p["mythic_acc"] = rng.random() < 0.12
            p["mythic_item"] = rng.random() < 0.12
        elif rank == 7:  # SS
            p["idx"] = [4]
            p["stone"] = 1
            p["key"] = rng.random() < 0.25
            p["egg"] = rng.random() < 0.20
        else:  # B .. S: a small bonus for dealing with the unknown
            p["idx"] = [3] if rng.random() < 0.5 else []
    return p


# ================================================== engine hooks ==================================================
def _rebind(orig, new, skip=()):
    """Other modules did `from x import f`: point their copies at the new function too (never our own modules)."""
    for name, mod in list(sys.modules.items()):
        if name in skip or name in (__name__, "dec12_patch"):
            continue
        try:
            d = getattr(mod, "__dict__", None)
            if not d:
                continue
            for k, v in list(d.items()):
                if v is orig:
                    setattr(mod, k, new)
        except Exception:
            pass


def _install_revive():
    import engine as E
    import service_combat as SC

    orig_check = E._check_end

    def _check_end(state, ev=None):
        try:
            for f in (state["a"], state["b"]):
                m = f.get("mods")
                if not m or f["hp"] > 0:
                    continue
                lives = int(m.get("artifact_lives", 0) or 0)
                ps = m.get("artifact_revive_ps")
                while lives > 0 and ps:
                    if random.random() < float(ps.pop(0)):
                        break  # this life works: the original code below does the revival
                    lives -= 1  # the roll failed: the life is used up and the fighter stays down
                m["artifact_lives"] = lives
        except Exception:
            log.exception("revive roll failed; using the old rule")
        return orig_check(state, ev)

    E._check_end = _check_end

    orig_build = SC.build_player

    async def build_player(ch, name=None):
        f = await orig_build(ch, name)
        try:
            m = f.get("mods") or {}
            lives = int(m.get("artifact_lives", 0) or 0)
            if lives > 0:
                m["artifact_revive_ps"] = revive_probs(lives, bool((ch or {}).get("hogyoku")))
        except Exception:
            log.exception("revive chance not attached")
        return f

    SC.build_player = build_player
    _rebind(orig_build, build_player)


# ================================================== Gotei missions ==================================================
def _new_quests(q):
    """q = data_misc._q(id, cat, goal, n, xp, coins, fa, en, min_level). Desc lines are added here (the old table has its own)."""
    rows = [
        (q("m_lvl100", "main", "level", 100, 40000, 35000, "قله‌ی استادی", "Summit of Mastery", 10), "به سطح ۱۰۰ برس؛ نام تو را باید حفظ کنند.", "Reach level 100; they will learn your name."),
        (q("m_lvl150", "main", "level", 150, 90000, 80000, "فراتر از شینیگامی", "Beyond the Reaper", 10), "به سطح ۱۵۰ برس.", "Reach level 150."),
        (q("m_lvl200", "main", "level", 200, 200000, 180000, "افسانه‌ی زنده", "Living Legend", 10), "به سطح ۲۰۰ برس؛ فقط معدودی تا اینجا می‌رسند.", "Reach level 200; very few get this far."),
        (q("s_gq10", "side", "gq_clear", 10, 1800, 1500, "مأمور تابلو", "Board Agent", 10), "ده ماموریت تابلوی دیویژن را کامل کن.", "Clear ten Division board missions."),
        (q("s_gq50", "side", "gq_clear", 50, 9000, 7500, "ستون دیویژن", "Pillar of the Division", 10), "پنجاه ماموریت تابلوی دیویژن را کامل کن.", "Clear fifty Division board missions."),
        (q("s_ldg5", "side", "ldg_clear", 5, 3000, 2500, "راهبر شکاف", "Rift Walker", 10), "پنج بار دانجن سطح را کامل کن.", "Clear the Level Dungeon five times."),
        (q("s_dungeon25", "side", "dungeon_clear", 25, 9000, 7000, "ریشه‌ی اعماق", "Root of the Depths", 5), "بیست‌وپنج دانجن را کامل کن.", "Fully clear twenty-five dungeons."),
        (q("l_legend100", "legendary", "boss_kill", 100, 60000, 60000, "پایان‌دهنده‌ی غول‌ها", "End of Giants", 40), "صد باس را از پا درآور.", "Bring down a hundred bosses."),
        (q("d_gq", "daily", "gq_clear", 1, 400, 300, "کار روز تابلو", "Board Duty", 10), "یک ماموریت تابلوی دیویژن را کامل کن.", "Clear one Division board mission."),
        (q("d_ldg", "daily", "ldg_clear", 1, 600, 450, "سقوط به شکاف", "Descent into the Rift", 10), "دانجن سطح را یک بار کامل کن.", "Clear the Level Dungeon once."),
        (q("w_gq", "weekly", "gq_clear", 7, 2200, 1800, "هفته‌ی تابلو", "Week of the Board", 10), "هفت ماموریت تابلوی دیویژن را کامل کن.", "Clear seven Division board missions."),
        (q("w_ldg", "weekly", "ldg_clear", 3, 2600, 2000, "هفته‌ی شکاف", "Week of the Rift", 10), "سه بار دانجن سطح را کامل کن.", "Clear the Level Dungeon three times."),
        (q("w_dungeon5", "weekly", "dungeon_clear", 5, 3000, 2400, "پنج سقوط", "Five Descents", 5), "پنج دانجن را کامل کن.", "Fully clear five dungeons."),
    ]
    out = []
    for d, fa, en in rows:
        d["desc_fa"], d["desc_en"] = fa, en
        out.append(d)
    return out


def _install_quests():
    import data_misc as DM
    import service_player as SP

    have = {x["_id"] for x in DM.QUESTS}
    for d in _new_quests(DM._q):
        if d["_id"] in have:
            continue
        DM.QUESTS.append(d)
        DM.QUEST_BY_ID[d["_id"]] = d
        if d["cat"] == "daily":
            DM.DAILY_POOL.append(d["_id"])
    DM.QUESTS.sort(key=lambda x: DM._CAT_ORDER.index(x["cat"]))

    orig_list = SP.quest_list

    async def quest_list(uid, level):
        out = await orig_list(uid, level)
        try:
            for s in out:
                q = s["q"]
                xp, coins = scale_reward(q["xp"], q["coins"], level, SP.xp_to_next)
                s["q"] = {**q, "xp": xp, "coins": coins}
        except Exception:
            log.exception("quest scaling failed; showing the listed numbers")
        return out

    SP.quest_list = quest_list
    _rebind(orig_list, quest_list)

    orig_claim = SP.claim_quest

    async def claim_quest(uid, qid):
        from database import col
        d = DM.QUEST_BY_ID.get(qid)
        ch = await SP.get_char(uid)
        if not d or not ch:
            return None
        states = {s["q"]["_id"]: s for s in await SP.quest_list(uid, ch["level"])}  # scaled copies
        s = states.get(qid)
        if not s or not s["done"] or s["claimed"]:
            return None
        r = await col("player_quests").update_one({"user_id": uid, "claimed": {"$ne": qid}}, {"$addToSet": {"claimed": qid}})
        if not r.modified_count:
            return None
        q = s["q"]
        await SP.add_coins(uid, q["coins"], "quest")
        await SP.add_xp(uid, q["xp"], "quest", apply_rate=False)
        from service_cores import on_quest_claim  # rare Soul Core, hardest quests only
        await on_quest_claim(uid, qid)
        return q

    SP.claim_quest = claim_quest
    _rebind(orig_claim, claim_quest)


# ================================================== Division missions ==================================================
async def _drop(uid, idx):
    from service_economy import roll_drop
    try:
        return await roll_drop(uid, exact_idx=idx)
    except Exception:
        return await roll_drop(uid, exact_idx=max(0, idx - 1))


async def _give(uid, iid):
    from service_economy import inv_add
    if iid:
        await inv_add(uid, iid, 1, force=True)  # mission loot is never lost to a full bag
    return iid


async def _apply_loot(uid, plan: dict) -> list:
    from data_extras2 import INNER_KEY, LEGENDARY_EGGS, TEMPER_STONE
    items = []
    for idx in plan["idx"]:
        iid = await _give(uid, await _drop(uid, idx))
        if iid:
            items.append(iid)
    for _ in range(plan["stone"]):
        items.append(await _give(uid, TEMPER_STONE))
    if plan["key"]:
        items.append(await _give(uid, INNER_KEY))
    if plan["egg"] and LEGENDARY_EGGS:
        items.append(await _give(uid, random.choice(LEGENDARY_EGGS)))
    if plan["mythic_acc"]:
        from data_items import MYTHIC_ACCESSORIES
        if MYTHIC_ACCESSORIES:
            items.append(await _give(uid, random.choice(MYTHIC_ACCESSORIES)))
    if plan["mythic_item"]:
        from data_mythic import MYTHIC_ITEM_IDS
        if MYTHIC_ITEM_IDS:
            items.append(await _give(uid, random.choice(MYTHIC_ITEM_IDS)))
    return [i for i in items if i]


async def _record(uid: int, d: dict):
    """Count a cleared board quest in this week's and this month's document."""
    from database import col
    r = int(d.get("rank", 0))
    inc = {"c.clear": 1}
    if r >= 4:
        inc["c.b"] = 1
    if r >= 5:
        inc["c.a"] = 1
    if r >= 7:
        inc["c.ss"] = 1
    if d.get("type") == "gauntlet":
        inc["c.gaunt"] = 1
    if d.get("mystery"):
        inc["c.myst"] = 1
    if d.get("ldg"):
        inc["c.ldg"] = 1
    for kind in ("week", "month"):
        key = f"{uid}:{period_id(kind)}"
        await col("gq_period").update_one({"key": key}, {"$inc": inc, "$setOnInsert": {"key": key, "user_id": uid, "claimed": []}}, upsert=True)


async def period_claim(uid: int, mid: str):
    """Pays a finished weekly / monthly mission once. Atomic: the claim marker is set first."""
    from database import col
    spec = MISSION_BY_ID.get(mid)
    if not spec:
        return "bad", None
    import service_player as SP
    ch = await SP.get_char(uid)
    if not ch:
        return "bad", None
    key = f"{uid}:{period_id(spec['period'])}"
    doc = await col("gq_period").find_one({"key": key}) or {}
    if int((doc.get("c") or {}).get(spec["goal"], 0)) < spec["n"]:
        return "notyet", None
    r = await col("gq_period").update_one({"key": key, "claimed": {"$ne": mid}}, {"$addToSet": {"claimed": mid}})
    if not r.modified_count:
        return "claimed", None
    xp, coins = scale_reward(spec["xp"], spec["coins"], int(ch["level"]), SP.xp_to_next)
    await SP.add_coins(uid, coins, "gq_period")
    await SP.add_xp(uid, xp, "gq_period", apply_rate=False)
    plan = {"idx": [], "stone": int(spec["stones"]), "key": bool(spec["keys"]), "egg": False, "mythic_acc": False, "mythic_item": False}
    for idx, n in spec["items"]:
        plan["idx"] += [idx] * int(n)
    items = await _apply_loot(uid, plan)
    return "ok", {"xp": xp, "coins": coins, "items": items}


def _install_guildquest():
    import data_guildquest as DG
    import service_adventure as SA
    import service_combat as SC
    import service_player as SP

    # --- ranks SS and SSS exist (in place: other modules imported these very lists) ---
    if len(DG.RANKS) == 7:
        DG.RANKS.extend(["SS", "SSS"])
        DG.ITEM_IDX.extend([4, 5])
        DG.ZNP_MASTERY.extend([28, 40])
        DG.ZNP_BOND.extend([18, 25])
    orig_rank_of = DG.rank_of
    DG.rank_of = lambda off: min(6, orig_rank_of(off))  # the normal board still tops out at S; SS / SSS come only from the unknown mission

    # --- titles of the unknown mission and of the Level Dungeon ---
    orig_title = DG.title

    def title(q, lang):
        if q.get("mystery") and not q.get("real"):
            a = DG.ADVENTURES[q["region"]]
            return ("❓ ماموریت نامعلوم: " if lang == "fa" else "❓ Unknown mission: ") + a["fa" if lang == "fa" else "en"]
        if q.get("ldg"):
            return "🌀 " + ("دانجن سطح" if lang == "fa" else "Level Dungeon")
        return orig_title(q, lang)

    DG.title = title
    _rebind(orig_title, title)

    # --- the board gets a 6th, unknown mission every day (a board stored earlier today keeps its five) ---
    orig_board = DG.make_board

    def make_board(uid, day, level, rng=None):
        board = list(orig_board(uid, day, level, rng))
        try:
            r = random.Random(f"gqm:{uid}:{day}")
            qtype = r.choice(["subjugation", "gauntlet"])
            board.append({"slot": len(board), "region": r.choice(DG.regions_for(level)), "type": qtype, "lvl": int(level), "rank": 4,
                          "stages": DG.stage_count(4, qtype), "mystery": True})
        except Exception:
            log.exception("unknown mission not added to the board")
        return board

    DG.make_board = make_board
    SA.make_board = make_board
    _rebind(orig_board, make_board)

    # --- a fight starts: roll the unknown mission, remember who is fighting (for SS / SSS and the Level Dungeon boss) ---
    orig_start = SC.pve_start

    async def pve_start(uid, lang, scale=1.0, dungeon=None, carry=None, trial=None, force_elite=False):
        ctx = None
        if dungeon and dungeon.get("gq"):
            if dungeon.get("mystery") and not dungeon.get("real"):
                ch0 = await SP.get_char(uid)
                rank, qlvl = mystery_roll(int((ch0 or {}).get("level", dungeon.get("qlvl", 1))))
                n = DG.stage_count(rank, dungeon.get("type", "subjugation"))
                dungeon = {**dungeon, "rank": rank, "qlvl": qlvl, "stages": n, "total": n, "real": True}
            ctx = {"rank": int(dungeon.get("rank", 0)), "lang": lang}
            if dungeon.get("ldg"):
                ch0 = await SP.get_char(uid)
                from data_world import day_id
                ctx["ldg"] = ldg_profile(uid, int(ch0["level"]), ch0["race"], ch0.get("stats") or {}, day_id())
                ctx["stage"], ctx["total"] = int(dungeon["stage"]), int(dungeon["total"])
        token = _CTX.set(ctx)
        try:
            return await orig_start(uid, lang, scale, dungeon, carry, trial, force_elite)
        finally:
            _CTX.reset(token)

    SC.pve_start = pve_start
    _rebind(orig_start, pve_start)

    orig_make = SC.make_enemy

    def make_enemy(*a, **kw):
        foe = orig_make(*a, **kw)
        ctx = _CTX.get()
        if not ctx:
            return foe
        try:
            rank = int(ctx.get("rank", 0))
            if rank in RANK_HP_K:  # SS / SSS: tougher enemies
                foe["max_hp"] = max(1, int(foe["max_hp"] * RANK_HP_K[rank]))
                foe["hp"] = foe["max_hp"]
                foe["mods"]["dmg"] = float(foe["mods"].get("dmg", 1.0)) * RANK_DMG_K[rank]
            prof = ctx.get("ldg")
            if prof:
                if ctx["stage"] == ctx["total"]:
                    from data_races import RACES
                    rc = RACES.get(prof["race"]) or {}
                    apply_archetype(foe, prof, rc.get("name_fa", ""), rc.get("name_en", ""), ctx.get("lang", "fa"))
                else:  # the guards before the boss are a little tougher than the board's
                    foe["max_hp"] = max(1, int(foe["max_hp"] * 1.10))
                    foe["hp"] = foe["max_hp"]
        except Exception:
            log.exception("enemy shaping failed; the plain enemy fights")
        return foe

    SC.make_enemy = make_enemy
    _rebind(orig_make, make_enemy)

    # --- a quest is cleared: extra drops, weekly / monthly counters, Gotei mission progress ---
    orig_finish = SA.gq_finish

    async def gq_finish(uid, d, gs):
        res = await orig_finish(uid, d, gs)
        extra = []
        try:
            if d.get("ldg"):
                ch = await SP.get_char(uid)
                extra = await _apply_loot(uid, loot_plan("ldg", int(d.get("rank", 5)), int((ch or {}).get("level", 1))))
            elif d.get("mystery"):
                extra = await _apply_loot(uid, loot_plan("mystery", int(d.get("rank", 4))))
            await _record(uid, d)
            await SP.bump_quest(uid, "gq_clear", 1)
            if d.get("ldg"):
                await SP.bump_quest(uid, "ldg_clear", 1)
        except Exception:
            log.exception("quest extras failed; the normal reward was paid")
        if extra:
            res["items"] = list(res.get("items") or []) + extra
        res["mystery_rank"] = int(d["rank"]) if d.get("mystery") else None
        return res

    SA.gq_finish = gq_finish
    _rebind(orig_finish, gq_finish)


# ================================================== panels ==================================================
def _install_ui():
    import ui
    from ui import SEP, Out, nav
    from i18n import fnum

    real_action = ui.action

    def _T(ctx, fa, en):
        return fa if ctx.lang == "fa" else en

    def _head(ctx, fa, en):
        return f"⚔️ <b>𝖲𝖤𝖭𝖪𝖠</b> | <b>{_T(ctx, fa, en)}</b>\n{SEP}\n"

    async def _to_battle(ctx, doc):
        from handlers_combat import battle_panel
        return await battle_panel(ctx, doc)

    @real_action("wkm")
    async def weekly_monthly(ctx, arg):
        from database import col
        import service_player as SP
        ch = await SP.get_char(ctx.uid)
        L = ctx.lang
        lines = [_T(ctx, "📆 <b>ماموریت‌های هفتگی و ماهانه‌ی دیویژن</b>\nهر ماموریت تابلو که کامل کنی (از جمله نامعلوم و دانجن سطح) به همه‌ی این‌ها می‌شمارد. جایزه به سطح تو بستگی دارد.",
                    "📆 <b>Weekly and monthly Division missions</b>\nEvery board mission you clear (the unknown one and the Level Dungeon too) counts toward all of these. Rewards follow your level."), ""]
        rows = []
        for kind, fa, en in (("week", "هفتگی", "Weekly"), ("month", "ماهانه", "Monthly")):
            doc = await col("gq_period").find_one({"key": f"{ctx.uid}:{period_id(kind)}"}) or {}
            c, claimed = doc.get("c") or {}, set(doc.get("claimed") or [])
            lines.append(_T(ctx, f"<b>{fa}</b> — {fnum(period_days_left(kind), L)} روز مانده", f"<b>{en}</b> — {period_days_left(kind)} day(s) left"))
            for m in [x for x in PERIOD_MISSIONS if x["period"] == kind]:
                prog = min(int(c.get(m["goal"], 0)), m["n"])
                done, got = prog >= m["n"], m["id"] in claimed
                xp, coins = scale_reward(m["xp"], m["coins"], int(ch["level"]), SP.xp_to_next)
                mark = "✅" if got else "🎁" if done else "▫️"
                name = m["fa"] if L == "fa" else m["en"]
                lines.append(f"{mark} {name} — {fnum(prog, L)}/{fnum(m['n'], L)} · 🪙 {fnum(coins, L)} · ⭐ {fnum(xp, L)}")
                if done and not got:
                    rows.append([(f"🎁 {name}"[:60], "wkc", m["id"])])
            lines.append("")
        rows.append(nav(ctx, ("avl", "")))
        return Out(_head(ctx, "ماموریت هفتگی / ماهانه", "Weekly / monthly missions") + "\n".join(lines), rows)

    @real_action("wkc")
    async def weekly_monthly_claim(ctx, arg):
        L = ctx.lang
        status, data = await period_claim(ctx.uid, arg)
        if status != "ok":
            return Out(alert={"notyet": _T(ctx, "هنوز کامل نشده.", "Not finished yet."), "claimed": _T(ctx, "پاداشش را گرفته‌ای.", "Already claimed.")}.get(status, "❌"))
        from data_items import iname
        out = await weekly_monthly(ctx, "")
        got = "، ".join(iname(i, L) for i in data["items"][:6])
        out.text = _T(ctx, f"🎁 گرفتی: 🪙 {fnum(data['coins'], L)} · ⭐ {fnum(data['xp'], L)}", f"🎁 You got: 🪙 {fnum(data['coins'], L)} · ⭐ {fnum(data['xp'], L)}") + (f"\n{got}" if got else "") + "\n\n" + out.text
        return out

    async def _race_names(race):
        from data_races import RACES
        rc = RACES.get(race) or {}
        return rc.get("name_fa", ""), rc.get("name_en", "")

    @real_action("ldg")
    async def level_dungeon(ctx, arg):
        import service_player as SP
        from data_world import day_id
        from database import counter_get
        ch = await SP.get_char(ctx.uid)
        L = ctx.lang
        level = int(ch["level"])
        if level < LDG_MIN_LEVEL:
            return Out(_head(ctx, "دانجن سطح", "Level Dungeon") + _T(ctx, f"🔒 از سطح {fnum(LDG_MIN_LEVEL, L)} باز می‌شود.", f"🔒 Opens at level {LDG_MIN_LEVEL}."), [nav(ctx, ("avl", ""))])
        day = day_id()
        prof = ldg_profile(ctx.uid, level, ch["race"], ch.get("stats") or {}, day)
        a = ARCHETYPES[prof["arch"]]
        rfa, ren = await _race_names(ch["race"])
        used = int(await counter_get(f"ldg:{ctx.uid}:{day}") or 0) >= LDG_DAILY
        lines = [_T(ctx, "🌀 <b>دانجن سطح</b>\nپنج مرحله هم‌سطح خودت. باس آخر از روی سطح، نژاد و استت‌های تو ساخته می‌شود و هر روز ممکن است فرق کند؛ نوع حمله و قدرتش هم همین‌طور. روزی یک بار.",
                    "🌀 <b>Level Dungeon</b>\nFive stages at your own level. The last boss is built from your level, race and stats and can differ from day to day, in attack type and powers too. Once a day."),
                 "",
                 _T(ctx, f"👹 باس امروز: <b>{boss_name(prof, rfa, ren, 'fa')}</b>", f"👹 Today's boss: <b>{boss_name(prof, rfa, ren, 'en')}</b>"),
                 _T(ctx, "⚔️ سبک: ", "⚔️ Style: ") + _T(ctx, a["style_fa"], a["style_en"]),
                 _T(ctx, "🎁 جایزه: تجربه و سکه‌ی ماموریت تابلو + آیتم هم‌رنگ سطحت، شانس سنگ آبدیده‌سازی و (کم) کلید دنیای درون؛ به ماموریت‌های هفتگی و ماهانه هم می‌شمارد.",
                    "🎁 Reward: board-mission XP and coins + an item of your level's colour, a chance of a Tempering Stone and (rarely) an Inner World Key; it also counts for the weekly and monthly missions.")]
        rows = []
        if used:
            lines += ["", _T(ctx, "✅ امروز رفتی؛ فردا باس دیگری منتظر است.", "✅ You went today; another boss waits tomorrow.")]
        else:
            rows.append([(_T(ctx, "⚔️ ورود به دانجن سطح", "⚔️ Enter the Level Dungeon"), "ldgs", "")])
        rows.append(nav(ctx, ("avl", "")))
        return Out(_head(ctx, "دانجن سطح", "Level Dungeon") + "\n".join(lines), rows)

    @real_action("ldgs")
    async def level_dungeon_go(ctx, arg):
        import service_player as SP
        from data_guildquest import regions_for
        from data_world import day_id
        from database import bump_counter, col, try_cooldown
        from service_combat import blocking_pve, pve_start
        ch = await SP.get_char(ctx.uid)
        if not ch:
            return Out(alert="❌")
        level = int(ch["level"])
        if level < LDG_MIN_LEVEL:
            return Out(alert=_T(ctx, f"از سطح {LDG_MIN_LEVEL} باز می‌شود.", f"Opens at level {LDG_MIN_LEVEL}."))
        if await blocking_pve(ctx.uid):
            return Out(alert=_T(ctx, "اول نبرد فعلی‌ات را تمام کن.", "Finish your current fight first."))
        if await try_cooldown(f"ldg:go:{ctx.uid}", 3):
            return Out(alert="⏳")
        day = day_id()
        key = f"ldg:{ctx.uid}:{day}"
        if not await bump_counter(key, 1, LDG_DAILY):
            return Out(alert=_T(ctx, "امروز رفتی؛ فردا برگرد.", "You went today; come back tomorrow."))
        rng = random.Random(f"ldgr:{ctx.uid}:{day}")
        region = rng.choice(regions_for(level)[-3:])
        dungeon = {"id": "ldg", "gq": True, "ldg": True, "stage": 1, "total": LDG_STAGES, "stages": LDG_STAGES, "diff": "normal", "region": region,
                   "type": "gauntlet", "qlvl": level, "rank": ldg_rank(level), "slot": 9}
        try:
            doc = await pve_start(ctx.uid, ctx.lang, dungeon=dungeon)
        except Exception:
            await col("counters").update_one({"key": key}, {"$inc": {"n": -1}})  # no fight opened: give today's entry back
            raise
        return await _to_battle(ctx, doc)

    # the two new buttons on the Division board panel ("avl", handlers_adventure.py)
    def _ext_avl(fn):
        async def wrapped(ctx, arg):
            out = await fn(ctx, arg)
            try:
                if out is not None and out.rows is not None and not out.alert:
                    extra = [[(_T(ctx, "📆 ماموریت هفتگی و ماهانه", "📆 Weekly & monthly missions"), "wkm", "")],
                             [(_T(ctx, "🌀 دانجن سطح", "🌀 Level Dungeon"), "ldg", "")]]
                    out.rows = list(out.rows[:-1]) + extra + list(out.rows[-1:])  # above the Back / Home row
            except Exception:
                log.exception("board buttons not added")
            return out
        return wrapped

    ext = {"avl": _ext_avl}

    def action(code):  # handlers_adventure is imported after install(): its @action("avl") picks this wrapper up
        reg = real_action(code)

        def deco(fn):
            return reg(ext[code](fn) if code in ext else fn)
        return deco

    ui.action = action
    if "avl" in ui.REGISTRY:  # already imported: wrap in place
        ui.REGISTRY["avl"] = _ext_avl(ui.REGISTRY["avl"])


# ================================================== craft screens ==================================================
def _install_craft():
    import craftinfo as CI
    from data_crafting import _fits

    orig = CI.material_lines

    def examples(req, catalog, limit=4):
        ids = [i for i, x in catalog.items() if (x.get("effect") or {}).get("type") == "mat" and _fits(x, req)]
        ids.sort(key=lambda i: (CI.RARITIES.index(catalog[i]["rarity"]), catalog[i].get("base_price", 0), i))
        return ids[:limit]

    def material_lines(recipe, items, catalog, L, nm=lambda i, L: i):
        out = []
        for req in recipe["in"]:
            out += orig({**recipe, "in": [req]}, items, catalog, L, nm)
            try:
                ex = examples(req, catalog)
                if ex:
                    out.append("   " + ("📎 مثلاً: " if L == "fa" else "📎 For example: ") + "، ".join(nm(i, L) for i in ex))
            except Exception:
                pass
        return out

    CI.material_lines = material_lines


# ================================================== entry ==================================================
def install() -> bool:
    ok = True
    for name, fn in (("revive chance", _install_revive), ("Gotei missions", _install_quests), ("division missions", _install_guildquest),
                     ("panels", _install_ui), ("craft info", _install_craft)):
        try:
            fn()
            log.info("dec12b: %s installed", name)
        except Exception:
            ok = False
            log.exception("dec12b: %s failed; that part keeps the old behaviour", name)
    return ok
