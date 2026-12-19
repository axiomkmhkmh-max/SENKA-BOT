"""Aizen / Kyōka Suigetsu, design text of Dec 15. Installed from dec21_patch.install(); no core file is edited.

Kyōka keeps its own five-button kit (engine ks1..ks5, tuned over several rounds, so its damage numbers are NOT replaced by the
design percentages: the design asks for "much stronger" powers and the kit already hits harder than the text). This module adds
what the kit did not have:

  1. Shikai lasts 5 actions (was 4) and the cooldown after it is 3 turns (SHIKAI_T / SHIKAI_CD, same counting as engine_kit).
  2. Absolute Manipulator (passive): normal 15% dodge, 15% less damage taken; Shikai 25% dodge, 20% less damage taken.
     The engine already gives Kyōka +10% dodge (sealed) and +25% (Shikai), so only the difference is added here.
  3. Master of Illusions: every time an illusion (a "miss" debuff) lands on the foe, the foe's accuracy drops another 5%,
     up to 3 times; it is cleared when Kyōka's Shikai ends. The foe's total miss chance never passes 65%.

Not done (needs the engine): "wrong target" is approximated by the existing miss chance, as everywhere else.
The Shikai heal stays data_balance.KYOKA_HEAL_SHARE (5%): the design says 15% per turn, which balance cut on purpose before.
"""
import logging

import engine_kit as K

log = logging.getLogger("senka.kyoka")

BLADE = "kyoka_suigetsu"
SHIKAI_T = 5            # release turn + 4 full player actions (the counter ticks at the start of each own turn)
SHIKAI_CD = 9           # counted from the release: 5 Shikai counter ticks + 4 cooldown ticks
EXTRA_DODGE = {"base": 0.05, "shikai": 0.0}     # on top of the engine's own +10% / +25%
EXTRA_RED = {"base": 0.15, "shikai": 0.20}      # damage taken
ILLUSION_STEP, ILLUSION_MAX, MISS_CAP = 0.05, 3, 0.65
TAG = "kyoka_ill"
_installed = False


def in_shikai(f) -> bool:
    return int((f.get("x") or {}).get("kyoka_shikai_t", 0)) > 0


def stacks(foe) -> int:
    return sum(1 for b in (foe.get("x") or {}).get("bf", []) if b.get("tag") == TAG and b.get("t", 0) > 0)


def cap_miss(E, foe):
    """Total miss chance on `foe` never passes MISS_CAP: shave the newest entries."""
    excess = E.bsum(foe, "miss") - MISS_CAP
    for b in reversed(E._bfl(foe)):
        if excess <= 1e-9:
            break
        if b.get("t", 0) > 0 and float(b.get("miss", 0)) > 0:
            cut = min(excess, float(b["miss"]))
            b["miss"] = round(float(b["miss"]) - cut, 4)
            excess -= cut


def clear_stacks(state):
    """Kyōka's Shikai is over: the stacked accuracy loss is gone."""
    for s, o in (("a", "b"), ("b", "a")):
        f, foe = state[s], state[o]
        if f.get("blade") == BLADE and not in_shikai(f) and (foe.get("x") or {}).get("bf"):
            foe["x"]["bf"] = [b for b in foe["x"]["bf"] if b.get("tag") != TAG]


def install() -> bool:
    global _installed
    if _installed:
        return False
    import engine as E
    from dec21_patch import _rebind   # modules that did `from engine import X` keep their own copy: point them at the wrapper too

    # 2. passive (engine calls KIT.passive in _deal for dodge and in _take_mult for damage reduction)
    prev_passive = K.passive

    def passive(f):
        base = prev_passive(f)
        if f.get("blade") != BLADE or f.get("wild"):
            return base
        ph = "shikai" if in_shikai(f) else "base"
        return {"dodge": base["dodge"] + EXTRA_DODGE[ph], "counter": base["counter"],
                "red": 1.0 - (1.0 - base["red"]) * (1.0 - EXTRA_RED[ph])}
    K.passive = passive

    # 1. Shikai length
    orig_sk = E.sk_run

    def sk_run(state, side, ev):
        orig_sk(state, side, ev)
        f = state[side]
        if f.get("blade") == BLADE and not f.get("wild"):
            x = E._x(f)
            x["kyoka_shikai_t"], x["kyoka_shikai_cd"] = SHIKAI_T, SHIKAI_CD
    _rebind(orig_sk, sk_run)
    E.sk_run = sk_run

    # 3. Master of Illusions
    orig_bf = E.add_bf

    def add_bf(f, d, owner, tag=None):
        src = E._ACTOR.get("f")
        watch = (isinstance(d, dict) and float(d.get("miss") or 0) > 0 and d.get("t", 1) > 0 and src is not None and src is not f
                 and src.get("blade") == BLADE and in_shikai(src) and tag != TAG and d.get("tag") != TAG)
        n0 = len(E._bfl(f)) if watch else 0
        orig_bf(f, d, owner, tag)
        if watch and len(E._bfl(f)) > n0 and stacks(f) < ILLUSION_MAX:   # the illusion landed (a duel can shrug it off)
            orig_bf(f, {"miss": ILLUSION_STEP, "t": 999}, "z", TAG)   # owner "z": nobody's turn ticks it
        if watch:
            cap_miss(E, f)
    _rebind(orig_bf, add_bf)
    E.add_bf = add_bf

    orig_st = E.start_turn

    def start_turn(state, rng):
        res = orig_st(state, rng)
        try:
            clear_stacks(state)
        except Exception:
            log.exception("kyoka stack clear failed")
        return res
    _rebind(orig_st, start_turn)
    E.start_turn = start_turn
    _installed = True
    log.info("kyoka patch installed")
    return True
