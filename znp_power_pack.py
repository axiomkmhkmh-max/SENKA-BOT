"""Dec 15 owner round: bond power, Bankai x2, offensive Benihime, duel Hado, Nozarashi.

One hook module, installed last by dec12_patch.install(). No core file is edited: data tables are changed in place, engine knobs are
set, and a few functions are wrapped. Every number is a knob at the top of this file; each step of install() is isolated, so one
failure only switches that step off.

What it does
  1. Bond is a real damage stat. At BOND_FULL (500) bond every blow of a blade fighter deals +BOND_DMG_MAX (100%) more, through
     mods["dmg"] (abilities, Bankai and finishers included, not only the Zanjutsu part). In duels the existing duel mult_cap (3.0)
     still bounds the stack of all damage perks.
  2. Bond grows with every fight: PvE win +1 extra (service_combat already gives +1), PvE loss +1, duel win +3, duel loss +1.
     Tournament training duels, draws and duels that were not rated because of the pair cap / new accounts give nothing (anti-farming).
  3. Bankai powers x BANKAI_K (2.0): the Bankai form of every technique, second / extra ability and finisher in data_zanpakuto, and
     the Bankai / Horn phase powers of the kit blades (Zangetsu, Zanka no Tachi, Benihime) through engine_kit.refresh.
     Katen Kyokotsu's scripted Bankai acts are not scaled here.
  4. Benihime hits harder: her defensive buttons now also deal damage (a guard that hits, not a guard that waits).
  5. Duel Hado: the duel band and the per-blow share cap that dec21 lowered are raised again (see the knobs).
  6. Nozarashi (Kenpachi) is a new paid Legendary blade with a technique, a second and third ability and a finisher.
"""
import logging
import sys

log = logging.getLogger("senka.znp_power")

# ---- knobs ----------------------------------------------------------------------------------------------------------------
BOND_FULL = 500            # bond at which the damage bonus is full (the profile shows bond // 5 as a percent, so 500 = 100%)
BOND_DMG_MAX = 1.0         # +100% damage at full bond. 0 = off
BOND_PVE_WIN_EXTRA = 1     # on top of the +1 that service_combat.pve_settle already gives for a win
BOND_PVE_LOSS = 1
BOND_PVP_WIN = 3
BOND_PVP_LOSS = 1
BANKAI_K = 2.0             # Bankai powers x this. 1.0 = off
DUEL_HADO_CAP_K = 1.5      # engine.HADO_DUEL_CAP_K (dec21 had 1.0, the original was 1.5)
DUEL_HADO_LO, DUEL_HADO_HI = 1.4, 4.0   # data_misc.DUEL hado_lo / hado_hi (dec21: 0.9 / 1.8, original 1.4 / 3.2)
HADO_DUEL_HP_SHARE = 0.25  # dec21_patch.HADO_DUEL_HP_SHARE (was 0.08); 0.25 = the same cap every duel blow has
_NO_BOND_MODES = ("hog", "final_judgment", "xmas", "tower", "war")

NOZARASHI = {
    "id": "nozarashi", "tier": 4, "gate": 55, "price": 20_000_000,
    "shikai": ("نوزاراشی", "Nozarashi"), "bonus": (0.14, 0.30), "style": {"dmg": 1.20, "crit": 0.07},
    "tech": {"mult": 3.4, "pierce": 0.25, "cd": 2, "cost": 0.10, "fa": "برش وحشی", "en": "Savage Cleave"},
    "tech_bk": ("نوزاراشی: برش بی‌رحم", "Nozarashi: Merciless Cleave"),
    "b2": ("focus", "خشم نبرد", "Battle Fury", "خشم بی‌پایان", "Endless Fury"),
    "b3": {"fa": "زخم دهان‌باز", "en": "Gaping Wound", "cost": 0.12, "cd": 4, "mult": 3.0, "pierce": 0.15, "fx": "bleed",
           "bk": {"fa": "زخم بی‌پایان", "en": "Endless Wound", "mult": 6.4, "pierce": 0.30, "fx": ["bleed", "weaken"]}},
    "ult": {"fa": "نوزاراشی: برش ویرانگر", "en": "Nozarashi: Ruinous Cleave", "mult": 8.0, "pierce": 0.35, "fx": "bleed", "cd": 5,
            "bk": {"fa": "نوزاراشی: بی‌رحم‌ترین برش", "en": "Nozarashi: Merciless Cleave", "mult": 18.0, "pierce": 0.50, "fx": "bleed", "cost": 0.30}},
    "scene": ("🩸 نوزاراشی از غلاف خشمش بیرون زد؛ هر برشی که می‌خورد، {d} را یک قدم به لبه‌ی مرگ نزدیک‌تر می‌کند!",
              "🩸 Nozarashi tears free of its rage; every cut drags {d} a step closer to the edge!"),
}

_installed = False
_benihime_done = False


