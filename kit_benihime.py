"""Benihime (Urahara) as a kit blade: normal / Shikai / Bankai powers, numbers of the design text.

Imported at the end of kit_patch.py; wraps engine_kit the same way kit_patch does.
The 5% per turn Bankai regen is NOT here: dec21_patch already does it (BENIHIME_BANKAI_REGEN).
Costs and cooldowns are not in the design text; tune them here.
"""
import engine_kit as K

BLADE = "benihime"
BANKAI_TURNS = 4          # release turn + 3 actions
SHIKAI_SKILL = 1.15       # Shikai passive: +15% skill power
_sp, _bt = K._sp, K._bt


def _txt(fa, en):
    return {"txt": (fa, en)}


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
    "bt": _bt("بازسازی سرخ", "Crimson Restructuring", 0.12, 2, "کانون‌بیراکی بنی‌هیمه آراتامه", "Kannonbiraki Benihime Aratame",
              mult=3.0, bf_foe=[{"def": -0.25, "t": 2}]),
    "b2": _sp("بازسازی", "Reconstruction", 0.15, 3, heal=0.35,
              **_txt("🧵 بدن دوباره دوخته شد: ۳۵٪ HP برگشت.", "🧵 The body is restitched: 35% HP restored.")),
    "b3": _sp("اصلاح بدن", "Body Modification", 0.12, 3, bf_self=[{"dmg": 0.30, "def": 0.25, "t": 2}],
              **_txt("💪 +۳۰٪ حمله و +۲۵٪ دفاع (۲ نوبت).", "💪 +30% attack and +25% defence (2 turns).")),
    "b4": _sp("بازسازی فضا", "Spatial Reconstruction", 0.12, 3, shield_cut=0.50,
              **_txt("🌀 نصف سپر دشمن از بین رفت.", "🌀 Half of the foe's shield is unmade.")),
    "bu": _sp("بازسازی مطلق", "Absolute Reconstruction", 0.30, 99, mult=4.5, pierce=0.30, heal=0.25,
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
    heads = {"base": ("⚪ حالت عادی (۱۰٪ جاخالی، ۱۰٪ ضدحمله)", "⚪ Normal (10% dodge, 10% counter)"),
             "shikai": ("🗡 شیکای (+۱۵٪ قدرت مهارت، ۱۵٪ آسیب کمتر)", "🗡 Shikai (+15% skill power, 15% less damage)"),
             "bankai": ("💥 بانکای (یک بار؛ +۲۰٪ حمله، ۲۰٪ آسیب کمتر، ۵٪ HP در هر نوبت)",
                        "💥 Bankai (once; +20% attack, 20% less damage, 5% HP per turn)")}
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
            out.append(f"{sp.get('ic', '🗡')} <b>{sp['fa' if fa else 'en']}</b> — " + " · ".join(parts))
    return out


K.specs_for, K.cast, K.passive, K.describe = specs_for, cast, passive, describe
K.on_shikai, K.on_bankai, K.on_bankai_end = on_shikai, on_bankai, on_bankai_end
