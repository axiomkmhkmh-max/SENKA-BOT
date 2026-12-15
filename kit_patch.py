"""Katen Kyōkotsu Bankai fix: the four acts are real buttons; the final act always hits."""
import engine_kit as K

_ACTS = (("b2", "a1", "🪢", 0.10), ("b3", "a2", "🩸", 0.12), ("b4", "a3", "🌊", 0.15), ("bu", "a4", "✂️", 0.20))
K.KT_SCRIPT = ["a1", "a2", "a3", "a4"]
_specs, _cast, _on_bankai = K.specs_for, K.cast, K.on_bankai


def specs_for(blade, phase, used=()):
    if blade != "katen_kyokotsu" or phase != "bankai":
        return _specs(blade, phase, used)
    out = {s: None for s in K.SLOTS}
    ready = all(a in used for a in ("kt_a1", "kt_a2", "kt_a3"))
    for slot, act, ic, cost in _ACTS:
        # the final act opens after the other three (the panel, with used=(), lists all four)
        if "kt_" + act in used or (act == "a4" and used and not ready):
            continue
        fa, en = K.KT_ACT_NAMES[act]
        out[slot] = {"fa": fa, "en": en, "cost": cost, "cd": 99, "once": True,
                     "id": "kt_" + act, "act": act, "ic": ic}
    return out


def cast(state, side, action, rng, ev):
    E = K._E()
    f, foe = state[side], state["b" if side == "a" else "a"]
    act = (f[action] or {}).get("act")
    _cast(state, side, action, rng, ev)
    if not act:
        return
    x = E._x(f)
    x["kt_i"] = int(x.get("kt_i", 0)) + 1
    K.refresh(f)
    if act == "a1":
        x["kt_share"] = 1
        E._deal(state, side, 2.0, rng, ev, "bt", allow_procs=False)
    elif act == "a2":
        E.add_bf(foe, {"dmg": -0.40, "def": -0.30, "t": 2}, side, "kit_a2")
        E._deal(state, side, 3.5, rng, ev, "bt", allow_procs=False)
    elif act == "a3":
        E.add_bf(foe, {"dmg": -0.50, "hoho": -0.50, "noregen": True, "t": 2}, side, "kit_a3")
        base = foe["max_hp"] / max(1.0, float(foe.get("hpk", 1.0)))
        d = max(1, int(base * K.KT_DRAIN[K._foe_kind(state, foe)]))
        foe["hp"] = max(0, foe["hp"] - d)
        ev.append({"k": "dot", "d": foe["name"], "n": d, "fx": "kt_drain"})
    elif act == "a4":
        power = 9.0 * (1.25 if foe["hp"] < foe["max_hp"] * 0.25 else 1.0)
        # 100% hit: switch off every evasion that ignores the engine's "unavoidable" flag
        fx, mods = E._x(foe), foe.setdefault("mods", {})
        fx["flash"] = fx["ks_decoy"] = 0
        sight = mods.pop("art_foresight", None)
        x["kt_unavoid"] = 1
        try:
            E._deal(state, side, power, rng, ev, "bt", allow_procs=False, extra_pierce=0.60)
        finally:
            x["kt_unavoid"] = 0
            if sight is not None:
                mods["art_foresight"] = sight


def _script(state, side, rng, ev):
    K._E()._x(state[side])["kt_share"] = 0  # Act I's shared wounds last one round


def on_bankai(state, side, ev):
    f = state[side]
    if f["kit"]["id"] != "katen_kyokotsu":
        return _on_bankai(state, side, ev)
    n = len(ev)
    _on_bankai(state, side, ev)
    del ev[n:]  # drop the old "two-turn delay" line
    f["form"]["left"] = 7
    K.text(ev, f["name"], "🎭 پرده بالا رفت! چهار پرده‌ی بانکای روی دکمه‌هاست.",
           "🎭 The curtain rises! The four acts are on your buttons.")


K.specs_for, K.cast, K._katen_script, K.on_bankai = specs_for, cast, _script, on_bankai

import kit_benihime  # noqa: E402,F401  (Benihime kit: wraps the functions above)
import kit_captains  # noqa: E402,F401  (Senbonzakura, Nozarashi, Ashisogi Jizō, Sakanade)