# ---- pure helpers (tests call these) ---------------------------------------------------------------------------------------
def bond_dmg_k(bond) -> float:
    """Damage multiplier a bond value gives: 1.0 at bond 0, 1 + BOND_DMG_MAX at BOND_FULL and beyond."""
    return 1.0 + BOND_DMG_MAX * max(0.0, min(1.0, float(bond or 0) / BOND_FULL))


def pve_bond_gain(out, dungeon) -> int:
    """Extra bond for a settled PvE fight (out = what pve_settle returned). 0 for modes that do not count."""
    if not isinstance(out, dict):
        return 0
    d = dungeon or {}
    if any(d.get(k) for k in _NO_BOND_MODES):
        return 0
    if out.get("win") is True:
        return int(BOND_PVE_WIN_EXTRA)
    if out.get("win") is False:
        return int(BOND_PVE_LOSS)
    return 0


def pvp_bond_pair(res, doc):
    """(winner_uid, loser_uid) of a settled duel that should give bond, else None."""
    if not isinstance(res, dict) or not res.get("winner") or res.get("draw"):
        return None
    if res.get("note") in ("tournament", "pair_cap", "new_account"):
        return None
    w = int(res["winner"])
    a, b = int(doc["a_uid"]), int(doc["b_uid"])
    return (w, b if w == a else a)


def _rebind(orig, new):
    """Modules that did `from x import f` hold their own copy: point them at the wrapper too."""
    for mod in list(sys.modules.values()):
        try:
            d = mod.__dict__
        except Exception:
            continue
        for k, v in list(d.items()):
            try:
                if v is orig:
                    d[k] = new
            except Exception:
                pass


async def _bond_inc(uid, n):
    if not n:
        return
    from data_zanpakuto import bond_key
    from database import col
    from service_player import get_char
    ch = await get_char(int(uid))
    if not ch:
        return
    await col("characters").update_one({"user_id": int(uid)}, {"$inc": {f"bond.{bond_key(ch)}": int(n)}})


# ---- combat hooks ----------------------------------------------------------------------------------------------------------
def _wrap_build(orig):
    async def build_player(ch, name=None):
        f = await orig(ch, name)
        try:
            if isinstance(f, dict) and not f.get("_znp_bond") and f.get("blade") and not f.get("wild"):
                from data_zanpakuto import bond_value
                k = bond_dmg_k(bond_value(ch))
                if k > 1.0:
                    f["mods"]["dmg"] = float(f["mods"].get("dmg", 1.0)) * k
                f["_znp_bond"] = True
        except Exception:
            log.exception("znp_power: bond damage failed; the fighter keeps the old numbers")
        return f
    build_player.__wrapped__ = orig
    return build_player


def _wrap_pve_settle(orig):
    async def pve_settle(doc):
        out = await orig(doc)
        try:
            n = pve_bond_gain(out, (doc or {}).get("dungeon"))
            if n:
                await _bond_inc(doc["user_id"], n)
        except Exception:
            log.exception("znp_power: PvE bond gain failed")
        return out
    pve_settle.__wrapped__ = orig
    return pve_settle


def _wrap_pvp_settle(orig):
    async def pvp_settle(doc):
        res = await orig(doc)
        try:
            pair = pvp_bond_pair(res, doc)
            if pair:
                await _bond_inc(pair[0], BOND_PVP_WIN)
                await _bond_inc(pair[1], BOND_PVP_LOSS)
        except Exception:
            log.exception("znp_power: duel bond gain failed")
        return res
    pvp_settle.__wrapped__ = orig
    return pvp_settle


def _wrap_combat(SC):
    for name, wrap in (("build_player", _wrap_build), ("pve_settle", _wrap_pve_settle), ("pvp_settle", _wrap_pvp_settle)):
        orig = getattr(SC, name)
        new = wrap(orig)
        _rebind(orig, new)
        setattr(SC, name, new)


# ---- duel Hado -------------------------------------------------------------------------------------------------------------
def _tune_hado(E):
    E.HADO_DUEL_CAP_K = DUEL_HADO_CAP_K
    E.DUEL["hado_lo"], E.DUEL["hado_hi"] = DUEL_HADO_LO, DUEL_HADO_HI
    try:
        import dec21_patch   # hado_cap() reads this module global on every blow
        dec21_patch.HADO_DUEL_HP_SHARE = HADO_DUEL_HP_SHARE
    except Exception:
        log.exception("znp_power: dec21_patch not found; the 8% Hado share cap is unchanged")


# ---- Bankai x2 -------------------------------------------------------------------------------------------------------------
def _scale_bankai_tables(Z):
    def mult(d):
        if isinstance(d, dict) and d.get("mult"):
            d["mult"] = round(float(d["mult"]) * BANKAI_K, 2)
    for spec in Z.BANKAI_TECH_KIND.values():
        mult(spec)
    for spec in Z.BANKAI_TECH_OVERRIDE.values():
        mult(spec)
    for spec in Z.BLADE_B2_KINDS.values():
        mult(spec.get("bk"))
    for spec in Z.BLADE_B2_OVERRIDE.values():
        mult(spec.get("bk"))
    for slots in Z.BLADE_EXTRA.values():
        for spec in slots.values():
            mult(spec.get("bk"))
    for spec in Z.BLADE_ULT.values():
        mult(spec.get("bk"))
    for spec in Z.BLADE_TECH_OVERRIDE.values():
        if spec.get("bk_mult"):
            spec["bk_mult"] = round(float(spec["bk_mult"]) * BANKAI_K, 2)


