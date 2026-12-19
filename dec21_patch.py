"""Dec 14: owner balance requests (duel Hadō, Zanpakutō damage follows Reiatsu, Katen, Benihime, Zangetsu, menu label).

One hook module, installed last by dec12_patch.install(). Nothing in a core file is edited: engine knobs are set, data tables are
adjusted in place, and three engine functions are wrapped. Every number is a knob at the top of this file.

What it does
  1. Duel Hadō. A Hadō may no longer pass the normal duel blow cap (HADO_DUEL_CAP_K 1.5 -> 1.0) and the "worth lo..hi plain blows"
     band is lower (hado_lo 1.4 -> 0.9, hado_hi 3.2 -> 1.8). A caster with big Kidō was dealing millions in a duel.
     Dec 15: that was still not enough (the cap follows the x5 duel HP pool), so every Hadō blow in a duel is now ALSO capped at
     HADO_DUEL_HP_SHARE (8%) of the target's max HP, whatever the caster's Kidō. Outside duels: unchanged.
  2. Blade abilities follow REIATSU. A blade technique / second ability / extra ability (engine kind "bt") used the race's own
     stat (Shinigami: Kidō, 70%). So Reiatsu did nothing for a Zanpakutō and Kidō did. Now they use 30% Zanjutsu + 70% Reiatsu
     (BLADE_MIX), the same share as before, only the stat changed. The finishers (kind "tech") already used Zanjutsu + Reiatsu.
  3. Katen Kyōkotsu hits harder: every "bt" blow of the blade (technique, abilities, Bankai acts, Daruma) x KATEN_DAMAGE_K
     (Dec 15: 2.2 -> 5.5, owner request "very heavy").
  4. Benihime: stronger technique, Bankai technique, finisher and extra abilities, and her Bankai heals BENIHIME_BANKAI_REGEN of the
     HP pool at the start of each of her turns (the "Master of Reconstruction" passive of the design text; Dec 15 owner request: raised 5% -> 8%).
  5. Zangetsu is a Mythic blade: better Shikai / Bankai bonus and style, a stronger technique, Bankai technique and finisher
     (Dec 15: numbers raised again; the "fate" comeback is in kit_zangetsu_mythic.py).
  6. Zanka no Tachi's Bankai may take up to ZAN_BANKAI_HIT_CAP of the target's HP in one duel blow (was 0.50).
  7. The main-menu button said "Shinigami Record" for every race. It now says "My Record". (Dec 15: the first fix only patched the
     locale modules; the merged tables in i18n.LOCALES that the bot really reads were never touched, so players still saw the old label.)
  8. Dec 15: kyoka_patch.install() (Aizen's design text: Shikai length, passive, Master of Illusions).

NOT done here (needs the owner's answer first): Hadō "percent" wording, Shinji's Bankai text (cut off).
"""
import logging
import sys

log = logging.getLogger("senka.dec21")

# ---- knobs --------------------------------------------------------------------------------------------------------------
DUEL_HADO_CAP_K = 1.0            # engine.HADO_DUEL_CAP_K (the Dec 21 baseline)
DUEL_HADO_LO, DUEL_HADO_HI = 0.9, 1.8   # data_misc.DUEL hado_lo / hado_hi
HADO_DUEL_HP_SHARE = 0.08        # Dec 21 baseline: one Hadō blow in a duel never takes more than this share of the target's max HP
ZAN_BANKAI_HIT_CAP = 0.65        # data_misc.DUEL bankai_hit_cap (was 0.50); only Zanka no Tachi's Bankai uses it
BLADE_MIX = {"zanjutsu": 0.30, "reiatsu": 0.70}   # stat part of every blade "bt" blow (ability share 70% as before)
KATEN_DAMAGE_K = 5.5
BENIHIME_BANKAI_REGEN = 0.08     # share of the (old-scale) HP pool per own turn while Benihime's Bankai is open (design text 5%, owner asked for more)
LABEL_FA, LABEL_EN = "👤 پرونده‌ی من", "👤 My Record"
_OLD_LABELS = ("👤 پرونده‌ی شینیگامی", "👤 Shinigami Record")
_installed = False


# ---- pure helpers (tests call these) ---------------------------------------------------------------------------------------
def blade_src(att: dict, kw: dict, args: tuple):
    """The `src` a blade blow should use, or None to leave the engine's choice alone."""
    if kw.get("src") is not None or len(args) >= 4:   # an explicit src (Kyōka, finishers) is never replaced
        return None
    if not att.get("blade") or att.get("wild"):
        return None
    import engine as E
    return {"mix": dict(BLADE_MIX), "lvl": E.ABILITY_LEVEL_W}


def hado_cap(target_max_hp) -> int:
    """The most one Hadō blow may take from a target in a duel."""
    return max(1, int(float(target_max_hp) * HADO_DUEL_HP_SHARE))


def _wrap_deal(orig):
    def _deal(state, side, power, rng, ev, kind="atk", *a, **kw):
        if kind == "bt":
            att = state[side]
            if att.get("blade") == "katen_kyokotsu":
                power = power * KATEN_DAMAGE_K
            src = blade_src(att, kw, a)
            if src is not None:
                kw["src"] = src
        return orig(state, side, power, rng, ev, kind, *a, **kw)
    _deal.__wrapped__ = orig
    return _deal


def _wrap_apply(orig):
    """engine._apply(state, side, dmg, crit, rng, ev, kind, procs): cap a Hadō blow in a duel at HADO_DUEL_HP_SHARE of the target."""
    def _apply(state, side, dmg, crit, rng, ev, kind, procs, *a, **kw):
        if kind == "hado" and state.get("duel"):
            dfn = state["b" if side == "a" else "a"]
            import sys
            runtime_share = float(getattr(sys.modules.get("engine"), "HADO_DUEL_HP_SHARE", HADO_DUEL_HP_SHARE))
            dmg = min(int(dmg), max(1, int(float(dfn.get("max_hp", 1)) * runtime_share)))
        return orig(state, side, dmg, crit, rng, ev, kind, procs, *a, **kw)
    _apply.__wrapped__ = orig
    return _apply


