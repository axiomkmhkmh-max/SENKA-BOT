"""Benihime (Urahara) as a kit blade: normal / Shikai / Bankai powers, numbers of the design text.

Imported at the end of kit_patch.py; wraps engine_kit the same way kit_patch does.
The per-turn Bankai regen is NOT here: dec21_patch does it (BENIHIME_BANKAI_REGEN).
Costs and cooldowns are not in the design text; tune them here.

Dec 15 owner request: "Bankai = dog-strong HP regen and high damage, but tactical". The Bankai numbers below are therefore
HIGHER than the design text (marked "boost"). The price is tactical: every strong Bankai skill has a real cooldown and a real
Reiatsu cost, the Bankai lasts only 4 own turns and is once per fight, so the player has to choose between healing, hitting
and the finisher. Set BANKAI_BOOST = False to get the plain design-text numbers back.
"""
import engine_kit as K

BLADE = "benihime"
BANKAI_TURNS = 4          # release turn + 3 actions
SHIKAI_SKILL = 1.15       # Shikai passive: +15% skill power
BANKAI_BOOST = True       # owner request: stronger Bankai regen / damage (tactical: bigger cooldowns and costs)
_sp, _bt = K._sp, K._bt


def _txt(fa, en):
    return {"txt": (fa, en)}


def _b(boost, plain):
    return boost if BANKAI_BOOST else plain


BASE = {
    "bt": _bt("ناکه بنی‌هیمه", "Nake, Benihime", 0.08, 2, "بنی‌هیمه", "Benihime", mult=1.3),
    "b2": _sp("انفجار سرخ", "Crimson Blast", 0.10, 2, mult=1.6, crit=0.15),
    "b3": _sp("دفاع تاکتیکی", "Tactical Defense", 0.08, 4, bf_self=[{"red": 0.25, "t": 2}],
              **_txt("🛡 ۲۵٪ آسیب کمتر برای ۲ نوبت.", "🛡 25% less damage for 2 turns.")),
    "b4": _sp("ضدحمله‌ی پنهان", "Hidden Counter", 0.10, 3, bf_self=[{"red": 0.30, "t": 1}], reflect=0.40,
              **_txt("🪤 ضربه‌ی بعدی ۳۰٪ دفع و ۴۰٪ برگردونده میشه.", "🪤 The next blow is cut by 30% and 40% is thrown back.")),
}
SHIKAI = {
    "bt": _bt("بنی‌هیمه نو تاکا", "Benihime no Taka", 0.10, 2, "بنی‌هیمه", "Benihime", mult=2.5, pierce=0.15),
    "b2": _sp("چیکاسومی نو تاته", "Chikasumi no Tate", 0.10, 4, bf_self=[{"red": 0.50, "t": 2}],
              **_txt("🩸 سپر خون: ۵۰٪ آسیب کمتر برای ۲ نوبت.", "🩸 Blood Mist Shield: 50% less damage for 2 turns.")),
    "b3": _sp("شیباری", "Shibari", 0.10, 3, bf_foe=[{"hoho": -0.30, "t": 2}],
              **_txt("🕸 سرعت دشمن ۳۰٪ کم شد.", "🕸 The foe is 30% slower.")),
    "b4": _sp("هیاسوبی جوزوتسوناگی", "Hiasobi, Juzutsunagi", 0.14, 3, mult=2.8),
}
BANKAI = {
    # boost: 300% -> 380% damage, -25% -> -30% foe defence; cost and cooldown go up with it
    "bt": _bt("بازسازی سرخ", "Crimson Restructuring", _b(0.14, 0.12), _b(3, 2), "کانون‌بیراکی بنی‌هیمه آراتامه",
              "Kannonbiraki Benihime Aratame", mult=_b(3.8, 3.0), bf_foe=[{"def": _b(-0.30, -0.25), "t": 2}]),
    # boost: 35% -> 50% HP; usable once every 4 turns (the Bankai itself is only 4 turns long: one mend, chosen well)
    "b2": _sp("بازسازی", "Reconstruction", _b(0.18, 0.15), _b(4, 3), heal=_b(0.50, 0.35),
              **_txt("🧵 بدن دوباره دوخته شد: ۵۰٪ HP برگشت." if BANKAI_BOOST else "🧵 بدن دوباره دوخته شد: ۳۵٪ HP برگشت.",
                     "🧵 The body is restitched: 50% HP restored." if BANKAI_BOOST else "🧵 The body is restitched: 35% HP restored.")),
    "b3": _sp("اصلاح بدن", "Body Modification", 0.12, _b(4, 3), bf_self=[{"dmg": 0.30, "def": 0.25, "t": 2}],
              **_txt("💪 +۳۰٪ حمله و +۲۵٪ دفاع (۲ نوبت).", "💪 +30% attack and +25% defence (2 turns).")),
    "b4": _sp("بازسازی فضا", "Spatial Reconstruction", 0.12, 3, shield_cut=0.50,
              **_txt("🌀 نصف سپر دشمن از بین رفت.", "🌀 Half of the foe's shield is unmade.")),
    # boost: 450% -> 550% damage, 30% -> 35% pierce, 25% -> 35% HP
    "bu": _sp("بازسازی مطلق", "Absolute Reconstruction", 0.30, 99, mult=_b(5.5, 4.5), pierce=_b(0.35, 0.30), heal=_b(0.35, 0.25),
              bf_foe=[{"def": -0.35, "t": 2}], once=True, id="bh_final"),
}
PHASES = {"base": BASE, "shikai": SHIKAI, "bankai": BANKAI}
for _ph, _ics in {"base": {"b2": "💥", "b3": "🛡", "b4": "🪤"}, "shikai": {"b2": "🩸", "b3": "🕸", "b4": "🎆"},
                  "bankai": {"b2": "🧵", "b3": "💪", "b4": "🌀", "bu": "✂️"}}.items():
    for _slot, _ic in _ics.items():
        K.ICONS[(BLADE, _ph, _slot)] = _ic