def _tune_benihime():
    """Benihime's guards also hit. Edits kit_benihime's phase tables in place, once, when that module is loaded."""
    global _benihime_done
    if _benihime_done:
        return
    KB = sys.modules.get("kit_benihime")
    if KB is None:
        return
    _benihime_done = True
    try:
        KB.BASE["b3"]["mult"] = 1.5
        KB.SHIKAI["bt"]["mult"] = 3.2
        KB.SHIKAI["b2"]["mult"] = 2.2
        KB.SHIKAI["b3"]["mult"] = 2.6
        KB.BANKAI["b2"]["mult"] = 3.0
        KB.BANKAI["b3"]["mult"] = 3.5
        KB.BANKAI["b3"]["bf_self"] = [{"dmg": 0.45, "def": 0.25, "t": 2}]
        KB.BANKAI["b3"]["txt"] = ("💪 ضربه‌ی همراه با +۴۵٪ حمله و +۲۵٪ دفاع (۲ نوبت).",
                                  "💪 A blow, plus +45% attack and +25% defence (2 turns).")
        KB.BANKAI["b4"]["mult"] = 4.0
    except Exception:
        log.exception("znp_power: Benihime tuning failed")


def _wrap_kit():
    """Scale the Bankai / Horn phase powers of the kit blades. engine_kit.refresh rebuilds fresh spec dicts on every call,
    so scaling right after it happens exactly once per rebuild."""
    import engine_kit as K
    orig = K.refresh
    if getattr(orig, "_znp_power", False):
        return

    def refresh(f):
        _tune_benihime()
        orig(f)
        try:
            if not K.is_kit(f) or K.phase(f) not in ("bankai", "horn"):
                return
            k = f["kit"]
            keep = {id(k.get("bt0")), id(k.get("b20"))}   # Yamamoto's own technique / second ability are not kit specs
            for slot in K.SLOTS:
                sp = f.get(slot)
                if isinstance(sp, dict) and id(sp) not in keep and sp.get("mult"):
                    sp["mult"] = round(float(sp["mult"]) * BANKAI_K, 3)
        except Exception:
            log.exception("znp_power: kit Bankai scaling failed")
    refresh._znp_power = True
    refresh.__wrapped__ = orig
    K.refresh = refresh


# ---- Nozarashi ---------------------------------------------------------------------------------------------------------------
def _add_nozarashi(Z):
    n = NOZARASHI
    bid = n["id"]
    # no "bankai" name: the source names none, so the generic Bankai line and the Shikai name are used (same as Haineko, Nejibana)
    Z.BLADE_STAGES[bid] = {"shikai": n["shikai"], "shikai_bonus": n["bonus"][0], "bankai_bonus": n["bonus"][1]}
    Z.BLADE_TIER[bid] = n["tier"]
    Z.BLADE_UNLOCK[bid] = n["gate"]
    Z.PAID_BLADES[bid] = n["price"]
    Z.BLADE_STYLE[bid] = dict(n["style"])
    Z.BLADE_TECH[bid] = "heavy"
    Z.BLADE_TECH_OVERRIDE[bid] = dict(n["tech"])
    Z.BANKAI_TECH_NAME[bid] = n["tech_bk"]
    Z.BLADE_B2[bid] = n["b2"]
    Z.BLADE_EXTRA[bid] = {"b3": {**{k: v for k, v in n["b3"].items() if k != "bk"}, "bk": dict(n["b3"]["bk"])}}
    Z.BLADE_ULT[bid] = {**{k: v for k, v in n["ult"].items() if k != "bk"}, "bk": dict(n["ult"]["bk"])}
    Z.BANKAI_SCENE[bid] = n["scene"]


def install() -> bool:
    global _installed
    if _installed:
        return False
    import data_zanpakuto as Z
    import engine as E
    import service_combat as SC
    steps = (
        ("duel hado", lambda: _tune_hado(E)),
        ("bankai tables", lambda: _scale_bankai_tables(Z)),   # before Nozarashi: its Bankai numbers are already final
        ("nozarashi", lambda: _add_nozarashi(Z)),
        ("kit bankai", _wrap_kit),
        ("bond hooks", lambda: _wrap_combat(SC)),
    )
    for name, fn in steps:
        try:
            fn()
        except Exception:
            log.exception("znp_power: %s failed; that part is off", name)
    _installed = True
    log.info("znp_power installed (bond max +%s%%, Bankai x%s, Hado share %s)", int(BOND_DMG_MAX * 100), BANKAI_K, HADO_DUEL_HP_SHARE)
    return True
