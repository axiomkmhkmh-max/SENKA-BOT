"""Season trophies: three permanent relics (Battle Rank, Duels, Richest). The place at season's end (1st / 2nd / 3rd) sets their power.
Stored on the character as trophies = {"battle": place, "duel": place, "rich": place}; the best place ever won is kept.
Awarded once per season from the same scheduler call that crowns Kenpachi. Imported by handlers_skins."""
import asyncio
import logging
import sys
import time

from datetime import datetime, timezone

import art_patch
import data_battlerank as BD
import data_crafting as DC
import service_battlerank as SB
from config import settings
from i18n import esc, fnum
from database import col
from service_log import log_event

# End season 1 now: the old epoch (Nov 15) would end it on Dec 15. With Nov 12 it ended at 00:00 UTC on Dec 12 and season 2
# runs Dec 12 - Jan 11. Everything (season_of, season_end, rank carry-over, Kenpachi's crowning) reads this one constant.
BD.EPOCH = int(datetime(2026, 11, 12, tzinfo=timezone.utc).timestamp())

SCALE = {1: 1.0, 2: 0.7, 3: 0.5}
TROPHY = {
    "battle": {"icon": "👁", "fa": "چشم‌بند خون‌خوار کنپاچی", "en": "Kenpachi's Bloodlust Eyepatch",
               "mult": {"dmg": 0.30}, "ex": {"pierce": 0.12, "opener": 0.35, "echo": 0.10, "low_hp": [0.5, 0.35]}, "flat": {"crit": 0.12}},
    "duel": {"icon": "⚔️", "fa": "شمشیر بی‌رقیب", "en": "Peerless Duelist's Blade",
             "mult": {"def": 0.25}, "ex": {"dodge": 0.12, "stun_p": 0.15, "thorns": 0.15, "mitigate": 0.08}, "revive": 0.50},
    "rich": {"icon": "💰", "fa": "گنجینه‌ی بی‌انتها", "en": "Bottomless Treasury",
             "mult": {"def": 0.10}, "hp": 0.25, "ex": {"lifesteal": 0.10, "turn_heal": 0.02, "open_shield": 0.12},
             "bonus": {"coin": 0.40, "xp": 0.15, "drop": 0.15}},
}
PLACE_FA = {1: "نفر اول", 2: "نفر دوم", 3: "نفر سوم"}


def _s(v, k):
    return [v[0], v[1] * k] if isinstance(v, list) else v * k


def apply(f, trophies):
    for cat, place in (trophies or {}).items():
        t, k = TROPHY.get(cat), SCALE.get(int(place))
        if not t or not k:
            continue
        m = f["mods"]
        for key, v in t.get("mult", {}).items():
            m[key] = m.get(key, 1.0) * (1 + v * k)
        for key, v in t.get("flat", {}).items():
            m[key] = m.get(key, 0.0) + v * k
        if t.get("hp"):
            f["max_hp"] = int(f["max_hp"] * (1 + t["hp"] * k))
            f["hp"] = f["max_hp"]
        art_patch.apply(f, {a: _s(v, k) for a, v in t["ex"].items()})
        if t.get("revive") and int(place) <= 2:
            m["artifact_lives"] = int(m.get("artifact_lives", 0)) + 1
            m["artifact_revive_hp"] = max(float(m.get("artifact_revive_hp", 0.0)), t["revive"] * k / SCALE[1] if place == 1 else 0.35)


async def _safe_award():
    try:
        await season_maintenance()
    except Exception:
        logging.getLogger("senka.trophy").exception("season trophies failed")


_build = sys.modules["service_combat"].build_player


_started = []


async def build_player(ch, name=None):
    if not _started:  # first fight after a deploy: hand out the ended season's trophies (once per season, see award_season)
        _started.append(1)
        _install_tick()
        import asyncio
        asyncio.ensure_future(_safe_award())
    f = await _build(ch, name)
    if (ch or {}).get("trophies"):
        apply(f, ch["trophies"])
    return f


