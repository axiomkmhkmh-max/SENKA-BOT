"""Combo Chain and Guard-Break (Roadmap v2.0 feature 1). Pure helpers called from engine.py; no I/O.

State lives in the fighter's feel-state `x` (plain ints/strings, stored as-is in MongoDB, so a battle restored after a
restart keeps its chain): cc_n (stacks), cc_last (key of the last landed action), cc_lock (Guard locked, own turns).

Order inside a blow (engine._deal): base -> crit -> perks -> duel floor -> victim mitigation (a Guard-Break removes the
Guard's x0.5 here) -> chain bonus -> opener / echo -> _apply (duel hit cap, boss cap, shields). So every existing cap,
floor and shield still bounds the bonus, and a blow is multiplied exactly once however many hooks look at it.
"""
from data_combo import COMBO
from data_misc import BOSS_FOES


def _x(f):
    from engine import _x as ex  # lazy: engine imports this module
    return ex(f)


def active(f) -> bool:
    """May this fighter chain? Players always; wild enemies only when flagged (elite mode) or COMBO['pve_enemy']."""
    if not COMBO["enabled"]:
        return False
    if f.get("foe") in BOSS_FOES and not COMBO["boss"]:
        return False
    if f.get("foe") and not (f.get("cc") or COMBO["pve_enemy"]):
        return False
    return True


def stacks(f) -> int:
    x = f.get("x") or {}
    return max(0, min(int(COMBO["max"]), int(x.get("cc_n", 0) or 0))) if active(f) else 0


def mult(state, att, kind) -> float:
    """Damage factor of the chain for one blow (1.0 when no chain)."""
    if kind not in COMBO["chain_kinds"]:
        return 1.0
    n = stacks(att)
    if not n:
        return 1.0
    scale = float(COMBO["duel_bonus_scale"]) if att.get("duel") else 1.0
    bonus = float(COMBO["bonus"][min(n, len(COMBO["bonus"]) - 1)]) + n * min(0.05, float((att.get("mods") or {}).get("cc_bonus", 0.0) or 0.0))  # forge +7: Combo Anchor
    return 1.0 + bonus * scale


def gb_ready(att, dfn, kind) -> bool:
    """Does this blow shatter a Guard? A heavy strike, or any chain blow at full chain."""
    if not COMBO["enabled"] or not dfn.get("guard") or not active(att):
        return False
    if dfn.get("foe") in BOSS_FOES and not COMBO["boss"]:
        return False
    if kind == "hvy" and COMBO["gb_heavy"]:
        return True
    need = max(1, int(COMBO["max"]) - min(1, int((att.get("mods") or {}).get("cc_gb_minus", 0) or 0)))  # forge +10: Masterwork Cleaver
    return bool(COMBO["gb_full_chain"] and kind in COMBO["chain_kinds"] and stacks(att) >= need)


def break_guard(state, side, ev):
    """The Guard is gone: no halving for the rest of this action, the Guard button locks, a little Reiatsu is lost."""
    att, dfn = state[side], state["b" if side == "a" else "a"]
    dfn["guard"] = False
    x = _x(dfn)
    x["cc_lock"] = max(int(x.get("cc_lock", 0) or 0), int(COMBO["gb_lock_turns"]))
    dfn["re"] = max(0, int(dfn["re"]) - int(dfn["max_re"] * float(COMBO["gb_re_cost"])))
    ev.append({"k": "cc_break", "a": att["name"], "d": dfn["name"], "n": int(COMBO["gb_lock_turns"])})


def can_guard(f) -> bool:
    return not int((f.get("x") or {}).get("cc_lock", 0) or 0) > 0


def interrupt(f, ev):
    """A critical blow lands on a fighter holding a chain: the chain is cut."""
    x = f.get("x") or {}
    if COMBO["interrupt_on_crit"] and int(x.get("cc_n", 0) or 0) > 0:
        x["cc_n"], x["cc_last"] = 0, ""
        ev.append({"k": "cc_lost", "a": f["name"]})


def after_action(state, side, action, foe_hp0, foe_sh0, ev):
    """Called once per resolved action (engine.do_action). Builds / breaks the chain, ticks the Guard lock."""
    f = state[side]
    foe = state["b" if side == "a" else "a"]
    x = _x(f)
    if int(x.get("cc_lock", 0) or 0) > 0 and action not in ("sd",):  # the lock lasts for the broken fighter's own turn
        x["cc_lock"] = int(x["cc_lock"]) - 1
    if not active(f) or action in COMBO["chain_actions_excluded"]:
        return
    key = str(action).split(":")[0]
    landed = (foe_hp0 - foe["hp"]) + (foe_sh0 - foe["shield"]) > 0
    whiff = any(e.get("k") in ("miss", "dodge") and e.get("a") == f["name"] for e in ev)
    if landed:
        if key != x.get("cc_last"):
            n = min(int(COMBO["max"]), int(x.get("cc_n", 0) or 0) + 1)
            if n > int(x.get("cc_n", 0) or 0):
                ev.append({"k": "cc_chain", "a": f["name"], "n": n})
            x["cc_n"] = n
        x["cc_last"] = key
    elif whiff and int(x.get("cc_n", 0) or 0) > 0:
        x["cc_n"], x["cc_last"] = 0, ""
        ev.append({"k": "cc_lost", "a": f["name"]})


def apply_format(state, fmt):
    """Tactical Duel Rules (data_expansion.DUEL_FORMATS): stamp the format on the state and the fighters. Unknown -> standard."""
    from data_expansion import duel_format, valid_format
    name = fmt if valid_format(fmt) else "std"
    rules = duel_format(name)
    state["fmt"] = name
    state["fmt_turns"] = int(rules["turns"])
    state["fmt_draw_band"] = float(rules["draw_band"])
    for side in ("a", "b"):
        if rules["ban"]:
            state[side]["fmt_ban"] = list(rules["ban"])
        else:
            state[side].pop("fmt_ban", None)
    return name
