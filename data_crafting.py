"""Item roles (pure, data-driven): material groups, recipes, relic / cosmetic / pet / book effects,
evolution requirements and the single `player_bonus` aggregator used by combat, XP and drops.

Every number that matters is either read from the item's own `effect` field or from GAME_DEFAULTS."""
import time

from data_artifacts import ART_BY_ID as _ART_BY_ID
from data_bleach import division_bonus
from data_races import LEVEL_GATES, LOCATIONS, RACES
from data_weapons import RARITIES

# frozen on purpose: relic ids are generated from this order, so new locations must never shift it
LOC_IDS = ["soul_society", "seireitei", "rukongai", "karakura", "hueco_mundo", "las_noches", "dangai", "wandenreich",
           "royal_palace", "soul_king", "valley_screams"]

# ---- materials -----------------------------------------------------------------------------
MAT_KINDS = ["reishi", "sekkiseki", "bone", "thread", "fang", "cloth", "mask", "ribbon", "ore", "dust"]
MAT_GROUP = {"reishi": "reishi", "dust": "reishi", "thread": "spirit", "ribbon": "spirit", "cloth": "spirit",
             "sekkiseki": "hard", "bone": "hard", "fang": "hard", "mask": "hard", "ore": "hard"}
GROUPS = ("reishi", "spirit", "hard", "any")

# ---- relics --------------------------------------------------------------------------------------
RELIC_KINDS = ["xp_loc", "drop", "coin", "calm", "stab"]
RELIC_BASE = {"xp_loc": 0.06, "drop": 0.04, "coin": 0.05, "calm": 0.20, "stab": 0.03}


