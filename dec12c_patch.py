"""Dec 12, part 3: "Lite" dungeon keys (installed by dec12_patch.install() after dec12b_patch).

The idea (the player's, details decided here): every hard-and-up dungeon key can also be crafted as a LITE key with half of the
materials (hard, nightmare) or a third of them (abyss, legendary), and half the coins. A lite key opens the same dungeon at the same
difficulty, but the run pays NO XP, and in exchange the dungeon's special item drops with a higher chance: at least 33%
(LITE_DROP_MIN), or the normal chance + LITE_DROP_BONUS when that is higher. Normal keys are used first when the player has both.

How it fits without editing the big files
  * a lite key is its own item (id "lite_<key id>", retired so no drop table or shop picks it up) and has its own recipe
    ("lite_<recipe id>") placed right after the normal one in service_crafting.RECIPES; the daily craft caps count both;
  * start_dungeon: with no normal key and a lite key in the bag, the lite key is swapped for the normal key for that one call
    (and handed back if the dungeon does not open), and the run is marked dungeon["lite"] = True by pve_start;
  * pve_settle runs with a flag so add_xp pays 0 for that run and roll_special uses the lite chance.
"""
import contextvars
import logging
import random
import sys

log = logging.getLogger("senka.dec12c")

LITE_DIVISOR = {"hard": 2, "nightmare": 2, "abyss": 3, "legendary": 3}   # materials and coins divided by this
LITE_DROP_MIN = 0.33      # the dungeon special item drops at least this often on a lite run
LITE_DROP_BONUS = 0.10    # ... or the normal chance plus this, when that is higher
LITE_DROP_MAX = 0.95

_LITE_START = contextvars.ContextVar("dec12c_lite_start", default=False)
_LITE_SETTLE = contextvars.ContextVar("dec12c_lite_settle", default=False)


