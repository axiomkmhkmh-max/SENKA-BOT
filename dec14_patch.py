"""Dec 14 mega pack hook (installed by dec12_patch.install() after dec13_patch and before dec12c_patch, so the new dungeons
get lite keys too). Data lives in data_dec14.py. Each part installs on its own; nothing renumbers an older id."""
import asyncio
import logging

from data_dec14 import ARTIFACTS14, DUNGEONS14, EVENTS14, ITEM_SETS
from dec13_patch import key_item, key_recipes, special_item

log = logging.getLogger("senka.dec14")

DIFF_I = {"normal": 0, "hard": 1, "nightmare": 2, "abyss": 3, "legendary": 4}
RARITY = ("Uncommon", "Rare", "Epic", "Legendary", "Legendary")
PRICES = (600, 2200, 7000, 24000, 38000)
PCT = {"d": (.08, .11, .14, .17, .19), "f": (.07, .10, .13, .15, .17), "c": (.05, .08, .10, .12, .14),
       "p": (.06, .08, .10, .12, .15), "l": (.05, .07, .09, .11, .13)}
STAT = {"d": ("dmg", "آسیب", "damage"), "f": ("def", "دفاع", "defence"), "c": ("crit", "شانس کریتیکال", "crit chance"),
        "p": ("xp", "تجربه", "XP"), "l": ("drop", "نرخ دراپ", "drop rate")}
_tasks = set()


def item_effect(kind: str, i: int, s: int):
    """-> (effect, desc en, desc fa) for one item of difficulty index i in collection s (0..3)."""
    if kind == "x":
        n = (250, 700, 1500, 3000, 5000)[i] + 50 * s
        return {"type": "xp", "amount": n}, f"+{n} instant XP.", f"{n} تجربه‌ی فوری."
    if kind == "b":
        n = (15, 30, 50, 80, 110)[i] + 2 * s
        return {"type": "bond", "amount": n}, f"+{n} bond with your blade.", f"+{n} پیوند با تیغه."
    if kind == "k":
        m = (60, 75, 90, 105, 120)[i] + 5 * s
        return ({"type": "konpaku", "minutes": m}, f"One extra Konpaku life in duels for {m} min.",
                f"یک جان کونپاکوی اضافه در دوئل تا {m} دقیقه.")
    stat, fa, en = STAT[kind]
    pct, m = PCT[kind][i], 45 + 15 * i + 5 * s
    p = round(pct * 100)
    return ({"type": "buff", "stat": stat, "pct": pct, "minutes": m}, f"+{p}% {en} for {m} min.", f"+{p}٪ {fa} تا {m} دقیقه.")


def build_items() -> list:
    """[(difficulty, item)] with ids it_d201..it_d300."""
    out, n, seen = [], 200, {}
    for diff, f_fa, f_en, rows in ITEM_SETS:
        i, s = DIFF_I[diff], seen.get(diff, 0)
        seen[diff] = s + 1
        rar = "Mythic" if diff == "legendary" and s == 3 else RARITY[i]
        for kind, en, fa in rows:
            n += 1
            eff, d_en, d_fa = item_effect(kind, i, s)
            price = PRICES[i] * (2 if rar == "Mythic" else 1)
            out.append((diff, special_item(n, diff, rar, en, fa, f"{d_en} {f_en}", f"{d_fa} {f_fa}", eff, price)))
    return out


def _install_dungeons():
    import data_crafting as C
    import data_items as I
    import data_races as R
    import service_crafting as SCR
    from data_weapons import PRICE, RARITIES

    recipes = []
    for d, (fa, en, lvl, stages, boss, foes, k) in DUNGEONS14.items():
        if d in R.DUNGEONS:
            continue
        R.DUNGEONS[d] = {"fa": fa, "en": en, "level": lvl, "stages": stages}
        R.DUNGEON_ENEMIES[d] = {"race": None, "boss": boss, "enemies": foes}
        for lst in {id(I.DUNGEON_IDS): I.DUNGEON_IDS, id(C.DUNGEON_IDS): C.DUNGEON_IDS}.values():
            if d not in lst:
                lst.append(d)
        C._KEY_COST_K[d] = k
        ids = {}
        for i in range(5):
            it = key_item(d, fa, en, i, PRICE, RARITIES)
            I.ALL[it["_id"]] = it
            I.ITEMS.append(it)
            ids[i] = it["_id"]
        recipes += key_recipes(d, C.DUNGEON_IDS.index(d), ids, k)
    SCR.RECIPES.extend(recipes)
    SCR.RECIPE_BY_ID.update({r["id"]: r for r in recipes})