if BLADE not in K.BLADES:
    K.BLADES = K.BLADES + (BLADE,)

_specs, _cast, _passive = K.specs_for, K.cast, K.passive
_on_shikai, _on_bankai, _on_end, _describe = K.on_shikai, K.on_bankai, K.on_bankai_end, K.describe


def _mine(f):
    return (f.get("kit") or {}).get("id") == BLADE


def specs_for(blade, phase, used=()):
    if blade != BLADE:
        return _specs(blade, phase, used)
    out = {s: None for s in K.SLOTS}
    k = SHIKAI_SKILL if phase == "shikai" else 1.0
    for slot, sp in PHASES.get(phase, BASE).items():
        if sp.get("once") and sp.get("id") in used:
            continue
        out[slot] = K._scaled(sp, k)
        ic = K.ICONS.get((BLADE, phase, slot))
        if ic:
            out[slot]["ic"] = ic
    return out


def cast(state, side, action, rng, ev):
    f, foe = state[side], state["b" if side == "a" else "a"]
    spec = f[action]  # read before the cast: a once-only spec is removed from the button
    if not _mine(f):
        return _cast(state, side, action, rng, ev)
    if spec.get("shield_cut") and foe.get("shield"):
        foe["shield"] = int(foe["shield"] * (1 - spec["shield_cut"]))
    _cast(state, side, action, rng, ev)
    E = K._E()
    if spec.get("heal") and f["hp"] > 0 and not E.bhas(f, "noregen"):
        h = min(f["max_hp"] - f["hp"], int(E._hb(f) * spec["heal"]))
        if h > 0:
            f["hp"] += h
            ev.append({"k": "heal", "a": f["name"], "n": h})


def passive(f):
    if not _mine(f):
        return _passive(f)
    ph = K.phase(f)
    if ph == "shikai":
        return {"dodge": 0.0, "counter": 0.0, "red": 0.15}
    if ph == "bankai":
        return {"dodge": 0.0, "counter": 0.0, "red": 0.20}
    return {"dodge": 0.10, "counter": 0.10, "red": 0.0}


def on_shikai(state, side, ev):
    f = state[side]
    if not _mine(f):
        return _on_shikai(state, side, ev)
    x = K.E_x(f)
    x["sh_t"], x["sh_cd"] = K.SHIKAI_T, K.SHIKAI_CD
    K.refresh(f)
    K.text(ev, f["name"], "🩸 «بیدار شو، بنی‌هیمه!» قدرت‌های شیکای باز شد.", "🩸 «Awaken, Benihime!» The Shikai powers open.")


def on_bankai(state, side, ev):
    f = state[side]
    if not _mine(f):
        return _on_bankai(state, side, ev)
    x = K.E_x(f)
    x["bk_used"], x["awake"], x["sh_t"], x["kit_used"] = 1, 0, 0, []
    f["form"].update(mult=1.0, left=BANKAI_TURNS)
    K._E().add_bf(f, {"dmg": 0.20, "t": BANKAI_TURNS}, side, "kit_bankai")
    K.refresh(f)


def on_bankai_end(state, side, ev):
    f = state[side]
    if not _mine(f):
        return _on_end(state, side, ev)
    K._drop_bf(f, "kit_bankai")
    K.refresh(f)
    K.text(ev, f["name"], "🔚 بانکای بنی‌هیمه تموم شد.", "🔚 Benihime's Bankai has ended.")


def describe(blade, fa):
    if blade != BLADE:
        return _describe(blade, fa)
    i = 0 if fa else 1
    try:
        import dec21_patch
        regen = int(round(dec21_patch.BENIHIME_BANKAI_REGEN * 100))
    except Exception:
        regen = 5
    heads = {"base": ("⚪ حالت عادی (۱۰٪ جاخالی، ۱۰٪ ضدحمله)", "⚪ Normal (10% dodge, 10% counter)"),
             "shikai": ("🗡 شیکای (+۱۵٪ قدرت مهارت، ۱۵٪ آسیب کمتر)", "🗡 Shikai (+15% skill power, 15% less damage)"),
             "bankai": (f"💥 بانکای (یک بار؛ +۲۰٪ حمله، ۲۰٪ آسیب کمتر، {regen}٪ HP در هر نوبت)",
                        f"💥 Bankai (once; +20% attack, 20% less damage, {regen}% HP per turn)")}
    out = []
    for ph, head in heads.items():
        out.append(f"<b>{head[i]}</b>")
        for sp in specs_for(BLADE, ph).values():
            if not sp:
                continue
            parts = []
            if sp.get("mult"):
                parts.append(f"{round(sp['mult'] * 100)}% " + ("آسیب" if fa else "damage"))
            if sp.get("txt"):
                parts.append(sp["txt"][i])
            parts.append(("هزینه " if fa else "cost ") + f"{round(sp['cost'] * 100)}%")
            if sp["cd"] < 99:
                parts.append((f"کول‌داون {sp['cd']}" if fa else f"cooldown {sp['cd']}"))
            out.append(f"{sp.get('ic', '🗡')} <b>{sp['fa' if fa else 'en']}</b> — " + " · ".join(parts))
    return out


K.specs_for, K.cast, K.passive, K.describe = specs_for, cast, passive, describe
K.on_shikai, K.on_bankai, K.on_bankai_end = on_shikai, on_bankai, on_bankai_end
