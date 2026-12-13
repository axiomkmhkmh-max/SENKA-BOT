"""Dec 14 pack: 22 new dungeons, 34 new world events, 131 new items, and the admin gift (Hitsugaya sets + Rangiku / Urahara sets).

  * dec14_content.py: dungeon and event tables      * dec14_items.py: item tables and builders
  * install(): adds everything at start-up in memory (same way as dec13_patch; nothing renumbers an older id). Installed by
    dec12_patch.install(), each part isolated, so one failure keeps only that part off.
  * grant_gifts(bot): runs once per start from main.py. Gives the admin every Hitsugaya set (the three new sets, every older Hitsugaya
    piece in the catalogue, and the Ice relic artifact when the admin holds no other artifact) and the weaker Rangiku Matsumoto and
    Urahara sets, then sends a private message to the admin and the owner. A marker in `migrations` makes it one-time; if the admin
    has no character yet the marker is not written and the next start tries again.
  * _move_toshiro_to_owner(bot): one-time fix (marker dec14_toshiro_to_owner_v2). The first gift put every item on the admin; the Toshiro
    (Hitsugaya) items were meant for the owner. After the first gift is done, the next start takes those items off the admin and gives them
    to the owner; Rangiku and Urahara stay with the admin.

Who gets the gift: ADMIN_GIFT_ID / OWNER_NOTIFY_ID below (override with the env vars DEC14_ADMIN_ID / DEC14_OWNER_ID).
"""
import logging
import os
import re
import time

log = logging.getLogger("senka.dec14")

ADMIN_GIFT_ID = int(os.getenv("DEC14_ADMIN_ID", "8268866362"))
OWNER_NOTIFY_ID = int(os.getenv("DEC14_OWNER_ID", "8766176697"))
MARKER = "dec14_admin_gifts_v1"
MARKER_FIX = "dec14_toshiro_to_owner_v2"
_TOSHIRO_NAME = re.compile(r"hitsugaya|hy[oō]rinmaru|t[oō]sh[iī]r[oō]", re.I)
_TOSHIRO_CATS = ("accessory", "relic", "charm", "potion", "cosmetic", "book", "armor")


# ---------------------------------------------------------------------- install
def _install_dungeons():
    import data_crafting as C
    import data_items as I
    import data_races as R
    import service_crafting as SCR
    from data_weapons import PRICE, RARITIES
    from dec13_patch import key_item, key_recipes
    from dec14_content import DUNGEONS14

    new_recipes = []
    for d, (fa, en, lvl, stages, boss, foes, k) in DUNGEONS14.items():
        if d in R.DUNGEONS:
            continue
        R.DUNGEONS[d] = {"fa": fa, "en": en, "level": lvl, "stages": stages}
        R.DUNGEON_ENEMIES[d] = {"race": None, "boss": boss, "enemies": foes}
        for lst in {id(I.DUNGEON_IDS): I.DUNGEON_IDS, id(C.DUNGEON_IDS): C.DUNGEON_IDS}.values():
            if d not in lst:
                lst.append(d)
        C._KEY_COST_K[d] = k
        key_ids = {}
        for i in range(5):
            it = key_item(d, fa, en, i, PRICE, RARITIES)
            it["_id"] = it["item_id"] = it["_id"].replace("it_k13_", "it_k14_")
            if it["_id"] not in I.ALL:
                I.ALL[it["_id"]] = it
                I.ITEMS.append(it)
            key_ids[i] = it["_id"]
        new_recipes += key_recipes(d, C.DUNGEON_IDS.index(d), key_ids, k)
    SCR.RECIPES.extend(new_recipes)
    SCR.RECIPE_BY_ID.update({r["id"]: r for r in new_recipes})


def _register(items: list, shared: bool):
    import data_items as I
    for it in items:
        if it["_id"] in I.ALL:
            continue
        I.ITEMS.append(it)
        I.ALL[it["_id"]] = it
        if shared and it.get("tradeable") and it["rarity"] in I.BY_RARITY:
            I.BY_RARITY[it["rarity"]].append(it["_id"])


def _install_items():
    import dec14_items as X
    _register(X.build_general(), shared=True)  # 131 items: shop (Common..Rare) and shared drops


def _install_sets():
    import dec14_items as X
    for rows in X.build_toshiro().values():
        _register(rows, shared=False)
    _register(X.build_rangiku(), shared=False)
    _register(X.build_urahara(), shared=False)