def _install_items():
    import data_items as I
    for diff, it in build_items():
        if it["_id"] in I.ALL:
            continue
        I.ITEMS.append(it)
        I.ALL[it["_id"]] = it
        I.DG_SPECIAL[diff].append(it["_id"])


def _install_events():
    import data_war as WR
    import data_world as W
    for k, (icon, fa, en, d_fa, d_en, story, pts, mods, win, side) in EVENTS14.items():
        if k in W.EVENTS:
            continue
        threat, stab = win
        W.EVENTS[k] = {"icon": icon, "pts": dict(pts), "locs": None, "mods": dict(zip(("enemy", "drop", "xp", "coin"), mods)),
                       "mod_locs": W.HOLLOW_LOCS if side == "h" else None, "core": 1.5,
                       "win": {"threat": float(threat), "stability": float(stab)},
                       "lose": {"threat": float(-threat), "stability": float(-stab)}}
        if k not in W.EVENT_KINDS:
            W.EVENT_KINDS.append(k)
        foes = ("hollow", "arrancar") if side == "h" else ("quincy", "hollow")
        WR.WARS[k] = ("aizen", "gotei", foes, ("shinigami", "visored"))
        WR.WAR_STORY[k] = (story, d_en)
        try:
            import admin_fa
            admin_fa.EVENT_FA[k] = fa
        except Exception:
            log.warning("dec14: no admin name for %s", k)
        for modname, attr, name, desc in (("locale_extras", "FA", fa, d_fa), ("locale_extras", "EN", en, d_en),
                                          ("locale_fa", "FA", fa, d_fa), ("locale_en", "EN", en, d_en)):
            try:
                table = getattr(__import__(modname), attr)
                table[f"ev_{k}_name"], table[f"ev_{k}_desc"] = name, desc
            except Exception:
                pass


def _install_artifacts():
    import data_artifacts as A
    for key, icon, en, fa, tier, bonus, extra, lore_fa, lore_en in ARTIFACTS14:
        aid = "art_" + key
        if aid in A.ART_BY_ID:
            continue
        art = {"_id": aid, "icon": icon, "name_en": en, "name_fa": fa, "lore_en": lore_en, "lore_fa": lore_fa,
               "bonus": dict(bonus), "tier": tier, "cap": A.TIERS[tier]["cap"]}
        if extra:
            art["effect"] = {"kind": "extra", "extra": dict(extra)}
            A.ARTIFACT_EFFECT_TEXT[aid] = A._extra_text(extra)
        A.ARTIFACTS.append(art)
        A.ART_BY_ID[aid] = art
        A.TIER_OF[aid] = tier


def _seed_artifacts():
    """main.seed() ran before this hook, so the new artifacts still need their database rows (needed to ever drop)."""
    import service_drops as SD
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        log.warning("dec14: no event loop, artifacts will be seeded on the next art_seed")
        return
    task = loop.create_task(SD.art_seed())
    _tasks.add(task)
    task.add_done_callback(lambda t: (_tasks.discard(t), t.exception() and log.error("dec14: art seed failed: %s", t.exception())))


def install() -> bool:
    ok = True
    for name, fn in (("dungeons", _install_dungeons), ("special items", _install_items), ("events", _install_events),
                     ("artifacts", _install_artifacts), ("artifact seed", _seed_artifacts)):
        try:
            fn()
            log.info("dec14: %s installed", name)
        except Exception:
            ok = False
            log.exception("dec14: %s failed; the rest still installs", name)
    return ok
