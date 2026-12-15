"""Kit blades from the design text: Senbonzakura, Nozarashi (new), Ashisogi Jizō (new), Sakanade.

Imported at the end of kit_patch.py. Damage / buff percentages follow the design; costs and cooldowns are choices.
Approximations (the engine has no such mechanic): wrong target -> foe "miss"; all enemies -> single target;
Perfect Adaptation -> stacking damage reduction each time Mayuri is hurt (not per attack type);
Customized Countermeasure -> plain damage reduction; accuracy bonuses for the wielder are left out.
"""
import data_zanpakuto as Z
import engine_kit as K


def A(fa, en, cost=0.10, cd=3, **kw):
    return K._sp(fa, en, cost, cd, **kw)


def me(**kw):
    return [{**kw, "t": kw.get("t", 2)}]


IDS = ("senbonzakura", "nozarashi", "ashisogi_jizo", "sakanade")
BANKAI_LEFT = {"senbonzakura": 4, "nozarashi": 3, "ashisogi_jizo": 4, "sakanade": 3}   # release turn + actions
BLADE_NAME = {"senbonzakura": ("سنبون‌زاکورا", "Senbonzakura"), "nozarashi": ("نوزاراشی", "Nozarashi"),
              "ashisogi_jizo": ("آشیسوگی جیزو", "Ashisogi Jizō"), "sakanade": ("ساکانادِه", "Sakanade")}