_pb = DC.player_bonus


def player_bonus(ch, items, st):
    b = _pb(ch, items, st)
    for cat, place in ((ch or {}).get("trophies") or {}).items():
        t, k = TROPHY.get(cat), SCALE.get(int(place))
        for key, v in ((t or {}).get("bonus") or {}).items():
            if k and key in b:
                b[key] += v * k
    return b


async def award_season(now=None):
    """Top 3 of Battle Rank (that season), Duel rating and Coins. Once per season; returns [(category, place, uid, name)]."""
    prev = SB.season_of(now or time.time()) - 1
    if prev < 0:
        return []
    claim = await col("migrations").update_one({"_id": f"trophy_{prev}"}, {"$setOnInsert": {"at": int(time.time())}}, upsert=True)
    if not getattr(claim, "upserted_id", None):
        return []
    try:
        boards = {"battle": await SB.leaderboard(prev, 3),
                  "duel": await col("characters").find({"pvp_w": {"$gt": 0}}, {"user_id": 1, "name": 1}).sort([("rating", -1), ("user_id", 1)]).limit(3).to_list(3),
                  "rich": await col("characters").find({}, {"user_id": 1, "name": 1}).sort([("coins", -1), ("user_id", 1)]).limit(3).to_list(3)}
        won = []
        for cat, rows in boards.items():
            for place, w in enumerate(rows, 1):
                r = await col("characters").update_one({"user_id": w["user_id"], f"trophies.{cat}": {"$not": {"$lte": place}}},
                                                       {"$set": {f"trophies.{cat}": place}})
                if r.modified_count:
                    won.append((cat, place, w["user_id"], w.get("name", "")))
                    log_event("season", w["user_id"], f"جایزه‌ی فصل {prev + 1}: {TROPHY[cat]['fa']} ({PLACE_FA[place]})", cat=cat, place=place)
        await col("migrations").update_one({"_id": f"trophy_{prev}"}, {"$set": {"winners": [list(x) for x in won]}})
        logging.getLogger("senka.trophy").info("season %s trophies: %s", prev + 1, won)
        return won
    except Exception:
        await col("migrations").delete_one({"_id": f"trophy_{prev}"})  # not awarded: the next call tries again
        raise


PURGE_BLADES = ("hyorinmaru",)  # owner-only blades: every other account loses them (the owner list lives in znp_lock)


async def purge_locked_blades():
    """Take owner-only blades away from everyone but the owner: out of the owned list, and out of the equipped slot."""
    n = 0
    for b in PURGE_BLADES:
        others = {"user_id": {"$ne": settings.owner_id}}
        r1 = await col("characters").update_many({**others, "zanpakuto.owned": b}, {"$pull": {"zanpakuto.owned": b}})
        r2 = await col("characters").update_many({**others, "zanpakuto.blade_id": b}, {"$unset": {"zanpakuto.blade_id": ""}})
        n += int(getattr(r1, "modified_count", 0)) + int(getattr(r2, "modified_count", 0))
    if n:
        logging.getLogger("senka.trophy").info("owner-only blades taken from %s accounts", n)
    return n


async def reset_duels_once(now=None):
    """Season 1 only, and only after its trophies were handed out: everyone back to 1000 rating and a clean duel record."""
    if SB.season_of(now or time.time()) != 1:
        return 0
    claim = await col("migrations").update_one({"_id": "duel_reset_0"}, {"$setOnInsert": {"at": int(time.time())}}, upsert=True)
    if not getattr(claim, "upserted_id", None):
        return 0
    r = await col("characters").update_many({}, {"$set": {"rating": 1000, "pvp_w": 0, "pvp_l": 0}})
    return int(getattr(r, "modified_count", 0))


async def season_maintenance(now=None):
    won = await award_season(now)       # first: the duel board is read before it is reset
    await reset_duels_once(now)
    await purge_locked_blades()
    return won



