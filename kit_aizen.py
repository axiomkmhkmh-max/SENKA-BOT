"""Aizen's new design text as its OWN kit blade (Dec 15): "Kyōka Suigetsu: Complete Hypnosis".

This is separate from the old Kyōka kit (engine ks1..ks5, kyoka_patch.py), which is untouched. Pick this blade by its own id.
Imported at the end of kit_patch.py. Percentages follow the design text; costs and cooldowns are choices made here.

Phases: base (4 powers) / Shikai (4 powers + Absolute Hypnosis on b5 + Mugen Kyōkaku finisher on bu). No Bankai.
Approximations (the engine has no such mechanic): "wrong target" and "accuracy down" are both the foe's miss chance, capped
together at MISS_CAP (65%, as the design says); "lose a turn" = skip 1 turn with a chance (at most one per turn);
"defensive error" = the foe's defence -20% for 1 turn with a chance.
"""
import data_zanpakuto as Z
import engine_kit as K

ID = "kyoka_hypnosis"
NAME = ("کیوکا سوئیگتسو: هیپنوز کامل", "Kyōka Suigetsu: Complete Hypnosis")
SHIKAI_T = 6              # 5 actions + the release turn (same counting as kyoka_patch)
SHIKAI_CD = 9             # counted from the release: 5 actions + 3 turn cooldown + 1
MISS_CAP = 0.65           # the foe's total accuracy loss never passes this
MI_STEP, MI_MAX = 0.05, 3  # Master of Illusions: each illusion that lands = -5% accuracy more, 3 times
MI_ERR = 0.15             # Master of Illusions: every Aizen attack has +15% chance of a defensive error (Shikai)
REGEN = 0.08              # Shikai: HP per own turn (design text 15%; the old Kyōka balance cut it to 5% on purpose, so 8% here)
UNLOCK = 80


def A(fa, en, cost=0.10, cd=3, **kw):
    return K._sp(fa, en, cost, cd, **kw)


def me(**kw):
    return [{**kw, "t": kw.get("t", 2)}]


KIT = {
    "base": {
        "bt": K._bt("ضربه‌ی توهم", "Illusion Strike", 0.08, 2, NAME[0], NAME[1], mult=1.8, def_err=0.25),
        "b2": A("قدم شبح", "Phantom Step", 0.08, 3, bf_self=me(dodge=0.35)),
        "b3": A("واقعیت دروغین", "False Reality", 0.10, 3, miss_foe=0.40, miss_t=2, ill=True),
        "b4": A("اعوجاج ذهن", "Mind Distortion", 0.10, 3, bf_foe=me(dmg=-0.30), miss_foe=0.30, miss_t=2, ill=True),
    },
    "shikai": {
        "bt": K._bt("کانزن سایمین: هیپنوز کامل", "Kanzen Saimin: Complete Hypnosis", 0.12, 4, NAME[0], NAME[1],
                    bf_foe=me(dmg=-0.25, t=3), miss_foe=MISS_CAP, miss_t=3, ill=True),
        "b2": A("دنیای آینه", "Mirror World", 0.10, 3, bf_self=me(dodge=0.45), miss_foe=0.35, miss_t=2, ill=True),
        "b3": A("تسلط بر پنج حس", "Five Senses Domination", 0.12, 4, bf_foe=me(dmg=-0.40, hoho=-0.40), skip_p=0.30, ill=True),
        "b4": A("اعدام توهمی", "Illusionary Execution", 0.14, 3, mult=4.5, pierce=0.35, crit=0.40),
        "b5": A("هیپنوز مطلق", "Absolute Hypnosis", 0.16, 5, bf_foe=me(dmg=-0.30, t=3), miss_foe=0.50, miss_t=3, ill=True),
        "bu": A("موگن کیوکاکو: سراب بی‌پایان", "Mugen Kyōkaku", 0.30, 99, mult=6.5, pierce=0.45,
                bf_foe=me(dmg=-0.50), skip_p=0.50, once=True, id="ky_final"),
    },
}
KIT["bankai"] = KIT["shikai"]   # there is no Bankai; if the engine ever opens one, the Shikai powers stay
# passives: attack bonus (permanent buff) and (dodge, counter, damage reduction)
BUFF = {"base": {"dmg": 0.10}, "shikai": {"dmg": 0.30}, "bankai": {"dmg": 0.30}}
GUARD = {"base": (0.15, 0.0, 0.15), "shikai": (0.25, 0.0, 0.20), "bankai": (0.25, 0.0, 0.20)}