KITS = {
    "senbonzakura": {
        "base": {
            "bt": A("برش ساکورا", "Sakura Slash", 0.08, 2, mult=1.5),
            "b2": A("دفاع گلبرگ", "Petal Defense", 0.08, 4, bf_self=me(red=0.30)),
            "b3": A("اعدام خاموش", "Silent Execution", 0.10, 2, mult=1.9, crit=0.20),
            "b4": A("کنترل سنبون‌زاکورا", "Senbonzakura Control", 0.08, 3, bf_self=me(hoho=0.20)),
        },
        "shikai": {
            "bt": A("باران سنبون‌زاکورا", "Senbonzakura Rain", 0.10, 2, mult=2.7),
            "b2": A("سنکی", "Senkei", 0.12, 3, mult=3.5, bf_foe=me(miss=0.20)),
            "b3": A("گوکی", "Gōkei", 0.12, 3, mult=3.2, pierce=0.20),
            "b4": A("شوکی: هاکوتی‌کن", "Shūkei: Hakuteiken", 0.14, 3, mult=4.0, crit=0.30),
        },
        "bankai": {
            "bt": A("گلبرگ‌های بی‌پایان", "Endless Petals", 0.10, 2, mult=4.2),
            "b2": A("گوکی کاگیوشی", "Gōkei Kageyoshi", 0.14, 3, mult=4.8, bf_foe=me(**{"def": -0.30})),
            "b3": A("آرایش هزار تیغه", "Thousand Blade Formation", 0.12, 2, mult=4.5),
            "b4": A("هاکوتی‌کن سفید", "White Hakuteiken", 0.16, 3, mult=5.5, pierce=0.30),
            "bu": A("ایکا سنجینکا", "Ikka Senjinka", 0.28, 99, mult=6.0, pierce=0.40, crit=0.35, once=True, id="by_final"),
        },
    },
    "nozarashi": {
        "base": {
            "bt": A("برش وحشی", "Savage Slash", 0.08, 2, mult=2.0),
            "b2": A("غریزه‌ی نبرد", "Battle Instinct", 0.08, 4, bf_self=me(dmg=0.20, red=0.15)),
            "b3": A("شکافنده‌ی بی‌رحم", "Brutal Cleave", 0.12, 3, mult=2.5, pierce=0.15),
            "b4": A("بدن شکست‌ناپذیر", "Unbreakable Body", 0.08, 4, bf_self=me(red=0.25)),
        },
        "shikai": {
            "bt": A("شکاف غول‌آسا", "Giant Cleave", 0.10, 2, mult=3.5, pierce=0.25),
            "b2": A("شهاب‌شکن", "Meteor Breaker", 0.12, 3, mult=4.0, crit=0.25),
            "b3": A("یورش توقف‌ناپذیر", "Unstoppable Assault", 0.10, 4, bf_self=me(dmg=0.35, red=0.20)),
            "b4": A("اعدام نوزاراشی", "Nozarashi Execution", 0.14, 3, mult=4.5, low_hp=(0.30, 0.20)),
        },
        "bankai": {
            "bt": A("شکاف اونی", "Oni Cleave", 0.10, 1, mult=5.0, pierce=0.35),
            "b2": A("قدرت شیطانی", "Demon Strength", 0.10, 3, bf_self=me(dmg=0.50, hoho=0.30)),
            "b3": A("ویرانی وحشی", "Savage Destruction", 0.14, 2, mult=5.5, crit=0.30),
            "b4": A("یورش جانور دیوانه", "Mad Beast Assault", 0.16, 2, mult=6.0),
            "bu": A("برش نهایی: شکافتن آسمان", "Final Cleave", 0.28, 99, mult=7.5, pierce=0.50, low_hp=(0.25, 0.20),
                    self_cost=0.20, once=True, id="kp_final"),
        },
    },
    "ashisogi_jizo": {
        "base": {
            "bt": A("تیغه‌ی سمی", "Poison Blade", 0.08, 2, mult=1.3, poison=(2, 0.4)),
            "b2": A("تزریق فلج‌کننده", "Paralysis Injection", 0.08, 3, bf_foe=me(hoho=-0.25)),
            "b3": A("تحلیل شیمیایی", "Chemical Analysis", 0.08, 4, bf_self=me(dmg=0.20)),
            "b4": A("سم پنهان", "Hidden Poison", 0.12, 3, poison=(2, 1.0)),
        },
        "shikai": {
            "bt": A("فریاد فلج", "Paralysis Cry", 0.10, 3, mult=1.8, stun=0.35),
            "b2": A("نفس سمی", "Poisonous Breath", 0.10, 3, mult=2.2, bf_foe=me(dmg=-0.25)),
            "b3": A("اختلال عصبی", "Nerve Disruption", 0.12, 4, bf_foe=me(hoho=-0.40), stun=0.25),
            "b4": A("بلعیدن سم", "Toxic Consumption", 0.12, 3, mult=2.5, heal=0.10),
        },
        "bankai": {
            "bt": A("ابر سمی", "Modified Poison Cloud", 0.10, 2, mult=3.0, bf_foe=me(dmg=-0.30)),
            "b2": A("بلعنده‌ی غول‌پیکر", "Giant Devourer", 0.14, 2, mult=4.0, stun=0.20, bf_foe=me(**{"def": -0.20})),
            "b3": A("سم سازگارشونده", "Adaptive Poison", 0.12, 3, mult=2.5, bf_self=me(red=0.25)),
            "b4": A("تخریب زیستی", "Biological Destruction", 0.16, 3, mult=4.5, pierce=0.25, bf_foe=me(hoho=-0.35)),
            "bu": A("ضدتدبیر اختصاصی", "Customized Countermeasure", 0.15, 99, bf_self=me(red=0.35), once=True, id="my_counter"),
        },
    },
    "sakanade": {
        "base": {
            "bt": A("ضربه‌ی وارونه", "Reverse Strike", 0.08, 2, mult=1.6, bf_foe=me(miss=0.20), foe_chance=0.20),
            "b2": A("قدم گیج‌کننده", "Confusion Step", 0.08, 4, bf_self=me(dodge=0.30)),
            "b3": A("ضدحمله‌ی تاکتیکی", "Tactical Counter", 0.10, 3, bf_self=me(red=0.25, t=1), reflect=0.17),
            "b4": A("برش صوتی", "Sonic Slash", 0.12, 3, mult=2.0, bf_foe=me(hoho=-0.20)),
        },
        "shikai": {
            "bt": A("دنیای وارونه", "Reversed World", 0.10, 3, bf_foe=me(miss=0.45, **{"def": -0.25})),
            "b2": A("ادراک معکوس", "Reverse Perception", 0.10, 3, bf_foe=me(miss=0.40), bf_self=me(dodge=0.30)),
            "b3": A("یورش گیج‌کننده", "Confusion Assault", 0.14, 3, mult=3.2, pierce=0.20, stun=0.25),
            "b4": A("واژگونی جهان", "World Reversal", 0.12, 3, mult=2.5, bf_foe=me(dmg=-0.40, miss=0.40)),
        },
        "bankai": {   # the design text is cut off after this one power
            "b2": A("تبدیل دشمن", "Enemy Conversion", 0.15, 3, bf_foe=me(miss=0.50)),
        },
    },
}

# passives by phase: bf = permanent buff that replaces the previous phase's one; the rest goes to K.passive
BUFF = {
    "senbonzakura": {"base": {"hoho": 0.10}, "shikai": {"dmg": 0.20}, "bankai": {"dmg": 0.30, "crit": 0.15}},
    "nozarashi": {"base": {"dmg": 0.20, "crit": 0.10}, "shikai": {"dmg": 0.30, "crit": 0.15},
                  "bankai": {"dmg": 0.50, "hoho": 0.25}},
    "ashisogi_jizo": {"base": {}, "shikai": {"dmg": 0.20}, "bankai": {"dmg": 0.30}},
    "sakanade": {"base": {}, "shikai": {}, "bankai": {}},
}
GUARD = {   # (dodge, counter, damage reduction)
    "senbonzakura": {"base": (0.10, 0, 0), "shikai": (0, 0, 0.15), "bankai": (0, 0, 0.20)},
    "nozarashi": {"base": (0, 0, 0.15), "shikai": (0, 0, 0.20), "bankai": (0, 0, 0.20)},
    "ashisogi_jizo": {"base": (0, 0, 0), "shikai": (0, 0, 0), "bankai": (0, 0, 0.20)},
    "sakanade": {"base": (0, 0, 0), "shikai": (0, 0, 0), "bankai": (0, 0, 0)},
}