# ---------------------------------------------------------------- announcements
MEDAL = {1: "🥇", 2: "🥈", 3: "🥉"}
CAT_FA = {"battle": "رنک نبرد", "duel": "رنکینگ دوئل", "rich": "پولدارترین‌ها"}
CAT_EN = {"battle": "Battle Rank", "duel": "Duels", "rich": "Richest"}
ABILITY = {  # key -> (fa, en); {} is the value
    "pierce": ("نفوذ {}٪ از دفاع حریف", "{}% defence pierce"), "opener": ("ضربه‌ی اول {}٪ قوی‌تر", "first hit {}% stronger"),
    "echo": ("پژواک دمیج {}٪", "{}% damage echo"), "dodge": ("{}٪ شانس جاخالی", "{}% dodge"),
    "stun_p": ("{}٪ شانس گیج‌کردن حریف", "{}% chance to stun"), "thorns": ("{}٪ بازتاب ضربه", "{}% damage reflected"),
    "mitigate": ("{}٪ کاهش دمیج دریافتی", "{}% less damage taken"), "lifesteal": ("{}٪ دزدی جان", "{}% life steal"),
    "turn_heal": ("ترمیم {}٪ جان در هر نوبت", "heal {}% HP each turn"), "open_shield": ("سپر {}٪ جان در شروع نبرد", "{}% HP shield at the start")}


def describe(cat, place, lang="fa"):
    """What the trophy does for this place, in plain words (the numbers are the real ones, scaled by the place)."""
    t, k, fa = TROPHY[cat], SCALE[int(place)], lang == "fa"
    p = lambda v: fnum(round(v * k * 100), lang)
    out = []
    for key, v in t.get("mult", {}).items():
        out.append((f"+{p(v)}٪ " + ("دمیج" if key == "dmg" else "دفاع")) if fa else f"+{p(v)}% {'damage' if key == 'dmg' else 'defence'}")
    if t.get("flat", {}).get("crit"):
        out.append(f"+{p(t['flat']['crit'])}٪ " + ("شانس کریت" if fa else "crit chance"))
    if t.get("hp"):
        out.append(f"+{p(t['hp'])}٪ " + ("جان" if fa else "max HP"))
    for key, v in t["ex"].items():
        if key == "low_hp":
            out.append(f"تا +{p(v[1])}٪ دمیج وقتی جانت کمه" if fa else f"up to +{p(v[1])}% damage when your HP is low")
        else:
            out.append(ABILITY[key][0 if fa else 1].format(p(v)))
    if t.get("revive") and int(place) <= 2:
        hp = fnum(50 if int(place) == 1 else 35, lang)
        out.append(f"یک بار احیا با {hp}٪ جان" if fa else f"one revive at {hp}% HP")
    for key, v in (t.get("bonus") or {}).items():
        nm = {"coin": ("سکه", "coins"), "xp": ("XP", "XP"), "drop": ("دراپ", "drops")}[key]
        out.append(f"+{p(v)}٪ " + nm[0 if fa else 1])
    return "\n".join("• " + x for x in out)


def winner_dm(cat, place, season, lang):
    t = TROPHY[cat]
    if lang == "fa":
        return (f"🏆 <b>تبریک! تو {MEDAL[int(place)]} {PLAY_FA[int(place)]} {CAT_FA[cat]} فصل {fnum(season, 'fa')} شدی!</b>\n\n"
                f"{t['icon']} «{t['fa']}» برای همیشه مال توست.\nقدرتش به‌صورت خودکار توی همه‌ی مبارزه‌هات، روی آرتیفکتت اضافه، فعاله:\n"
                f"{describe(cat, place, 'fa')}\n\nهر فصل بهترین جایگاهت نگه داشته می‌شه؛ اگه جایگاه بهتری بگیری، قدرتش بیشتر می‌شه.")
    return (f"🏆 <b>Congratulations! You placed {MEDAL[int(place)]} #{int(place)} in {CAT_EN[cat]} for season {season}!</b>\n\n"
            f"{t['icon']} {t['en']} is yours forever.\nIts power is always on in your fights, on top of your artifact:\n"
            f"{describe(cat, place, 'en')}\n\nYour best place each season is kept; a better place makes it stronger.")