def _install_events():
    import data_war as WR
    import data_world as W
    from dec14_content import EVENTS14, event_dict

    for k, row in EVENTS14.items():
        e = event_dict(row)
        if k in W.EVENTS:
            continue
        W.EVENTS[k] = {"icon": e["icon"], "pts": dict(e["pts"]), "locs": None, "mods": dict(zip(("enemy", "drop", "xp", "coin"), e["mods"])),
                       "mod_locs": W.HOLLOW_LOCS, "core": 1.5, "win": dict(zip(("threat", "stability"), e["win"])),
                       "lose": dict(zip(("threat", "stability"), e["lose"]))}
        if k not in W.EVENT_KINDS:
            W.EVENT_KINDS.append(k)
        WR.WARS[k] = WR.WARS[e["like"]]
        WR.WAR_STORY[k] = e["story"]
        try:
            import admin_fa
            admin_fa.EVENT_FA[k] = e["name"][0]
        except Exception:
            pass
        for modname, attr, idx in (("locale_extras", "FA", 0), ("locale_extras", "EN", 1), ("locale_fa", "FA", 0), ("locale_en", "EN", 1)):
            try:
                d = getattr(__import__(modname), attr)
                d[f"ev_{k}_name"], d[f"ev_{k}_desc"] = e["name"][idx], e["desc"][idx]
            except Exception:
                pass


def install() -> bool:
    ok = True
    for name, fn in (("dungeons", _install_dungeons), ("items", _install_items), ("admin sets", _install_sets), ("events", _install_events)):
        try:
            fn()
            log.info("dec14: %s installed", name)
        except Exception:
            ok = False
            log.exception("dec14: %s failed; the rest still installs", name)
    return ok


# ---------------------------------------------------------------------- the gift
def toshiro_existing_ids() -> list:
    """Every older Hitsugaya piece already in the catalogue (the ones from before this pack)."""
    from data_items import ALL
    out = []
    for iid, it in sorted(ALL.items()):
        if iid.startswith(("it_t14_", "it_n14_", "it_g14_")) or it.get("retired") or it.get("category") not in _TOSHIRO_CATS:
            continue
        if _TOSHIRO_NAME.search((it.get("name_en") or "") + " " + (it.get("name_fa") or "")):
            out.append(iid)
    return out


def gift_plan() -> dict:
    """What the admin gets: {'toshiro': [(set name fa, [ids])], 'old_toshiro': [ids], 'rangiku': [ids], 'urahara': [ids]} (ids exist after install())."""
    import dec14_items as X
    sets = X.build_toshiro()
    return {
        "toshiro": [(X.TOSHIRO_SETS[sid][0], [i["_id"] for i in rows]) for sid, rows in sets.items()],
        "old_toshiro": toshiro_existing_ids(),
        "rangiku": [i["_id"] for i in X.build_rangiku()],
        "urahara": [i["_id"] for i in X.build_urahara()],
    }


ART_MSG = {"ok": "آرتیفکت «یخ هیورین‌مارو» به او داده شد", "already": "آرتیفکت «یخ هیورین‌مارو» از قبل دست او بود",
           "has": "آرتیفکت «یخ هیورین‌مارو» داده نشد (آرتیفکت دیگری دارد و جایگزین نشد)", "full": "آرتیفکت «یخ هیورین‌مارو» داده نشد (همه‌ی نسخه‌ها در دست بازیکنان است)",
           "busy": "آرتیفکت «یخ هیورین‌مارو» داده نشد (همین حالا در حال دراپ است)", "noart": "آرتیفکت پیدا نشد", "noreg": "ثبت‌نام نکرده"}


def _lines(ids: list) -> str:
    from data_items import ALL
    return "\n".join(f"• {ALL[i]['name_fa']}" for i in ids if i in ALL)