def lite_n(n: int, div: int) -> int:
    return max(1, -(-int(n) // int(div)))


def lite_drop_chance(base: float) -> float:
    return min(LITE_DROP_MAX, max(LITE_DROP_MIN, float(base) + LITE_DROP_BONUS))


def lite_recipe(r: dict, div: int, lite_id: str) -> dict:
    return {**r, "id": "lite_" + r["id"], "out": lite_id, "lite": True, "lite_div": div,
            "in": [{**q, "n": lite_n(q["n"], div)} for q in r["in"]], "coins": max(0, int(r.get("coins", 0)) // div)}


def lite_item(key: dict, lite_id: str, div: int) -> dict:
    it = {**key, "_id": lite_id, "name_fa": "⚡ " + str(key.get("name_fa", "")) + " (سبک)", "name_en": "⚡ " + str(key.get("name_en", "")) + " (Lite)",
          "base_price": max(1, int(key.get("base_price", 1)) // div), "sell_price": int(key.get("sell_price", 0)) // div, "retired": True, "lite": True,
          "desc_fa": "کلید سبک: با کمتر از مواد ساخته می‌شود. دانجن را باز می‌کند ولی تجربه نمی‌دهد؛ در عوض شانس دراپ آیتم مخصوص دانجن بیشتر است.",
          "desc_en": "Lite key: made from fewer materials. It opens the dungeon but pays no XP; in return the dungeon's special item drops more often."}
    if "id" in key:
        it["id"] = lite_id
    return it


def _rebind(orig, new):
    for name, mod in list(sys.modules.items()):
        if name in (__name__, "dec12_patch", "dec12b_patch"):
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


def _install_lite_keys():
    import service_combat as SC
    import service_crafting as SCR
    import service_dungeonshop as SD
    import service_player as SP
    from data_items import ALL

    lite_of = {}  # (dungeon id, difficulty) -> (lite key id, normal key id)
    new_list, extra = [], {}
    for r in list(SCR.RECIPES):
        new_list.append(r)
        div = LITE_DIVISOR.get(r.get("diff")) if r.get("type") == "key" else None
        key = ALL.get(r.get("out")) if div else None
        if not key or r.get("lite"):
            continue
        lid = "lite_" + r["out"]
        if lid not in ALL:
            ALL[lid] = lite_item(key, lid, div)
        lr = lite_recipe(r, div, lid)
        new_list.append(lr)
        extra[lr["id"]] = lr
        lite_of[(r["dungeon"], r["diff"])] = (lid, r["out"])
    SCR.RECIPES[:] = new_list  # in place: handlers_world holds this very list
    SCR.RECIPE_BY_ID.update(extra)

    # --- entering: a lite key stands in for the normal one for this call ---
    orig_sd = SC.start_dungeon

    async def start_dungeon(uid, lang, dungeon_id, diff, elite=False, **kwargs):
        pair = lite_of.get((dungeon_id, diff))
        if not pair:
            return await orig_sd(uid, lang, dungeon_id, diff, elite, **kwargs)
        lid, nid = pair
        from service_economy import inv_add, inv_get, inv_remove
        items = (await inv_get(uid))["items"]
        if items.get(nid, 0) > 0 or items.get(lid, 0) <= 0:
            return await orig_sd(uid, lang, dungeon_id, diff, elite)  # a normal key first: full XP
        if not await inv_remove(uid, lid, 1):
            return await orig_sd(uid, lang, dungeon_id, diff, elite)
        await inv_add(uid, nid, 1, force=True)
        tok = _LITE_START.set(True)
        try:
            status, doc = await orig_sd(uid, lang, dungeon_id, diff, elite)
        except Exception:
            if await inv_remove(uid, nid, 1):  # the dungeon never opened: the lite key comes back
                await inv_add(uid, lid, 1, force=True)
            raise
        finally:
            _LITE_START.reset(tok)
        if status != "ok" and await inv_remove(uid, nid, 1):
            await inv_add(uid, lid, 1, force=True)
        return status, doc

    SC.start_dungeon = start_dungeon
    _rebind(orig_sd, start_dungeon)

    # --- the fight carries the mark to every stage ---
    orig_start = SC.pve_start

    async def pve_start(uid, lang, scale=1.0, dungeon=None, carry=None, trial=None, force_elite=False):
        if dungeon and _LITE_START.get() and not dungeon.get("gq") and int(dungeon.get("stage", 1)) == 1 and dungeon.get("diff", "normal") != "normal":
            dungeon = {**dungeon, "lite": True}
        return await orig_start(uid, lang, scale, dungeon, carry, trial, force_elite)

    SC.pve_start = pve_start
    _rebind(orig_start, pve_start)

    # --- settling: no XP, higher chance of the special item ---
    orig_settle = SC.pve_settle

    async def pve_settle(doc):
        tok = _LITE_SETTLE.set(bool((doc.get("dungeon") or {}).get("lite")))
        try:
            return await orig_settle(doc)
        finally:
            _LITE_SETTLE.reset(tok)

    SC.pve_settle = pve_settle
    _rebind(orig_settle, pve_settle)

    orig_xp = SP.add_xp

    async def add_xp(uid, amount, source="", apply_rate=True, ch=None):
        if source == "pve" and _LITE_SETTLE.get():
            amount = 0
        return await orig_xp(uid, amount, source, apply_rate, ch)

    SP.add_xp = add_xp
    _rebind(orig_xp, add_xp)

    orig_special = SD.roll_special

    async def roll_special(uid, dungeon, rng=random):
        if not (dungeon or {}).get("lite"):
            return await orig_special(uid, dungeon, rng)
        from data_items import DG_SPECIAL
        from data_world import day_id
        from database import bump_counter, game_settings
        from service_economy import inv_add
        from service_log import log_event
        st = await game_settings()
        if not int(st.get("dg_special_on", 1)):
            return None
        diff = dungeon.get("diff", "normal")
        pool = DG_SPECIAL.get(diff) or []
        if not pool or rng.random() >= lite_drop_chance(SD.SPECIAL_CHANCE.get(diff, 0.0)):
            return None
        if not await bump_counter(f"dgsp:{uid}:{day_id()}", 1, int(st.get("dg_special_day_cap", 6))):
            return None
        iid = rng.choice(pool)
        await inv_add(uid, iid, 1, force=True)
        log_event("dungeon_special", uid, f"آیتم مخصوص دانجن (کلید سبک): {iid}", item=iid, diff=diff)
        return iid

    SD.roll_special = roll_special
    _rebind(orig_special, roll_special)


def _install_craft_text():
    import craftinfo as CI

    orig_what, orig_sum = CI.what_it_is, CI.summary_line

    def what_it_is(recipe, catalog, L, nm=lambda i, L: i):
        out = orig_what(recipe, catalog, L, nm)
        if recipe.get("lite"):
            d = int(recipe.get("lite_div", 2))
            out = [("⚡ <b>کلید سبک:</b> با " + ("نصف" if d == 2 else "یک‌سوم") + " مواد و سکه‌ی کلید عادی؛ دانجن را باز می‌کند ولی تجربه نمی‌دهد. در عوض شانس دراپ آیتم مخصوص دانجن حداقل ۳۳٪ است (بیشتر از حالت عادی). اگر کلید عادی هم داشته باشی اول آن مصرف می‌شود."
                    if L == "fa" else
                    "⚡ <b>Lite key:</b> made with " + ("half" if d == 2 else "a third") + " of the materials and coins of the normal key; it opens the dungeon but pays no XP. "
                    "In return the dungeon's special item drops at least 33% of the time (more than normal). A normal key in your bag is used first.")] + out
        return out

    def summary_line(recipe, catalog, L, nm=lambda i, L: i):
        s = orig_sum(recipe, catalog, L, nm)
        return (("⚡ سبک · " if L == "fa" else "⚡ Lite · ") + s) if recipe.get("lite") else s

    CI.what_it_is, CI.summary_line = what_it_is, summary_line


def install() -> bool:
    ok = True
    for name, fn in (("lite keys", _install_lite_keys), ("lite key texts", _install_craft_text)):
        try:
            fn()
            log.info("dec12c: %s installed", name)
        except Exception:
            ok = False
            log.exception("dec12c: %s failed; that part keeps the old behaviour", name)
    return ok
