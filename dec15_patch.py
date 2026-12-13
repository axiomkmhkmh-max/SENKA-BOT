"""Dec 15 pack installer: dungeons, events, items, and a paged dungeon list (installed by dec12_patch.install())."""
import logging

log = logging.getLogger("senka.dec15")
PER_PAGE = 10


def _install_dungeons():
    import data_crafting as C
    import data_items as I
    import data_races as R
    import service_crafting as SCR
    from data_weapons import PRICE, RARITIES
    from dec13_patch import key_item, key_recipes
    from dec15_content import DUNGEONS15

    recipes = []
    for d, (fa, en, lvl, stages, boss, foes, k) in DUNGEONS15.items():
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
            it["_id"] = it["item_id"] = it["_id"].replace("it_k13_", "it_k15_")
            if it["_id"] not in I.ALL:
                I.ALL[it["_id"]] = it
                I.ITEMS.append(it)
            key_ids[i] = it["_id"]
        recipes += key_recipes(d, C.DUNGEON_IDS.index(d), key_ids, k)
    SCR.RECIPES.extend(recipes)
    SCR.RECIPE_BY_ID.update({r["id"]: r for r in recipes})


def _install_items():
    from dec14_patch import _register
    from dec15_items import build_all
    _register(build_all(), shared=True)


def _install_events():
    import data_war as WR
    import data_world as W
    from dec15_content import EVENTS15, TYPES

    for key, icon, fa, en, typ, like, story_fa, story_en in EVENTS15:
        k = "d15_" + key
        if k in W.EVENTS:
            continue
        d_fa, d_en, pts, mods, win, lose = TYPES[typ]
        war = WR.WARS.get(like) or next(iter(WR.WARS.values()))
        WR.WARS[k] = war
        WR.WAR_STORY[k] = (story_fa, story_en)
        W.EVENTS[k] = {"icon": icon, "pts": dict(pts), "locs": None, "mods": dict(zip(("enemy", "drop", "xp", "coin"), mods)),
                       "mod_locs": W.HOLLOW_LOCS, "core": 1.5, "win": dict(zip(("threat", "stability"), win)),
                       "lose": dict(zip(("threat", "stability"), lose))}
        W.EVENT_KINDS.append(k)
        try:
            import admin_fa
            admin_fa.EVENT_FA[k] = fa
        except Exception:
            log.warning("dec15: no admin name for %s", k)
        for modname, attr, name, desc in (("locale_extras", "FA", fa, d_fa), ("locale_extras", "EN", en, d_en),
                                          ("locale_fa", "FA", fa, d_fa), ("locale_en", "EN", en, d_en)):
            try:
                table = getattr(__import__(modname), attr)
                table[f"ev_{k}_name"], table[f"ev_{k}_desc"] = name, desc
            except Exception:
                log.warning("dec15: no locale %s for %s", modname, k)


def page_rows(rows: list, arg: str):
    """Split the dungeon menu: (rows of one page, page, pages, other rows). Empty arg opens the page with the best unlocked dungeon."""
    dungeons = [r for r in rows if r and r[0][1] in ("dgd", "noop")]
    rest = [r for r in rows if r not in dungeons]
    pages = max(1, -(-len(dungeons) // PER_PAGE))
    if str(arg).isdigit():
        page = min(int(arg), pages - 1)
    else:
        open_idx = [i for i, r in enumerate(dungeons) if r[0][1] == "dgd"]
        page = (open_idx[-1] if open_idx else 0) // PER_PAGE
    return dungeons[page * PER_PAGE:(page + 1) * PER_PAGE], page, pages, rest


def _paged(fn):
    async def dungeons_paged(ctx, arg):
        from ui import pager
        out = await fn(ctx, arg)
        if not out.rows:
            return out
        shown, page, pages, rest = page_rows(out.rows, arg)
        bar = pager(ctx, "dgn", page, pages)
        out.rows = shown + ([bar] if bar else []) + rest
        return out
    dungeons_paged._dec15 = True
    return dungeons_paged


def _install_pager():
    """Telegram limits the size of one keyboard. handlers_combat registers 'dgn' later, so wrap the registry itself."""
    import ui

    class Registry(dict):
        def __setitem__(self, code, fn):
            if code == "dgn" and not getattr(fn, "_dec15", False):
                fn = _paged(fn)
            from dungeon_fix import wrap  # stuck-dungeon recovery on 'ba' and 'dgs'
            fn = wrap(code, fn)
            super().__setitem__(code, fn)

    old = ui.REGISTRY
    new = Registry()
    for code, fn in old.items():
        new[code] = fn

    def action(code: str):
        def deco(fn):
            new[code] = fn
            return fn
        return deco

    # modules that already did `from ui import REGISTRY / action` hold the old objects: keep the old dict and rebind
    import sys
    for mod in list(sys.modules.values()):
        if getattr(mod, "REGISTRY", None) is old:
            mod.REGISTRY = new
    ui.REGISTRY = new
    ui.action = action


def install() -> bool:
    ok = True
    for name, fn in (("pager", _install_pager), ("dungeons", _install_dungeons), ("items", _install_items), ("events", _install_events)):
        try:
            fn()
            log.info("dec15: %s installed", name)
        except Exception:
            ok = False
            log.exception("dec15: %s failed; the rest still installs", name)
    return ok