def build_messages(plan: dict, art_status: str, admin_label: str) -> tuple:
    """(message for the admin, message for the owner). Pure text, easy to test."""
    tos = "\n\n".join(f"❄️ <b>{name}</b>\n{_lines(ids)}" for name, ids in plan["toshiro"])
    old = f"\n\n🧊 <b>آیتم‌های قدیمیِ هیتسوگایا</b>\n{_lines(plan['old_toshiro'])}" if plan["old_toshiro"] else ""
    ran = f"\n\n🌸 <b>ست رانگیکو ماتسوموتو</b>\n{_lines(plan['rangiku'])}"
    ura = f"\n\n🎩 <b>ست کیسوکه اوراهارا</b>\n{_lines(plan['urahara'])}"
    art = f"\n\n🐉 {ART_MSG.get(art_status, art_status)}."
    n = sum(len(i) for _, i in plan["toshiro"]) + len(plan["old_toshiro"]) + len(plan["rangiku"]) + len(plan["urahara"])
    body = f"{tos}{old}{ran}{ura}{art}"
    admin = f"🎁 <b>هدیه‌ی ویژه برای تو!</b>\n\n{n} آیتم به کوله‌ات اضافه شد:\n\n{body}\n\nاز بخش کوله‌پشتی استفاده‌شان کن."
    owner = f"✅ <b>هدیه به ادمین داده شد</b> ({admin_label})\n\n{n} آیتم به کوله‌ی او اضافه شد:\n\n{body}"
    return admin, owner


async def _send(bot, uid: int, text: str) -> bool:
    for chunk in _split(text):
        try:
            await bot.send_message(uid, chunk)
        except Exception:
            log.warning("dec14: could not message %s", uid, exc_info=True)
            return False
    return True


def _split(text: str, limit: int = 3800) -> list:
    out, cur = [], ""
    for block in text.split("\n\n"):
        if cur and len(cur) + len(block) + 2 > limit:
            out.append(cur)
            cur = block
        else:
            cur = f"{cur}\n\n{block}" if cur else block
    if cur:
        out.append(cur)
    return out


async def _move_toshiro_to_owner(bot) -> dict:
    """One-time fix: the Toshiro (Hitsugaya) items go from the admin to the owner; Rangiku and Urahara stay with the admin.
    Runs only after the first gift is done, once (marker MARKER_FIX). Always returns a dict with done/skipped so callers keep working."""
    skipped = {"done": True, "skipped": True}
    try:
        from database import col
        from service_economy import inv_add, inv_remove
        from service_player import get_char

        first = await col("migrations").find_one({"_id": MARKER})
        if not first or first.get("state") != "done":
            return skipped
        if await col("migrations").find_one({"_id": MARKER_FIX}):
            return skipped
        if not await get_char(OWNER_NOTIFY_ID):
            log.warning("dec14: owner %s has no character yet; the Toshiro items wait for the next start", OWNER_NOTIFY_ID)
            return skipped
        # claim first so two instances starting together never move the items twice
        claim = await col("migrations").update_one({"_id": MARKER_FIX}, {"$setOnInsert": {"state": "running", "at": int(time.time())}}, upsert=True)
        if not claim.upserted_id:
            return skipped
        try:
            plan = gift_plan()
            ids = list(dict.fromkeys([i for _, rows in plan["toshiro"] for i in rows] + plan["old_toshiro"]))
            not_taken = []
            for iid in ids:
                if not await inv_remove(ADMIN_GIFT_ID, iid, 1):
                    not_taken.append(iid)  # the admin no longer has it (sold, equipped, ...): the owner still gets it
                await inv_add(OWNER_NOTIFY_ID, iid, 1, force=True, keep=True)
            tos = "\n\n".join(f"❄️ <b>{name}</b>\n{_lines(rows)}" for name, rows in plan["toshiro"])
            old = f"\n\n🧊 <b>آیتم‌های قدیمیِ هیتسوگایا</b>\n{_lines(plan['old_toshiro'])}" if plan["old_toshiro"] else ""
            miss = f"\n\n⚠️ این آیتم‌ها در کوله‌ی ادمین پیدا نشد و فقط به تو داده شد:\n{_lines(not_taken)}" if not_taken else ""
            owner_msg = (f"🎁 <b>آیتم‌های توشیرو برای تو!</b>\n\n{len(ids)} آیتم به کوله‌ات اضافه شد "
                         f"و از ادمین (<code>{ADMIN_GIFT_ID}</code>) گرفته شد:\n\n{tos}{old}{miss}\n\nاز بخش کوله‌پشتی استفاده‌شان کن.")
            admin_msg = (f"🔧 <b>اصلاح هدیه</b>\n\nآیتم‌های توشیرو (هیتسوگایا) از کوله‌ات برداشته شد و به مالک رسید.\n"
                         f"ست رانگیکو ماتسوموتو و ست کیسوکه اوراهارا همچنان مال توست.")
            sent_owner = await _send(bot, OWNER_NOTIFY_ID, owner_msg)
            sent_admin = await _send(bot, ADMIN_GIFT_ID, admin_msg)
            await col("migrations").update_one({"_id": MARKER_FIX}, {"$set": {"state": "done", "items": len(ids), "not_taken": len(not_taken),
                                                                              "sent_owner": sent_owner, "sent_admin": sent_admin, "done_at": int(time.time())}})
            try:
                from service_log import log_event
                log_event("admin", ADMIN_GIFT_ID, f"اصلاح هدیه: {len(ids)} آیتم توشیرو از ادمین به مالک منتقل شد")
            except Exception:
                pass
            return {"done": True, "skipped": True, "moved": len(ids), "not_taken": len(not_taken)}
        except Exception:
            log.exception("dec14: Toshiro fix failed; it will retry on next start")
            await col("migrations").delete_one({"_id": MARKER_FIX, "state": "running"})
            return skipped
    except Exception:
        log.exception("dec14: Toshiro fix could not run")
        return skipped