# ---- register the blade (new to the game, like Nozarashi) ----
Z.BLADE_STAGES[ID] = {"shikai": NAME, "bankai": NAME, "shikai_bonus": 0.10, "bankai_bonus": 0.0}
Z.BLADE_UNLOCK[ID] = UNLOCK
Z.BLADE_TIER[ID] = 5
Z.BLADE_TECH[ID] = "heavy"
Z.BLADE_STYLE[ID] = {"dmg": 1.10}
Z.RELEASE_CALL[ID] = ("بشکن، کیوکا سوئیگتسو!", "Shatter, Kyōka Suigetsu!")
Z.BANKAI_TECH_NAME[ID] = NAME
Z.BANKAI_SCENE[ID] = ("🪞 {d} دیگه واقعیت رو از توهم تشخیص نمیده!", "🪞 {d} can no longer tell reality from illusion!")

for _ph, _slots in KIT.items():
    for _slot in _slots:
        K.ICONS[(ID, _ph, _slot)] = {"bt": "🪞", "b2": "👣", "b3": "🌫", "b4": "💠", "b5": "👁", "bu": "🌌"}[_slot]
if ID not in K.BLADES:
    K.BLADES = K.BLADES + (ID,)

_specs, _cast, _passive, _refresh, _turn = K.specs_for, K.cast, K.passive, K.refresh, K.turn_start
_on_shikai, _on_bankai, _on_end, _describe, _can_release = K.on_shikai, K.on_bankai, K.on_bankai_end, K.describe, K.can_release


def _mine(f):
    return (f.get("kit") or {}).get("id") == ID


def specs_for(blade, phase, used=()):
    if blade != ID:
        return _specs(blade, phase, used)
    out = {s: None for s in K.SLOTS}
    for slot, sp in KIT.get(phase, KIT["base"]).items():
        if sp.get("once") and sp.get("id") in used:
            continue
        out[slot] = dict(K._scaled(sp, 1.0), ic=K.ICONS[(ID, phase if phase in KIT else "base", slot)])
    return out


def can_release(f):
    return False if _mine(f) else _can_release(f)   # Aizen needs no Bankai


def refresh(f):
    _refresh(f)
    if not _mine(f):
        return
    K._drop_bf(f, "kit_pass")
    K._E().add_bf(f, {**BUFF[K.phase(f)], "t": 999}, "z", "kit_pass")


def passive(f):
    if not _mine(f):
        return _passive(f)
    dodge, counter, red = GUARD[K.phase(f)]
    return {"dodge": dodge, "counter": counter, "red": red}


# ---- the foe's accuracy: one tag for the spec effects, one for Master of Illusions, never over MISS_CAP together
def _miss_of(f, *tags):
    return sum(float(b.get("miss", 0.0)) for b in ((f.get("x") or {}).get("bf") or []) if b.get("tag") in tags)


def _illusion(foe, side, value, turns, stack):
    E = K._E()
    cur = _miss_of(foe, "kit_ky_miss")
    K._drop_bf(foe, "kit_ky_miss")
    if value:
        E.add_bf(foe, {"miss": min(MISS_CAP, max(cur, value)), "t": turns}, side, "kit_ky_miss")
    if stack:
        n = min(MI_MAX, int(K.E_x(foe).get("ky_mi", 0)) + 1)
        K.E_x(foe)["ky_mi"] = n
    n = int(K.E_x(foe).get("ky_mi", 0))
    K._drop_bf(foe, "kit_mi")
    room = max(0.0, MISS_CAP - _miss_of(foe, "kit_ky_miss"))
    if n and room > 0:
        E.add_bf(foe, {"miss": min(MI_STEP * n, room), "t": 999}, side, "kit_mi")


def _clear_illusions(foe):
    K._drop_bf(foe, "kit_mi")
    K._drop_bf(foe, "kit_ky_miss")
    K.E_x(foe)["ky_mi"] = 0


def cast(state, side, action, rng, ev):
    f, foe = state[side], state["b" if side == "a" else "a"]
    spec = f[action]   # read before the cast: a once-only spec is removed from the button
    if not _mine(f):
        return _cast(state, side, action, rng, ev)
    _cast(state, side, action, rng, ev)
    if foe["hp"] <= 0:
        return
    E = K._E()
    shikai = K.phase(f) != "base"
    if spec.get("miss_foe") or (shikai and spec.get("ill")):
        _illusion(foe, side, spec.get("miss_foe", 0.0), spec.get("miss_t", 2), shikai and bool(spec.get("ill")))
    if spec.get("skip_p") and rng.random() < spec["skip_p"]:
        E.add_fx(foe, "skip", 1)
        ev.append({"k": "fx", "a": f["name"], "d": foe["name"], "fx": "freeze"})
    err = float(spec.get("def_err", 0.0)) + (MI_ERR if shikai and spec.get("mult") else 0.0)
    if err and rng.random() < err:
        E.add_bf(foe, {"def": -0.20, "t": 1}, side, "kit_err")
        K.text(ev, f["name"], "🌀 دفاع {d} برای لحظه‌ای شکست!", "🌀 {d}'s guard slips for a moment!", foe["name"])


