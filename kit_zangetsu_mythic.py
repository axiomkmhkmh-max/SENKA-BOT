"""Zangetsu, Mythic rework (Dec 15, owner: "a strong rework, mythic, because it is the blade that changes fate").

Imported at the end of kit_patch.py. Two things on top of engine_kit's Zangetsu kit:
  1. every Zangetsu power hits harder: ZG_POWER 1.2 -> ZG_POWER_NEW;
  2. "Rewrite Fate": once per fight, at the start of Ichigo's own turn, if his HP is under FATE_HP of the pool he mends
     FATE_HEAL of it and gets +FATE_DMG attack and FATE_RED less damage for 2 turns. A comeback, not an immortality button.
"""
import engine_kit as K

ZG_POWER_NEW = 1.5
FATE_HP = 0.25
FATE_HEAL = 0.40
FATE_DMG = 0.25
FATE_RED = 0.30

K.ZG_POWER = ZG_POWER_NEW
_turn = K.turn_start


def turn_start(state, side, rng, ev):
    _turn(state, side, rng, ev)
    f = state[side]
    if (f.get("kit") or {}).get("id") != "zangetsu" or f["hp"] <= 0:
        return
    E = K._E()
    x = E._x(f)
    if x.get("fate") or f["hp"] >= f["max_hp"] * FATE_HP:
        return
    x["fate"] = 1
    if not E.bhas(f, "noregen"):
        h = min(f["max_hp"] - f["hp"], int(E._hb(f) * FATE_HEAL))
        if h > 0:
            f["hp"] += h
            ev.append({"k": "heal", "a": f["name"], "n": h})
    E.add_bf(f, {"dmg": FATE_DMG, "red": FATE_RED, "t": 2}, side, "kit_fate")
    K.text(ev, f["name"], "🌌 زنگتسو سرنوشت رو بازنویسی کرد! ایچیگو دوباره برخاست: HP برگشت و حمله‌ش بالا رفت.",
           "🌌 Zangetsu rewrites fate! Ichigo rises again: HP restored and his attack surges.")


K.turn_start = turn_start