def _wrap_start_turn(orig, E):
    def start_turn(state, rng):
        res = orig(state, rng)
        try:
            f = state[state["cur"]]
            if (f.get("blade") == "benihime" and (f.get("form") or {}).get("on") == 2 and 0 < f["hp"] < f["max_hp"]
                    and not state.get("done") and not E.bhas(f, "noregen")):
                h = min(f["max_hp"] - f["hp"], max(1, int(E._hb(f) * BENIHIME_BANKAI_REGEN)))
                f["hp"] += h
                if isinstance(res, tuple) and res and isinstance(res[0], list):
                    res[0].append({"k": "heal", "a": f["name"], "n": h})
        except Exception:
            log.exception("dec21 Benihime regen failed")
        return res
    start_turn.__wrapped__ = orig
    return start_turn


def _rebind(orig, new):
    """Modules that did `from engine import X` hold their own copy of the function: point them at the wrapper too."""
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


# ---- data tuning ---------------------------------------------------------------------------------------------------------
def _tune_duel(E):
    E.HADO_DUEL_CAP_K = DUEL_HADO_CAP_K
    E.DUEL["hado_lo"], E.DUEL["hado_hi"] = DUEL_HADO_LO, DUEL_HADO_HI
    E.DUEL["bankai_hit_cap"] = max(float(E.DUEL.get("bankai_hit_cap", 0.5)), ZAN_BANKAI_HIT_CAP)


def _tune_blades(Z):
    # Zangetsu: Mythic, a real kit ("the blade that changes fate": Dec 15 numbers raised again).
    # The technique is "twin" (two cuts), so the numbers are per cut.
    Z.BLADE_TIER["zangetsu"] = 5
    Z.BLADE_STAGES["zangetsu"].update(shikai_bonus=0.15, bankai_bonus=0.35)
    Z.BLADE_STYLE["zangetsu"] = {"dmg": 1.25, "crit": 0.08}
    Z.BLADE_TECH_OVERRIDE["zangetsu"] = {"mult": 2.8, "cd": 2}
    Z.BANKAI_TECH_OVERRIDE["zangetsu"] = {"mult": 4.0, "fx": ["bleed", "weaken"]}
    Z.BLADE_ULT["zangetsu"] = {"fa": "گتسوگا تنشو", "en": "Getsuga Tenshō", "mult": 12.0, "pierce": 0.50, "buff": (2, 1.45), "cd": 5,
                               "bk": {"fa": "تنسا زانگتسو: گتسوگا حقیقی", "en": "Tensa Zangetsu: True Getsuga", "mult": 16.5,
                                      "pierce": 0.60, "buff": (3, 1.70), "cost": 0.28}}
    # Benihime: harder hitting, tactical (barrier + mend + control), Bankai heals every turn (see _wrap_start_turn)
    Z.BLADE_TECH_OVERRIDE["benihime"].update(mult=4.2, pierce=0.50, bk_mult=1.5)
    Z.BLADE_ULT["benihime"].update(mult=4.2)
    Z.BLADE_ULT["benihime"]["bk"].update(mult=6.5, pierce=0.50, shield=0.75, heal=0.35)
    Z.BLADE_EXTRA["benihime"]["b3"]["bk"].update(mult=4.2, pierce=0.30)
    Z.BLADE_EXTRA["benihime"]["b4"]["bk"].update(heal=0.30)


def _fix_label():
    """Replace the hard-coded 'Shinigami Record' menu label in every locale table that holds it.
    Returns the number of tables fixed among the module-level ones (the merged i18n.LOCALES tables are fixed too, not counted)."""
    n = 0
    for mod in list(sys.modules.values()):
        try:
            d = mod.__dict__
        except Exception:
            continue
        for v in list(d.values()):
            if isinstance(v, dict) and v.get("m_prof") in _OLD_LABELS:
                v["m_prof"] = LABEL_FA if v["m_prof"] == _OLD_LABELS[0] else LABEL_EN
                n += 1
    try:   # the bot reads i18n.LOCALES: a merged COPY of the locale tables, which the loop above never reaches
        import i18n
        for table in i18n.LOCALES.values():
            if isinstance(table, dict) and table.get("m_prof") in _OLD_LABELS:
                table["m_prof"] = LABEL_FA if table["m_prof"] == _OLD_LABELS[0] else LABEL_EN
    except Exception:
        log.exception("dec21 could not fix i18n.LOCALES labels")
    return n


def install() -> bool:
    global _installed
    if _installed:
        return False
    import engine as E
    import data_zanpakuto as Z
    _tune_duel(E)
    _tune_blades(Z)
    orig_deal = E._deal
    new_deal = _wrap_deal(orig_deal)
    _rebind(orig_deal, new_deal)
    E._deal = new_deal
    orig_apply = E._apply
    new_apply = _wrap_apply(orig_apply)
    _rebind(orig_apply, new_apply)
    E._apply = new_apply
    orig_st = E.start_turn
    new_st = _wrap_start_turn(orig_st, E)
    _rebind(orig_st, new_st)
    E.start_turn = new_st
    try:   # Dec 15: Aizen / Kyōka Suigetsu (installed after the wrappers above, so it wraps them)
        import kyoka_patch
        kyoka_patch.install()
    except Exception:
        log.exception("kyoka patch failed")
    labels = _fix_label()
    _installed = True
    log.info("dec21 installed (menu labels fixed: %s)", labels)
    return True