def turn_start(state, side, rng, ev):
    _turn(state, side, rng, ev)
    f = state[side]
    if not _mine(f):
        return
    foe = state["b" if side == "a" else "a"]
    if K.phase(f) == "base":
        if K.E_x(foe).get("ky_mi") or _miss_of(foe, "kit_mi"):
            _clear_illusions(foe)    # Master of Illusions is cleared when the Shikai ends
        return
    E = K._E()
    if 0 < f["hp"] < f["max_hp"] and not E.bhas(f, "noregen"):
        h = min(f["max_hp"] - f["hp"], max(1, int(E._hb(f) * REGEN)))
        f["hp"] += h
        ev.append({"k": "heal", "a": f["name"], "n": h})


def on_shikai(state, side, ev):
    f = state[side]
    if not _mine(f):
        return _on_shikai(state, side, ev)
    x = K.E_x(f)
    x["sh_t"], x["sh_cd"] = SHIKAI_T, SHIKAI_CD
    refresh(f)
    K.text(ev, f["name"], "🪞 «بشکن، کیوکا سوئیگتسو!» از این لحظه واقعیت دست آیزنه.",
           "🪞 «Shatter, Kyōka Suigetsu!» From now on reality belongs to Aizen.")


def on_bankai(state, side, ev):
    if not _mine(state[side]):
        return _on_bankai(state, side, ev)
    f = state[side]
    x = K.E_x(f)
    x["bk_used"] = 1
    f["form"].update(mult=1.0, left=2)
    refresh(f)


def on_bankai_end(state, side, ev):
    if not _mine(state[side]):
        return _on_end(state, side, ev)
    refresh(state[side])


def describe(blade, fa):
    if blade != ID:
        return _describe(blade, fa)
    i = 0 if fa else 1
    heads = {"base": ("⚪ حالت عادی (۱۵٪ جاخالی، ۱۵٪ آسیب کمتر، +۱۰٪ حمله)", "⚪ Normal (15% dodge, 15% less damage, +10% attack)"),
             "shikai": (f"🪞 شیکای ({SHIKAI_T - 1} نوبت، {SHIKAI_CD - SHIKAI_T} نوبت کول‌داون؛ +۳۰٪ حمله، ۲۵٪ جاخالی، ۲۰٪ آسیب کمتر، {round(REGEN * 100)}٪ HP در هر نوبت)",
                        f"🪞 Shikai ({SHIKAI_T - 1} turns, {SHIKAI_CD - SHIKAI_T} turn cooldown; +30% attack, 25% dodge, 20% less damage, {round(REGEN * 100)}% HP per turn)")}
    out = []
    for ph, head in heads.items():
        out.append(f"<b>{head[i]}</b>")
        for sp in specs_for(ID, ph).values():
            if not sp:
                continue
            parts = []
            if sp.get("mult"):
                parts.append(f"{round(sp['mult'] * 100)}% " + ("آسیب" if fa else "damage"))
            if sp.get("miss_foe"):
                parts.append((f"{round(sp['miss_foe'] * 100)}٪ خطای دشمن" if fa else f"{round(sp['miss_foe'] * 100)}% foe miss"))
            if sp.get("skip_p"):
                parts.append((f"{round(sp['skip_p'] * 100)}٪ از دست دادن نوبت" if fa else f"{round(sp['skip_p'] * 100)}% to lose a turn"))
            if sp.get("once"):
                parts.append("فقط یک بار" if fa else "once only")
            parts.append(("هزینه " if fa else "cost ") + f"{round(sp['cost'] * 100)}%")
            if sp["cd"] < 99:
                parts.append((f"کول‌داون {sp['cd']}" if fa else f"cooldown {sp['cd']}"))
            out.append(f"{sp['ic']} <b>{sp['fa' if fa else 'en']}</b> — " + " · ".join(parts))
    out.append("🌫 " + ("استاد توهم: هر توهمی که بخوره ۵٪ دقت دشمن کمتر میشه (تا ۳ بار، سقف کل ۶۵٪)؛ حمله‌های آیزن ۱۵٪ شانس شکستن دفاع دارن."
                       if fa else "Master of Illusions: each illusion that lands costs the foe 5% accuracy (3 times, 65% total cap); Aizen's attacks have a 15% chance to break the guard."))
    out.append("🚫 " + ("آیزن بانکای نداره." if fa else "Aizen has no Bankai."))
    return out


K.specs_for, K.cast, K.passive, K.refresh, K.turn_start, K.describe = specs_for, cast, passive, refresh, turn_start, describe
K.on_shikai, K.on_bankai, K.on_bankai_end, K.can_release = on_shikai, on_bankai, on_bankai_end, can_release