def relic_effect(i: int, tier: int) -> dict:
    kind = RELIC_KINDS[i % 5]
    v = round(RELIC_BASE[kind] * (1 + tier * 0.5), 4)
    return {"type": "relic", "kind": kind, "loc": LOC_IDS[(i // 5) % len(LOC_IDS)] if kind == "xp_loc" else None, "v": v}


# ---- cosmetics ------------------------------------------------------------------------------------------
COSMETIC_SLOTS = ["trail", "aura", "banner", "aura", "trail"]  # by noun order in data_items
COSMETIC_ICONS = {"aura": ["✨", "💠", "🔆", "🌟", "💫", "🔱", "☄️", "🌈"],
                  "trail": ["🌙", "🌸", "🍃", "❄️", "🔥", "⚡", "🌊", "🪷"],
                  "banner": ["🚩", "🏴", "🎌", "⚜️", "🔰", "🛡️", "⚔️", "🏯"]}


def cosmetic_effect(i: int, tier: int) -> dict:
    slot = COSMETIC_SLOTS[(i // 16) % 5]
    return {"type": "cosmetic", "slot": slot, "icon": COSMETIC_ICONS[slot][(i % 16) // 2], "fame": tier + 1}


# ---- pets: species index -> (role, bonus per tier step) -----------------------------------------------------
PET_ROLES = {0: ("luck", 0.015), 1: ("regen", 0.006), 2: ("dmg", 0.010), 3: ("def", 0.010), 4: ("hunt", 0.020), 5: ("crit", 0.004)}

# ---- books -------------------------------------------------------------------------------------------------------
BOOK_BUFFS = ["dmg", "def", "crit", "xp", "drop"]


def book_effect(i: int, tier: int) -> dict:
    m = i % 4
    if m == 0:
        return {"type": "xp", "amount": 150 * (tier + 1) ** 2}
    if m == 1:
        stat = BOOK_BUFFS[(i // 4) % 5]
        return {"type": "buff", "stat": stat, "pct": round((0.02 if stat == "crit" else 0.04) + (0.01 if stat == "crit" else 0.02) * tier, 3),
                "minutes": 30 + 15 * tier}
    if m == 2:
        return {"type": "kido_book", "branch": "had" if (i // 4) % 2 == 0 else "bak", "cap": 8 + tier * 12}
    return {"type": "bond", "amount": 20 * (tier + 1)}


# ---- evolution ----------------------------------------------------------------------------------------------------------
EVO_REQ = {1: (1, 0), 2: (2, 1), 3: (3, 2), 4: (4, 3)}  # stage -> (item count, min rarity index)
EVO_KINDS = ["hogyoku", "vasto", "ginto"]


def evo_gate_stage(race: str, level: int) -> int:
    n = len(RACES[race]["evo"])
    idx = 0
    for i, gate in enumerate(LEVEL_GATES[:n]):
        if level >= gate:
            idx = i
    return idx


def evo_stage(ch: dict) -> int:
    """Evolution stage (0..4). Only an evolution trial raises it, so the race title rises only through evolution.
    A character the one-time pin (service_migrate_rework) has not reached yet keeps the title it had by level."""
    ev = ch.get("evo")
    if ev is None:
        from service_migrate_rework import legacy_evo_stage
        return legacy_evo_stage(ch["race"], int(ch.get("level", 1)))
    return max(0, min(len(RACES[ch["race"]]["evo"]) - 1, int(ev)))


def evo_next(ch: dict):
    """(stage, level_gate, need_count, min_rarity_idx) of the next trial, or None."""
    s = evo_stage(ch) + 1
    if s >= len(RACES[ch["race"]]["evo"]) or s not in EVO_REQ:
        return None
    return s, LEVEL_GATES[s], EVO_REQ[s][0], EVO_REQ[s][1]


def race_title_ev(race: str, level: int, evo, lang: str) -> str:
    stage = evo_stage({"race": race, "level": level, "evo": evo})
    return RACES[race]["evo"][stage][0 if lang == "fa" else 1]


# ---- forge value of a material (rarer = worth more units) -----------------------------------------------------------------
def forge_value(rarity: str) -> int:
    return 1 + RARITIES.index(rarity) // 2


# ---- recipes -------------------------------------------------------------------------------------------------------------------
TEMPER_CHANCE = [100, 90, 75, 60, 45]
DUNGEON_IDS = ["trial", "hollow_den", "menos_forest", "noches_depths", "quincy_fort", "palace_trial", "dangai_rift",
               "academy_exam", "urahara_pit", "senzaikyu_tower", "maggot_nest", "muken",
               "clinic_nightwatch", "visored_gauntlet", "srdi_lab", "schatten_depths",
               "karakura_midnight", "captains_trial", "jigoku_pit", "hogyoku_vault",
               "riverbank_vigil", "bount_labyrinth", "precipice_run", "zero_trial", "rukongai_sewers", "fullbring_nexus", "sokyoku_execution", "hueco_sands", "espada_arena",
               "valley_depths", "zanpakuto_graveyard", "inverted_palace", "silbern_ruins", "soulking_heart", "beyond_reioukyuu",
               "eleventh_arena", "kuchiki_archive", "fake_karakura_rift", "bankai_dojo", "vasto_lair", "final_trial_gate", "mirror_labyrinth", "hell_ninth_gate", "wahrwelt", "sokyoku_ashes", "silent_garganta", "first_gotei",
               "royal_archive", "shattered_muken", "garganta_maw", "wandenreich_catacombs", "soulking_abyss", "primordial_hollow"]
# key recipe price multiplier per dungeon (old dungeons keep their index-based price; new ones are priced by level)
_KEY_COST_K = {"academy_exam": 1, "urahara_pit": 2, "senzaikyu_tower": 3, "maggot_nest": 4, "muken": 7,
               "clinic_nightwatch": 1, "visored_gauntlet": 4, "srdi_lab": 5, "schatten_depths": 8,
               "karakura_midnight": 1, "captains_trial": 4, "jigoku_pit": 7, "hogyoku_vault": 10,
               "riverbank_vigil": 1, "bount_labyrinth": 2, "precipice_run": 5, "zero_trial": 9,
               "rukongai_sewers": 2, "fullbring_nexus": 4, "sokyoku_execution": 7, "hueco_sands": 6, "espada_arena": 11,
               "valley_depths": 12, "zanpakuto_graveyard": 14, "inverted_palace": 16, "silbern_ruins": 17, "soulking_heart": 22, "beyond_reioukyuu": 26,
               "eleventh_arena": 3, "kuchiki_archive": 5, "fake_karakura_rift": 8, "bankai_dojo": 11, "vasto_lair": 15, "final_trial_gate": 20, "mirror_labyrinth": 18, "hell_ninth_gate": 24, "wahrwelt": 30, "sokyoku_ashes": 10, "silent_garganta": 22, "first_gotei": 26,
               "royal_archive": 24, "shattered_muken": 28, "garganta_maw": 30,
               "wandenreich_catacombs": 32, "soulking_abyss": 36, "primordial_hollow": 40}
DIFFS = ["normal", "hard", "nightmare", "abyss", "legendary"]


def _fits(it: dict, req: dict) -> bool:
    if it.get("category") != req.get("cat", "material"):
        return False
    if RARITIES.index(it["rarity"]) < req.get("t", 0):
        return False
    g = req.get("g", "any")
    return g == "any" or (it.get("effect") or {}).get("group") == g


def plan_inputs(inputs: list, items: dict, catalog: dict):
    """Pick the cheapest owned items that satisfy every requirement. Returns {item_id: qty} or None."""
    left = {i: q for i, q in items.items() if q > 0 and i in catalog}
    plan = {}
    for req in sorted(inputs, key=lambda r: (-r.get("t", 0), r.get("g", "any") == "any")):
        need = int(req["n"])
        cands = sorted((i for i in left if _fits(catalog[i], req)),
                       key=lambda i: (RARITIES.index(catalog[i]["rarity"]), catalog[i]["base_price"], i))
        for i in cands:
            if need <= 0:
                break
            take = min(left[i], need)
            left[i] -= take
            plan[i] = plan.get(i, 0) + take
            need -= take
        if need > 0:
            return None
    return plan


def _first(catalog: dict, pred):
    return next((i for i, x in catalog.items() if pred(x)), None)


def build_recipes(catalog: dict) -> list:
    """Data-driven recipe table: potions and dungeon keys (armor tempering uses `temper_recipe`)."""
    out = []
    for t in range(4):
        for kind, grp in (("hp", "spirit"), ("reiatsu", "reishi")):
            etype = "buff" if kind == "hp" else kind   # "hp" slot = defense potion (healing potions were removed)
            oid = _first(catalog, lambda x, t=t, etype=etype: x.get("category") == "potion" and (x.get("effect") or {}).get("type") == etype
                         and (etype != "buff" or (x.get("effect") or {}).get("stat") == "def") and x["rarity"] == RARITIES[t])
            if oid:
                out.append({"id": f"pot_{kind}_{t}", "type": "potion", "out": oid, "coins": max(10, int(catalog[oid]["base_price"] * 0.5)),
                            "in": [{"g": grp, "n": 2, "t": 0}, {"g": "any", "n": 1 + t, "t": t}]})
    for d_i, d in enumerate(DUNGEON_IDS):
        for idx in range(1, 5):
            diff = DIFFS[idx]
            oid = _first(catalog, lambda x, d=d, diff=diff: (x.get("effect") or {}).get("type") == "key"
                         and x["effect"]["dungeon"] == d and x["effect"]["diff"] == diff)
            if oid:
                out.append({"id": f"key_{d}_{idx}", "type": "key", "out": oid, "dungeon": d, "diff": diff,
                            "coins": 300 * idx * _KEY_COST_K.get(d, d_i + 1),
                            "in": [{"g": "hard", "n": 3 * idx, "t": 0}, {"g": "any", "n": 2 * idx, "t": idx}]})
    return out


def temper_recipe(plus: int, armor_item: dict) -> dict:
    return {"id": f"temper_{plus + 1}", "type": "temper", "chance": TEMPER_CHANCE[min(plus, len(TEMPER_CHANCE) - 1)],
            "coins": max(20, int(armor_item["base_price"] * 0.15 * (plus + 1))),
            "in": [{"g": "hard", "n": 2 + plus, "t": min(plus, 2)}, {"g": "spirit", "n": 2, "t": 0}]}


def temper_def(base_def: float, plus: int, st: dict) -> float:
    return base_def * (1 + float(st["temper_def_pct"]) * plus)


# ---- the single aggregator ------------------------------------------------------------------------------------------------------------
def active_buffs(ch: dict, now: float = None) -> dict:
    now = now or time.time()
    return {k: v for k, v in (ch.get("buffs") or {}).items() if v.get("until", 0) > now}


def fame(ch: dict, catalog: dict) -> int:
    return sum((catalog.get(i, {}).get("effect") or {}).get("fame", 0) for i in (ch.get("cosmetics") or {}).values() if i)


def cosmetic_tag(ch: dict, catalog: dict) -> str:
    c = ch.get("cosmetics") or {}
    from data_extras import seat_icon
    return "".join((catalog.get(c.get(s) or "", {}).get("effect") or {}).get("icon", "") for s in ("aura", "trail", "banner")) + seat_icon(ch.get("seat", 0))


def tagged_name(ch: dict, catalog: dict) -> str:
    tag = cosmetic_tag(ch, catalog)
    return f"{tag} {ch['name']}" if tag else ch["name"]


KIDO_COLLECTION_FREE = 3                                   # the starting spells do not count
KIDO_COLLECTION_PER = {"dmg": 0.0004, "def": 0.0004, "crit": 0.0001}   # per learned Hadō / Bakudō beyond the free ones
KIDO_COLLECTION_MAX = {"dmg": 0.08, "def": 0.08, "crit": 0.02}         # all 198 spells: +7.9% damage, +7.9% defence, +2% crit


def kido_collection_bonus(ch: dict) -> dict:
    """Kidō collection: every learned Hadō / Bakudō adds a little damage, defence and crit chance (capped)."""
    k = ch.get("kido") or {}
    n = max(0, len(set(k.get("had") or [])) + len(set(k.get("bak") or [])) - KIDO_COLLECTION_FREE)
    return {key: round(min(KIDO_COLLECTION_MAX[key], n * per), 5) for key, per in KIDO_COLLECTION_PER.items()}


def player_bonus(ch: dict, catalog: dict, st: dict, now: float = None) -> dict:
    """Everything equipment-like adds, as plain numbers. Caps keep stacking sane."""
    b = {"dmg": 0.0, "def": 0.0, "crit": 0.0, "regen": 0.0, "xp": 0.0, "drop": 0.0, "coin": 0.0, "hunt": 0.0, "calm": 0.0, "stab": 0.0}
    k_r, k_p = float(st["relic_k"]), float(st["pet_k"])
    # evolution bonuses are race-specific now (data_evolution, applied in service_combat.build_player)
    pets = ch.get("pets") or []
    if pets:
        role, per = PET_ROLES.get(pets[0]["sp"] % len(PET_ROLES), ("dmg", 0.01))
        from service_economy import MOON_SP  # the exclusive Moon Sovereign Cub (data_moon_raid.PET_ROLE) beats the common companions
        if pets[0]["sp"] == MOON_SP:
            from data_moon_raid import PET_ROLE
            role, per = PET_ROLE
        b[{"luck": "drop"}.get(role, role)] += per * (pets[0]["tier"] + 1) * k_p
    from effects import relic_slots
    for rid in list(dict.fromkeys(ch.get("relics") or []))[: relic_slots(int(ch.get("level", 1)), st)]:  # distinct; levels scale
        e = (catalog.get(rid) or {}).get("effect") or {}
        if e.get("type") != "relic":
            continue
        lvl = int((ch.get("relic_lvl") or {}).get(rid, 1))
        kind, v = e["kind"], e["v"] * k_r * (1.0 + 0.5 * max(0, lvl - 1))
        if kind == "xp_loc":
            if ch.get("location") == e.get("loc"):
                b["xp"] += v
        else:
            b[kind] += v
    for kind, v in kido_collection_bonus(ch).items():  # Kidō collection
        b[kind] += v
    from data_skins import skin_bonus  # the equipped skin: small useful passives (xp / coin / drop / calm / stab), never damage
    for kind, v in skin_bonus(ch).items():
        if kind in b:
            b[kind] += v
    from data_moon_raid import title_bonus  # the equipped Moon title (a Mythic title; one at a time)
    for kind, v in title_bonus(ch).items():
        if kind in b:
            b[kind] += v
    art = (_ART_BY_ID.get(ch.get("artifact") or "") or {}).get("bonus") or {}
    for kind, v in art.items():
        if kind in b:
            b[kind] += v * float(st.get("art_k", 1.0))
    if ch.get("kenpachi_art"):  # Battle Rank: the Kenpachi artifact, on top of any other artifact, forever
        from data_battlerank import KENPACHI_ART
        for kind, v in KENPACHI_ART["bonus"].items():
            b[kind] += v
    if ch.get("hogyoku"):  # --- NEW BLEACH VIRAL SYSTEM ---
        from data_artifacts import HOGYOKU
        for kind, v in HOGYOKU["bonus"].items():
            b[kind] += v
    for kind, v in division_bonus(ch).items():  # Gotei division / Espada number / Wandenreich order
        if kind in b:
            b[kind] += v * float(st.get("div_k", 1.0))
    b["xp"] += min(float(st["cosmetic_fame_cap"]), fame(ch, catalog) * float(st["cosmetic_fame_xp"]))
    for key, buf in active_buffs(ch, now).items():
        if key in b:
            b[key] += buf["pct"]
    for key, v in (ch.get("inner2") or {}).items():  # Inner World 2: small permanent pure bonuses (capped per path)
        if key in b:
            b[key] += float(v)
    # Living World passive trait: one selected specialization, deliberately small and mutually exclusive.
    trait_bonus = {
        "duelist": ("dmg", 0.02),
        "guardian": ("def", 0.02),
        "focus": ("crit", 0.015),
    }.get(ch.get("living_trait"))
    if trait_bonus:
        b[trait_bonus[0]] += trait_bonus[1]
    for k in ("xp", "drop", "coin", "dmg", "def"):
        b[k] = min(b[k], 0.60)
    b["calm"] = min(b["calm"], 1.0)
    return b