# ---- register the blades (two of them are new to the game) ----
for _id, _call in (("nozarashi", ("بنوش، نوزاراشی!", "Drink, Nozarashi!")),
                   ("ashisogi_jizo", ("بخز و بجو، آشیسوگی جیزو!", "Claw out its core, Ashisogi Jizō!"))):
    bk = ("بانکای نوزاراشی", "Nozarashi Bankai") if _id == "nozarashi" else ("کونجیکی آشیسوگی جیزو", "Konjiki Ashisogi Jizō")
    Z.BLADE_STAGES[_id] = {"shikai": BLADE_NAME[_id], "bankai": bk, "shikai_bonus": 0.06, "bankai_bonus": 0.09}
    Z.BLADE_UNLOCK[_id] = 50
    Z.BLADE_TIER[_id] = 4
    Z.BLADE_TECH[_id] = "heavy"
    Z.BLADE_STYLE[_id] = {"dmg": 1.08}
    Z.RELEASE_CALL[_id] = _call
    Z.BANKAI_TECH_NAME[_id] = bk
    Z.BANKAI_SCENE[_id] = ("⚡ {d} زیر فشار بانکای {a} خشکش زد!", "⚡ {d} freezes under the weight of {a}'s Bankai!")

for _id in IDS:
    for _ph, _slots in KITS[_id].items():
        for _slot, _spec in _slots.items():
            K.ICONS[(_id, _ph, _slot)] = "✂️" if _slot == "bu" else {"bt": "🗡", "b2": "💠", "b3": "🌀", "b4": "💥"}[_slot]
K.BLADES = K.BLADES + tuple(i for i in IDS if i not in K.BLADES)

_specs, _cast, _passive, _refresh, _turn = K.specs_for, K.cast, K.passive, K.refresh, K.turn_start
_on_shikai, _on_bankai, _on_end, _describe = K.on_shikai, K.on_bankai, K.on_bankai_end, K.describe


def _id_of(f):
    i = (f.get("kit") or {}).get("id")
    return i if i in IDS else None


def specs_for(blade, phase, used=()):
    if blade not in IDS:
        return _specs(blade, phase, used)
    out = {s: None for s in K.SLOTS}
    for slot, sp in KITS[blade].get(phase, KITS[blade]["base"]).items():
        if sp.get("once") and sp.get("id") in used:
            continue
        out[slot] = dict(K._scaled(sp, 1.0), ic=K.ICONS[(blade, phase, slot)])
        if slot == "bt":   # the technique button needs the heavy-blow fields
            out[slot].update(kind="heavy", blade_fa=BLADE_NAME[blade][0], blade_en=BLADE_NAME[blade][1])
    return out


def addiction(f):
    """Kenpachi's Battle Addiction: more attack as HP drops."""
    r = f["hp"] / max(1, f["max_hp"])
    return 0.0 if r > 0.70 else 0.10 if r > 0.40 else 0.20 if r > 0.20 else 0.30


def refresh(f):
    _refresh(f)
    bid = _id_of(f)
    if not bid:
        return
    ph = K.phase(f)
    b = dict(BUFF[bid][ph])
    if bid == "nozarashi":   # in Bankai only the higher of the two counts
        b["dmg"] = max(b["dmg"], addiction(f)) if ph == "bankai" else b["dmg"] + addiction(f)
    K._drop_bf(f, "kit_pass")
    if b:
        K._E().add_bf(f, {**b, "t": 999}, "z", "kit_pass")


def passive(f):
    bid = _id_of(f)
    if not bid:
        return _passive(f)
    dodge, counter, red = GUARD[bid][K.phase(f)]
    red += 0.10 * int((f.get("x") or {}).get("adapt", 0))
    return {"dodge": dodge, "counter": counter, "red": red}