async def grant_gifts(bot) -> dict:
    """One-time gift to the admin + a private message to the admin and the owner. Safe to call on every start."""
    from database import col
    from service_economy import inv_add
    from service_player import get_char

    if await col("migrations").find_one({"_id": MARKER}):
        return await _move_toshiro_to_owner(bot)
    ch = await get_char(ADMIN_GIFT_ID)
    if not ch:
        log.warning("dec14: admin %s has no character yet; the gift waits for the next start", ADMIN_GIFT_ID)
        if not await col("migrations").find_one({"_id": MARKER + "_noreg"}):
            await col("migrations").update_one({"_id": MARKER + "_noreg"}, {"$set": {"at": int(time.time())}}, upsert=True)
            await _send(bot, OWNER_NOTIFY_ID, f"⏳ هدیه‌ی ادمین <code>{ADMIN_GIFT_ID}</code> هنوز داده نشده: او باید یک بار ربات را استارت کند و ثبت‌نام کند. "
                                              "بعد از آن، با اولین راه‌اندازی بعدی ربات هدیه خودکار داده می‌شود و به هر دوی شما پیام می‌آید.")
        return {"done": False, "reason": "noreg"}
    # claim first so two instances starting together never double-give
    claim = await col("migrations").update_one({"_id": MARKER}, {"$setOnInsert": {"state": "running", "at": int(time.time())}}, upsert=True)
    if not claim.upserted_id:
        return {"done": True, "skipped": True}
    try:
        plan = gift_plan()
        ids = [i for _, rows in plan["toshiro"] for i in rows] + plan["old_toshiro"] + plan["rangiku"] + plan["urahara"]
        for iid in ids:
            await inv_add(ADMIN_GIFT_ID, iid, 1, force=True, keep=True)
        try:
            from service_admin_tools import artifact_give
            art_status, _ = await artifact_give("art_ice", ADMIN_GIFT_ID, replace=False)
        except Exception:
            log.exception("dec14: artifact gift failed")
            art_status = "full"
        label = f"<code>{ADMIN_GIFT_ID}</code>"
        admin_msg, owner_msg = build_messages(plan, art_status, label)
        sent_admin = await _send(bot, ADMIN_GIFT_ID, admin_msg)
        sent_owner = await _send(bot, OWNER_NOTIFY_ID, owner_msg if sent_admin else owner_msg + "\n\n⚠️ پیام به خود ادمین نرسید (شاید ربات را استارت نکرده).")
        await col("migrations").update_one({"_id": MARKER}, {"$set": {"state": "done", "items": len(ids), "artifact": art_status,
                                                                     "sent_admin": sent_admin, "sent_owner": sent_owner, "done_at": int(time.time())}})
        try:
            from service_log import log_event
            log_event("admin", ADMIN_GIFT_ID, f"هدیه‌ی ویژه‌ی دسامبر: {len(ids)} آیتم (ست‌های هیتسوگایا، رانگیکو، اوراهارا)")
        except Exception:
            pass
        return {"done": True, "items": len(ids), "artifact": art_status, "sent_admin": sent_admin, "sent_owner": sent_owner}
    except Exception:
        log.exception("dec14: gift failed; it will retry on next start")
        await col("migrations").delete_one({"_id": MARKER, "state": "running"})
        return {"done": False, "reason": "error"}