PLAY_FA = {1: "نفر اول", 2: "نفر دوم", 3: "نفر سوم"}


def board_text(winners, season, lang):
    rows = {}
    for cat, place, _uid, name in sorted(winners, key=lambda w: (list(TROPHY).index(w[0]), w[1])):
        rows.setdefault(cat, []).append(f"{MEDAL[int(place)]} {esc(name) or '—'}")
    head = (f"🏆 <b>برندگان فصل {fnum(season, 'fa')}</b>\n" if lang == "fa" else f"🏆 <b>Season {season} winners</b>\n")
    body = "\n\n".join(f"{TROPHY[c]['icon']} <b>{TROPHY[c]['fa' if lang == 'fa' else 'en']}</b> ({CAT_FA[c] if lang == 'fa' else CAT_EN[c]})\n" + "\n".join(r) for c, r in rows.items())
    tail = ("\n\nجایزه‌ها دائمی‌ان و قدرتشون با جایگاه فرق می‌کنه. فصل بعدی نوبت شماست! 🔥" if lang == "fa"
            else "\n\nThe trophies are permanent and their power depends on the place. Next season it is your turn! 🔥")
    return head + "\n" + body + tail


async def announce_trophies(bot):
    """Once per season: a private message to every winner (what they got, what it does) and the winners' list to all players."""
    from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
    async for d in col("migrations").find({"_id": {"$regex": "^trophy_"}, "winners.0": {"$exists": True}, "announced": {"$ne": True}}):
        r = await col("migrations").update_one({"_id": d["_id"], "announced": {"$ne": True}}, {"$set": {"announced": True}})
        if not r.modified_count:
            continue
        season = int(d["_id"].split("_")[1]) + 1
        winners = []
        for cat, place, uid, name in d["winners"]:
            ch = await col("characters").find_one({"user_id": uid}, {"name": 1}) or {}
            winners.append((cat, place, uid, ch.get("name") or name))
        langs = {u["telegram_id"]: (u.get("lang") or "fa") async for u in col("users").find({}, {"telegram_id": 1, "lang": 1})}

        async def send(uid, text):
            try:
                await bot.send_message(uid, text)
            except (TelegramAPIError, TelegramForbiddenError):
                pass
        for cat, place, uid, _n in winners:
            await send(uid, winner_dm(cat, place, season, langs.get(uid, "fa")))
            await asyncio.sleep(0.05)
        for uid, lang in langs.items():  # everyone (about 20 messages a second, in the background)
            await send(uid, board_text(winners, season, "fa" if lang == "fa" else "en"))
            await asyncio.sleep(0.05)


async def _announce_safe(bot):
    try:
        await announce_trophies(bot)
    except Exception:
        logging.getLogger("senka.trophy").exception("trophy announcement failed")




def _install_tick():
    """The scheduler hands `bot` to tick(); wrap tick so the announcement can use it. Safe to call any time."""
    try:
        import scheduler
    except Exception:
        return
    if getattr(scheduler.tick, "_trophy", False):
        return
    _tick = scheduler.tick

    async def tick(bot):
        await _tick(bot)
        asyncio.ensure_future(_announce_safe(bot))  # background: sending to every player takes a while
    tick._trophy = True
    scheduler.tick = tick

_crown = SB.crown_due


async def crown_due(now=None):
    _install_tick()
    res = await _crown(now)
    try:
        await season_maintenance(now)
    except Exception:
        logging.getLogger("senka.trophy").exception("season trophies failed")
    return res


sys.modules["service_combat"].build_player = build_player
DC.player_bonus = player_bonus
SB.crown_due = crown_due
for _m in list(sys.modules.values()):
    for _n, _old, _new in (("build_player", _build, build_player), ("player_bonus", _pb, player_bonus), ("crown_due", _crown, crown_due)):
        if getattr(_m, _n, None) is _old:
            setattr(_m, _n, _new)