def cast(state, side, action, rng, ev):
    f, foe = state[side], state["b" if side == "a" else "a"]
    spec = f[action]   # read before the cast: the buttons may change
    bid = _id_of(f)
    if not bid:
        return _cast(state, side, action, rng, ev)
    if spec.get("foe_chance") and rng.random() >= spec["foe_chance"]:
        f[action] = dict(spec, bf_foe=())
    _cast(state, side, action, rng, ev)
    E = K._E()
    x = E._x(f)
    # Senbonzakura Shikai: 10% chance of a follow-up hit
    if bid == "senbonzakura" and spec.get("mult") and K.phase(f) == "shikai" and foe["hp"] > 0 and rng.random() < 0.10:
        E._deal(state, side, spec["mult"] * 0.5, rng, ev, "bt", allow_procs=False)
    if spec.get("poison"):
        x["pois"] = list(spec["poison"])
    if spec.get("stun") and foe["hp"] > 0 and rng.random() < spec["stun"]:
        E.add_fx(foe, "skip", 1)
        ev.append({"k": "fx", "a": f["name"], "d": foe["name"], "fx": "freeze"})
    if spec.get("heal") and f["hp"] > 0 and not E.bhas(f, "noregen"):
        h = min(f["max_hp"] - f["hp"], int(E._hb(f) * spec["heal"]))
        if h > 0:
            f["hp"] += h
            ev.append({"k": "heal", "a": f["name"], "n": h})
    if spec.get("self_cost") and f["hp"] > 0:
        f["hp"] = max(1, f["hp"] - int(E._hb(f) * spec["self_cost"]))


def turn_start(state, side, rng, ev):
    _turn(state, side, rng, ev)
    f = state[side]
    bid = _id_of(f)
    if not bid:
        return
    E = K._E()
    x = E._x(f)
    if bid == "nozarashi":
        refresh(f)
    if bid == "ashisogi_jizo":
        if f["hp"] < x.get("last_hp", f["hp"]):
            x["adapt"] = min(2, int(x.get("adapt", 0)) + 1)
        x["last_hp"] = f["hp"]
        turns, power = x.get("pois") or (0, 0)
        foe = state["b" if side == "a" else "a"]
        if turns > 0 and foe["hp"] > 0:
            x["pois"] = [turns - 1, power]
            E._deal(state, side, power, rng, ev, "bt", allow_procs=False)
            if K.phase(f) == "shikai" and not E.bhas(f, "noregen"):
                f["hp"] = min(f["max_hp"], f["hp"] + int(E._hb(f) * 0.10))


def on_shikai(state, side, ev):
    f = state[side]
    bid = _id_of(f)
    if not bid:
        return _on_shikai(state, side, ev)
    x = K.E_x(f)
    x["sh_t"], x["sh_cd"] = K.SHIKAI_T, K.SHIKAI_CD
    refresh(f)
    K.text(ev, f["name"], f"⚔️ شیکای {BLADE_NAME[bid][0]} آزاد شد!", f"⚔️ {BLADE_NAME[bid][1]}: Shikai released!")


def on_bankai(state, side, ev):
    f = state[side]
    bid = _id_of(f)
    if not bid:
        return _on_bankai(state, side, ev)
    x = K.E_x(f)
    x["bk_used"], x["awake"], x["sh_t"], x["kit_used"] = 1, 0, 0, []
    f["form"].update(mult=1.0, left=BANKAI_LEFT[bid])
    refresh(f)


def on_bankai_end(state, side, ev):
    f = state[side]
    bid = _id_of(f)
    if not bid:
        return _on_end(state, side, ev)
    if bid == "nozarashi":   # exhaustion
        K._E().add_bf(f, {"dmg": -0.20, "t": 3}, side, "kit_tired")
    refresh(f)
    K.text(ev, f["name"], "🔚 بانکای تموم شد.", "🔚 The Bankai has ended.")


def describe(blade, fa):
    if blade not in IDS:
        return _describe(blade, fa)
    i = 0 if fa else 1
    heads = {"base": ("⚪ حالت عادی", "⚪ Normal"), "shikai": ("🗡 شیکای", "🗡 Shikai"),
             "bankai": ("💥 بانکای (یک بار)", "💥 Bankai (once)")}
    out = []
    for ph, head in heads.items():
        out.append(f"<b>{head[i]}</b>")
        for sp in specs_for(blade, ph).values():
            if not sp:
                continue
            parts = []
            if sp.get("mult"):
                parts.append(f"{round(sp['mult'] * 100)}% " + ("آسیب" if fa else "damage"))
            parts.append(("هزینه " if fa else "cost ") + f"{round(sp['cost'] * 100)}%")
            out.append(f"{sp['ic']} <b>{sp['fa' if fa else 'en']}</b> — " + " · ".join(parts))
    return out


K.specs_for, K.cast, K.passive, K.refresh, K.turn_start, K.describe = specs_for, cast, passive, refresh, turn_start, describe
K.on_shikai, K.on_bankai, K.on_bankai_end = on_shikai, on_bankai, on_bankai_end
