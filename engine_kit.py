"""Kit blades (Dec 8): Ryūjin Jakka / Zanka no Tachi (Yamamoto), Katen Kyōkotsu (Kyōraku) and, since Dec 15, Zangetsu (Ichigo).

Each of these blades has phases with their own buttons:
  base    - the normal powers          (before Shikai)
  shikai  - the Shikai powers          (the in-fight 🗡 Shikai button: 4 actions, then a 3 turn cooldown)
  bankai  - the Bankai powers          (the 👑 release: once per fight)
  horn    - Zangetsu only: Horn of Salvation, opened from inside the Bankai (2 actions)
`refresh(f)` rewrites the fighter's button slots (bt / b2 / b3 / b4 / b5 / bu) for the current phase, so the normal engine
rules (can(), cost, cooldown, the combat keyboard) keep working. `cast` resolves a slot of a kit blade.
Every number below is the number of the design text (percent / 100); change KIT_POWER to scale all damage at once.
"""
BLADES = ("zanka_no_tachi", "katen_kyokotsu", "zangetsu")
SLOTS = ("bt", "b2", "b3", "b4", "b5", "bu")
KIT_POWER = 1.0          # global damage scale of every kit ability (1.0 = the numbers of the design text)
SHIKAI_T = 5             # 4 actions after the release turn (the counter ticks at the start of each own turn)
SHIKAI_CD = 8            # counted from the release: 4 turns of shikai + 3 turns of cooldown (+1 for the release turn)
BANKAI_SEAL = 3          # turns without special skills after a Bankai ends
YAMAMOTO_BANKAI_TURNS = 3   # left=3: the release turn + 2 actions
BANKAI_POWER = 1.25      # Yamamoto's Bankai passive: +25% power of the Bankai skills

# ---- Zangetsu (Ichigo), Dec 15: normal / Shikai / Tensa Zangetsu (Bankai) / Horn of Salvation (inside the Bankai) ----
ZG_POWER = 1.2           # extra damage scale of every Zangetsu power (owner request: "make Tensa Zangetsu strong"); 1.0 = the plain design text
ZG_BANKAI_TURNS = 4      # left=4: the release turn + 3 actions (the design text says the Bankai lasts 3 turns)
ZG_HORN_TURNS = 3        # set on the turn the form opens; it ticks at the start of each own turn, so the form covers the next 2 actions
ZG_PASSIVE = {           # "The Power of All": attack / speed / damage reduction by phase. They replace each other, never stack
    "base": {"dmg": 0.10, "hoho": 0.10},
    "shikai": {"dmg": 0.15, "hoho": 0.15},
    "bankai": {"dmg": 0.25, "hoho": 0.25, "red": 0.15},
    "horn": {"dmg": 0.35, "hoho": 0.30, "red": 0.20},
}

# ---- Katen Kyōkotsu: the four acts of the Bankai. The first two entries are the LATE START (the nerf): the stage is being set. ----
KT_WINDUP = 2
KT_SCRIPT = ["wait"] * KT_WINDUP + ["a1", "a2", "a2", "a3", "a3", "a4"]
KT_DRAIN = {"pve": 0.15, "boss": 0.02, "pvp": 0.15}   # Act III: share of the foe's BASE pool lost per turn (a boss's pool is huge)
KT_ACT_NAMES = {
    "a1": ("پرده‌ی اول – ایچیدانمه: تامِرای‌کیزو نو واکاچیای", "Act I – Ichidanme: Tameraikizu no Wakachiai"),
    "a2": ("پرده‌ی دوم – نیدانمه: زانکی نو شیتونه", "Act II – Nidanme: Zanki no Shitone"),
    "a3": ("پرده‌ی سوم – ساندانمه: دانگیو نو فوچی", "Act III – Sandanme: Dangyo no Fuchi"),
    "a4": ("پرده‌ی پایانی – شیمه نو دان: ایتوکیری‌باسامی چیزومه نو نودوبوئه", "Final Act – Shime no Dan: Itokiribasami Chizome no Nodobue"),
}


def _sp(fa, en, cost, cd, **kw):
    return {"fa": fa, "en": en, "cost": cost, "cd": cd, **kw}


def _bt(fa, en, cost, cd, blade_fa, blade_en, **kw):
    return _sp(fa, en, cost, cd, kind="heavy", blade_fa=blade_fa, blade_en=blade_en, **kw)


_YAM_SHIKAI = {
    "b3": _sp("جوکاکو انجو: قلعه شعله‌ها", "Jōkaku Enjō: Fortress of Flames", 0.12, 4,
              bf_self=[{"red": 0.60, "t": 2}, {"wall": True, "t": 1}],
              txt=("🔥 دیواری از آتش دور میدان بالا رفت: ۶۰٪ آسیب کمتر و حمله‌ی مستقیم به یاماموتو ممکن نیست!",
                   "🔥 A wall of fire rises: 60% less damage taken and no direct attack can reach Yamamoto!")),
    "b4": _sp("اِنِتسو جیگوکو: جهنم شعله‌ها", "Ennetsu Jigoku: Hell of Flames", 0.15, 4, mult=3.5),
    "b5": _sp("گوکا: آتش ویرانگر", "Gōka: Annihilating Fire", 0.16, 4, mult=4.0,
              bf_foe=[{"def": -0.30, "t": 2}]),
    "bu": _sp("ریوجین جاکا: شمشیر شعله", "Ryūjin Jakka: Homura no Ken", 0.22, 5, mult=4.5, pierce=0.20, crit=0.35),
}
_YAM_BANKAI = {
    "b5": _sp("شرق – کیوکوجیتسوجین: تیغه‌ی خورشید", "East – Kyokujitsujin: Blade of the Sun", 0.20, 2,
              mult=5.0 * BANKAI_POWER, pierce=0.50, crit=0.30),
    "b3": _sp("غرب – زانجیتسو گوکوی: زره‌ی خورشید", "West – Zanjitsu Gokui: Armour of the Sun", 0.15, 2,
              bf_self=[{"red": 0.50, "thorns": 0.25, "dmg": 0.30, "t": 2}],   # with the Bankai passive (-40%) the total is -70%
              txt=("☀️ بدن یاماموتو به حرارت سطح خورشید رسید: ۷۰٪ آسیب کمتر، ۳۰٪ حمله‌ی بیشتر، و هر دشمنی که نزدیک شه می‌سوزه!",
                   "☀️ Yamamoto burns as hot as the sun: 70% less damage, +30% attack, and whoever strikes him up close is burned!")),
    "b4": _sp("جنوب – کاکا جومانوکوشی: ارتش مردگان آتشین", "South – Kaka Jūmanokushi: Army of Burning Dead", 0.18, 2,
              mult=3.5 * BANKAI_POWER, bf_foe=[{"dmg": -0.30, "t": 2}], fear=2),
    "bu": _sp("شمال – تنچی کایجین: خاکستر آسمان و زمین", "North – Tenchi Kaijin: Ash of Heaven and Earth", 0.30, 99,
              mult=6.5 * BANKAI_POWER, pierce=0.50, low_hp=(0.25, 0.20), once=True, id="zk_north"),
}
_KT_BASE = {
    "bt": _bt("ضربه‌ی دو شمشیر", "Dual Blade Strike", 0.08, 2, "کاتن کیوکوتسو", "Katen Kyōkotsu", mult=1.60),
    "b2": _sp("قدم سایه", "Shadow Step", 0.08, 3, bf_self=[{"dodge": 0.25, "t": 2}],
              txt=("👣 شونسوی توی سایه‌ها لغزید: ۲۵٪ شانس جاخالی بیشتر برای ۲ نوبت.", "👣 Shunsui slips into the shadows: +25% dodge for 2 turns.")),
    "b3": _sp("بازی تاکتیکی", "Tactical Play", 0.10, 3, bf_foe=[{"miss": 0.20, "t": 2}], bf_self=[{"hoho": 0.15, "t": 2}],
              txt=("🎲 حریف گیج شد: ۲۰٪ دقتش کم شد و سرعت شونسوی ۱۵٪ رفت بالا (۲ نوبت).",
                   "🎲 The foe is thrown off: -20% accuracy, and Shunsui is 15% faster (2 turns).")),
    "b4": _sp("ضربه‌ی غافلگیرکننده", "Unexpected Strike", 0.10, 3, mult=2.0, crit=0.25),
}
_KT_SHIKAI = {
    "bt": _bt("کاگه‌اونی: بازی سایه", "Kageoni: Shadow Tag", 0.10, 3, "کاتن کیوکوتسو", "Katen Kyōkotsu", mult=1.8333333333, pierce=0.25),
    "b2": _sp("ایرواونی: بازی رنگ‌ها", "Irooni: Colour Tag", 0.12, 3, mult=3.5, colour=True),
    "b3": _sp("داروما‌سان گا کورونده: بازی داروما", "Daruma-san ga Koronda: Daruma Game", 0.12, 4, daruma=True,
              txt=("🎎 «داروما‌سان گا کورونده!» اگه حریف تو نوبت بعدش تکون بخوره، ۳۰۰٪ آسیب می‌گیره و ۳۰٪ شانس داره نوبتش رو از دست بده!",
                   "🎎 «Daruma-san ga Koronda!» If the foe moves next turn it takes 300% damage and has a 30% chance to lose its turn!")),
    "b4": _sp("تاکااونی: بازی بلندی", "Takaoni: High Ground Tag", 0.12, 3, mult=3.2, bf_self=[{"dmg": 0.20, "t": 2}]),
}
COLOURS = (("قرمز", "red"), ("آبی", "blue"), ("زرد", "yellow"), ("سبز", "green"), ("بنفش", "purple"))

# ---- Zangetsu / Tensa Zangetsu (Ichigo Kurosaki). Percentages are the design text's; ZG_POWER scales every blow on top. ----
_ZG_BASE = {
    "bt": _bt("گتسوگا تنشو", "Getsuga Tenshō", 0.08, 2, "زانگتسو", "Zangetsu", mult=1.8),
    "b2": _sp("فلش‌استپ", "Flash Step", 0.08, 3, bf_self=[{"hoho": 0.25, "dodge": 0.15, "t": 2}],
              txt=("⚡ ایچیگو با فلش‌استپ ناپدید شد: ۲۵٪ سرعت و ۱۵٪ شانس جاخالی بیشتر برای ۲ نوبت.",
                   "⚡ Ichigo vanishes in a Flash Step: +25% speed and +15% dodge for 2 turns.")),
    "b3": _sp("ضربه‌ی هلال ماه", "Crescent Moon Strike", 0.10, 2, mult=2.0, crit=0.20),
    "b4": _sp("فشار روحی", "Spiritual Pressure", 0.10, 3, bf_self=[{"dmg": 0.20, "t": 2}], bf_foe=[{"def": -0.15, "t": 2}],
              txt=("🌑 فشار روحی ایچیگو میدان رو لرزوند: ۲۰٪ حمله‌ی بیشتر برای تو و ۱۵٪ دفاع کمتر برای حریف (۲ نوبت).",
                   "🌑 Ichigo's spiritual pressure shakes the field: +20% attack for you and -15% foe defence for 2 turns.")),
}
_ZG_SHIKAI = {
    "bt": _bt("گتسوگا تنشو", "Getsuga Tenshō", 0.10, 2, "زانگتسو", "Zangetsu", mult=2.8),
    "b2": _sp("گتسوگای تقویت‌شده", "Enhanced Getsuga", 0.12, 3, mult=3.3, pierce=0.20),
    "b3": _sp("نبرد پرسرعت", "High-Speed Combat", 0.10, 3, bf_self=[{"hoho": 0.35, "dmg": 0.20, "t": 2}],
              txt=("💨 ایچیگو سریع‌تر از چشم حریفه: ۳۵٪ سرعت و ۲۰٪ حمله‌ی بیشتر (۲ نوبت).",
                   "💨 Ichigo moves faster than the eye can follow: +35% speed and +20% attack for 2 turns.")),
    "b4": _sp("ضدگتسوگا", "Getsuga Counter", 0.12, 4, bf_self=[{"red": 0.35, "t": 2}], reflect=0.70,
              txt=("🔰 ایچیگو ضربه‌ی بعدی حریف رو منحرف می‌کنه: ۳۵٪ آسیب دفع میشه و موج انرژی به خود حریف برمی‌گرده!",
                   "🔰 Ichigo turns the next blow aside: 35% less damage, and a wave of energy is thrown back at the foe!")),
}
_ZG_BANKAI = {
    "bt": _bt("گتسوگا تنشوی حقیقی", "True Getsuga Tenshō", 0.12, 2, "تنسا زانگتسو", "Tensa Zangetsu", mult=4.2, pierce=0.25),
    "b2": _sp("گتسوگا جوجیشو", "Getsuga Jūjishō", 0.14, 2, mult=4.8),
    "b3": _sp("قدرت هالو-شینیگامی", "Hollow-Shinigami Power", 0.12, 3, bf_self=[{"dmg": 0.35, "hoho": 0.25, "t": 2}],
              txt=("🌗 قدرت هالو و شینیگامی یکی شد: ۳۵٪ حمله و ۲۵٪ سرعت بیشتر (۲ نوبت).",
                   "🌗 Hollow and Shinigami power as one: +35% attack and +25% speed for 2 turns.")),
    "b4": _sp("زنگتسو اورردرایو", "Zangetsu Overdrive", 0.16, 2, mult=4.5, crit=0.30),
    "b5": _sp("فرم شاخ رستگاری", "Horn of Salvation", 0.20, 99, mult=3.0, horn=True,
              txt=("🔱 «همه رو محافظت می‌کنم.» فرم شاخ رستگاری باز شد؛ تا ۲ نوبت قدرت هالو و بانکای با هم!",
                   "🔱 «I will protect everyone.» The Horn of Salvation opens: Hollow and Bankai power together for 2 turns!")),
}
_ZG_HORN = {
    "bt": _bt("گران ری گتسوگا تنشو", "Gran Rey Getsuga Tenshō", 0.14, 2, "تنسا زانگتسو", "Tensa Zangetsu", mult=5.5),
    "b2": _sp("سرو گتسوگا", "Cero Getsuga", 0.16, 2, mult=5.0, pierce=0.30),
    "b3": _sp("غریزه‌ی هالو", "Hollow Instinct", 0.12, 3, bf_self=[{"hoho": 0.45, "dmg": 0.35, "t": 2}],
              txt=("🐺 غریزه‌ی هالو بیدار شد: ۴۵٪ سرعت و ۳۵٪ حمله‌ی بیشتر (۲ نوبت).",
                   "🐺 The Hollow's instinct awakens: +45% speed and +35% attack for 2 turns.")),
    "b4": _sp("ضربه‌ی شاخ رستگاری", "Horn of Salvation Strike", 0.18, 2, mult=6.0, crit=0.35),
}
_ZG_FINAL = _sp("ترو زنگتسو: گتسوگای نهایی", "True Zangetsu: Final Getsuga", 0.30, 99, mult=6.5, pierce=0.40,
                bf_foe=[{"dmg": -0.30, "t": 2}], once=True, id="zg_final",
                txt=("🌑 ایچیگو تمام قدرتش رو تو یه گتسوگای آخر جمع کرد: حمله‌ی حریف ۳۰٪ کم میشه (۲ نوبت)!",
                     "🌑 Ichigo pours everything into one final Getsuga: the foe's attack drops 30% for 2 turns!"))
_ZG_BANKAI["bu"] = _ZG_FINAL
_ZG_HORN["bu"] = _ZG_FINAL
_ZG_PHASES = {"base": _ZG_BASE, "shikai": _ZG_SHIKAI, "bankai": _ZG_BANKAI, "horn": _ZG_HORN}


ICONS = {  # (blade, phase, slot) -> button icon
    ("zanka_no_tachi", "shikai", "b3"): "🏯", ("zanka_no_tachi", "shikai", "b4"): "🌋", ("zanka_no_tachi", "shikai", "b5"): "🔥",
    ("zanka_no_tachi", "shikai", "bu"): "⚔️", ("zanka_no_tachi", "bankai", "b5"): "☀️", ("zanka_no_tachi", "bankai", "b3"): "🛡",
    ("zanka_no_tachi", "bankai", "b4"): "💀", ("zanka_no_tachi", "bankai", "bu"): "🌋",
    ("katen_kyokotsu", "base", "b2"): "👣", ("katen_kyokotsu", "base", "b3"): "🎲", ("katen_kyokotsu", "base", "b4"): "⚡",
    ("katen_kyokotsu", "shikai", "b2"): "🎨", ("katen_kyokotsu", "shikai", "b3"): "🎎", ("katen_kyokotsu", "shikai", "b4"): "🏔",
}
for _ph, _icons in {"base": {"b2": "⚡", "b3": "🌙", "b4": "💠"}, "shikai": {"b2": "🖤", "b3": "💨", "b4": "🔰"},
                    "bankai": {"b2": "✖️", "b3": "🌗", "b4": "⚫", "b5": "🔱", "bu": "🌑"},
                    "horn": {"b2": "💀", "b3": "🐺", "b4": "🔱", "bu": "🌑"}}.items():
    for _slot, _ic in _icons.items():
        ICONS[("zangetsu", _ph, _slot)] = _ic


def _scaled(spec, k):
    s = dict(spec)
    if s.get("mult"):
        s["mult"] = round(s["mult"] * k * KIT_POWER, 3)
    return s


def specs_for(blade, phase, used=()):
    """{slot: spec or 'orig'} for the phase. 'orig' = keep the fighter's own technique / second ability (Yamamoto)."""
    out = {s: None for s in SLOTS}
    if blade == "zanka_no_tachi":
        if phase == "bankai":
            src = _YAM_BANKAI
        else:
            src = {"bt": "orig", "b2": "orig", **(_YAM_SHIKAI if phase == "shikai" else {})}
    elif blade == "zangetsu":
        src = _ZG_PHASES.get(phase, _ZG_BASE)
    else:
        if phase == "bankai":
            src = {}
        else:
            src = _KT_SHIKAI if phase == "shikai" else _KT_BASE
    if blade == "zangetsu":
        k = ZG_POWER
    else:
        k = 1.20 if (blade == "katen_kyokotsu" and phase == "shikai") else 1.0   # Theatrical Master in Shikai: +20% skill power
    for slot, sp in src.items():
        if sp == "orig":
            out[slot] = "orig"
        elif not (sp.get("once") and sp.get("id") in used):
            out[slot] = _scaled(sp, k)
            ic = ICONS.get((blade, phase, slot))
            if ic:
                out[slot]["ic"] = ic
    return out


# ---------------------------------------------------------------- engine helpers (imported lazily: engine imports this module)
def _E():
    import engine
    return engine


def is_kit(f) -> bool:
    return bool(f.get("kit"))


def phase(f) -> str:
    if f["form"]["on"] == 2:
        if (f.get("kit") or {}).get("id") == "zangetsu" and int(_E()._x(f).get("horn", 0)) > 0:
            return "horn"   # Horn of Salvation: opened from inside the Bankai
        return "bankai"
    return "shikai" if int(_E()._x(f).get("sh_t", 0)) > 0 else "base"


def init_fighter(f):
    """Call once when the fighter is built (service_combat.build_player). No-op for any other blade."""
    # Kit blades own their phase-specific buttons. Katen can have no legacy base bt/b2/bu
    # slot, but must still initialize so its scripted Bankai and Shikai kit are active.
    if f.get("blade") not in BLADES:
        return
    f["kit"] = {"id": f["blade"], "bt0": f.get("bt"), "b20": f.get("b2"), "ph": ""}
    f["b3"] = f["b4"] = f["b5"] = f["bu"] = None
    refresh(f)


def refresh(f):
    """Put the current phase's powers on the buttons. A phase change clears the cooldowns of the slots."""
    if not is_kit(f):
        return
    E = _E()
    x = E._x(f)
    ph = phase(f)
    k = f["kit"]
    sp = specs_for(k["id"], ph, tuple(x.get("kit_used") or ()))
    for slot in SLOTS:
        v = sp[slot]
        if v == "orig":
            v = k["bt0"] if slot == "bt" else k["b20"]
        f[slot] = v
    if k["id"] == "zangetsu":   # "The Power of All": the passive of the current phase replaces the previous one
        _drop_bf(f, "kit_pass")
        E.add_bf(f, {**ZG_PASSIVE[ph], "t": 999}, "z", "kit_pass")   # owner "z": nobody's turn ticks it down
    if k.get("ph") != ph:
        k["ph"] = ph
        for key in ("tcd", "b2_cd", "b3_cd", "b4_cd", "b5_cd", "bu_cd"):
            x[key] = 0


def can_release(f) -> bool:
    """A kit blade's Bankai is once per fight."""
    return not (is_kit(f) and E_x(f).get("bk_used"))


def E_x(f):
    return _E()._x(f)


def text(ev, a, fa, en, d=""):
    ev.append({"k": "kit", "a": a, "d": d, "fa": fa, "en": en})


# ---------------------------------------------------------------- shikai / bankai lifecycle
def shikai_can(f) -> bool:
    x = E_x(f)
    return int(x.get("sh_t", 0)) <= 0 and int(x.get("sh_cd", 0)) <= 0 and f["form"]["on"] != 2


def on_shikai(state, side, ev):
    E = _E()
    f = state[side]
    x = E._x(f)
    x["sh_t"], x["sh_cd"] = SHIKAI_T, SHIKAI_CD
    if f["kit"]["id"] == "zanka_no_tachi":   # +25% fire attacks, -20% damage taken, 15% to burn the foe with every attack
        E.add_bf(f, {"dmg": 0.25, "red": 0.20, "burn_p": 0.15, "t": SHIKAI_T}, side, "kit_shikai")
    refresh(f)
    msgs = {"katen_kyokotsu": ("🎭 شیکای: قدرت‌های جدید باز شد!", "🎭 Shikai: new powers open!"),
            "zangetsu": ("⚫ شیکای: زانگتسو آزاد شد؛ قدرت‌های جدید باز شد!", "⚫ Shikai: Zangetsu is released; new powers open!")}
    fa, en = msgs.get(f["kit"]["id"], ("🔥 شیکای: قدرت‌های آتشین باز شد!", "🔥 Shikai: the fire powers open!"))
    text(ev, f["name"], fa, en)


def _drop_bf(f, tag):
    x = f.get("x") or {}
    if x.get("bf"):
        x["bf"] = [b for b in x["bf"] if b.get("tag") != tag]


def on_bankai(state, side, ev):
    """Called by the 👑 release right after the form opens, before anything reads form['left']."""
    E = _E()
    f = state[side]
    x = E._x(f)
    x["bk_used"], x["awake"], x["sh_t"], x["kit_used"], x["kt_i"], x["kt_share"] = 1, 0, 0, [], 0, 0
    _drop_bf(f, "kit_shikai")
    if f["kit"]["id"] == "zanka_no_tachi":
        f["form"].update(mult=1.0, left=YAMAMOTO_BANKAI_TURNS)
        E.add_bf(f, {"dmg": 0.40, "red": 0.40, "thorns": 0.20, "t": YAMAMOTO_BANKAI_TURNS}, side, "kit_bankai")  # +40% attack, -40% taken, burns close attackers
    elif f["kit"]["id"] == "zangetsu":
        x["horn"] = 0
        f["form"].update(mult=1.0, left=ZG_BANKAI_TURNS)
    else:
        f["form"].update(mult=1.0, left=len(KT_SCRIPT) + 1)
        text(ev, f["name"], "🎭 پرده‌ی تئاتر داره بالا می‌ره... نمایش با دو نوبت تأخیر شروع میشه!",
             "🎭 The curtain is rising... the play begins after a two-turn delay!")
    refresh(f)


def on_bankai_end(state, side, ev):
    E = _E()
    f = state[side]
    x = E._x(f)
    x["kt_share"] = 0
    _drop_bf(f, "kit_bankai")
    if f["kit"]["id"] == "zangetsu":   # no seal for Ichigo: Tensa Zangetsu is once per fight anyway
        x["horn"] = 0
        x["tcd"] = 0
        refresh(f)
        x["tcd"] = 0
        text(ev, f["name"], "🌑 بانکای تموم شد؛ ایچیگو به حالت عادی برگشت.", "🌑 The Bankai ends; Ichigo returns to his normal state.")
        return
    E.add_bf(f, {"seal": True, "t": BANKAI_SEAL}, side, "kit_seal")   # no special skills for 3 turns
    refresh(f)
    text(ev, f["name"], "🥀 بانکای تموم شد؛ تا ۳ نوبت مهارت ویژه ممکن نیست.", "🥀 The Bankai ends; no special skills for 3 turns.")


def turn_start(state, side, rng, ev):
    """Own turn start (engine.start_turn): shikai timer, Daruma timer, and the scripted acts of Katen's Bankai."""
    E = _E()
    f = state[side]
    x = E._x(f)
    if int(x.get("daruma", 0)) > 0:
        x["daruma"] -= 1
    if not is_kit(f):
        return
    if int(x.get("sh_cd", 0)) > 0:
        x["sh_cd"] -= 1
    if int(x.get("sh_t", 0)) > 0:
        x["sh_t"] -= 1
        if x["sh_t"] <= 0:
            x["sk"] = 0
            refresh(f)
            text(ev, f["name"], "🔚 شیکای تموم شد.", "🔚 Shikai has ended.")
    if int(x.get("horn", 0)) > 0:   # Horn of Salvation timer (Zangetsu only)
        x["horn"] -= 1
        if x["horn"] <= 0:
            refresh(f)
            text(ev, f["name"], "🔚 فرم شاخ رستگاری تموم شد.", "🔚 The Horn of Salvation has ended.")
    if f["kit"]["id"] == "katen_kyokotsu" and f["form"]["on"] == 2:
        _katen_script(state, side, rng, ev)


def _foe_kind(state, foe):
    return "boss" if foe.get("foe") in _E().BOSS_FOES else "pvp" if (state.get("pvp") and not foe.get("wild")) else "pve"


def _katen_script(state, side, rng, ev):
    E = _E()
    f, foe = state[side], state["b" if side == "a" else "a"]
    x = E._x(f)
    i = int(x.get("kt_i", 0))
    x["kt_share"] = 0                                 # the shared wounds of Act I last one round
    if i >= len(KT_SCRIPT) or foe["hp"] <= 0:
        return
    step = KT_SCRIPT[i]
    x["kt_i"] = i + 1
    first = i == 0 or KT_SCRIPT[i - 1] != step
    if step == "wait":
        text(ev, f["name"], "🎭 پرده هنوز بالا نرفته... صحنه داره آماده میشه.", "🎭 The curtain has not risen yet... the stage is being set.")
        return
    if first:
        fa, en = KT_ACT_NAMES[step]
        text(ev, f["name"], "🎭 <b>" + fa + "</b>", "🎭 <b>" + en + "</b>", foe["name"])
    if step == "a1":
        x["kt_share"] = 1
        text(ev, f["name"], "🪢 زخم‌ها بین شونسوی و حریف تقسیم میشه: هر آسیبی که یکی بگیره، اون یکی هم می‌گیره!",
             "🪢 Every wound is shared: whatever one takes, the other takes too!")
    elif step == "a2":
        if first:
            E.add_bf(foe, {"dmg": -0.40, "def": -0.30, "t": 2}, side, "kit_a2")
        E._deal(state, side, 1.2 * KIT_POWER, rng, ev, "bt", allow_procs=False)
    elif step == "a3":
        if first:
            E.add_bf(foe, {"dmg": -0.50, "hoho": -0.50, "noregen": True, "t": 2}, side, "kit_a3")
        d = max(1, int(foe["max_hp"] / max(1.0, float(foe.get("hpk", 1.0))) * KT_DRAIN[_foe_kind(state, foe)]))
        foe["hp"] = max(0, foe["hp"] - d)
        ev.append({"k": "dot", "d": foe["name"], "n": d, "fx": "kt_drain"})
    elif step == "a4":
        power = 6.0 * KIT_POWER
        if foe["hp"] < foe["max_hp"] * 0.25:
            power *= 1.25
        x["kt_unavoid"] = 1                            # the final act takes hold of the foe: it cannot be dodged
        try:
            E._deal(state, side, power, rng, ev, "bt", allow_procs=False, extra_pierce=0.40)
        finally:
            x["kt_unavoid"] = 0


# ---------------------------------------------------------------- casting a slot
def cast(state, side, action, rng, ev):
    E = _E()
    f, foe = state[side], state["b" if side == "a" else "a"]
    x = E._x(f)
    spec = f[action]
    f["re"] -= int(f["max_re"] * spec["cost"])
    x["tcd" if action == "bt" else action + "_cd"] = spec["cd"]
    ev.append({"k": "b2", "a": f["name"], "fa": spec["fa"], "en": spec["en"], "bk": 1})
    if spec.get("once"):
        x.setdefault("kit_used", []).append(spec["id"])
    if spec.get("colour"):
        c = COLOURS[rng.randrange(len(COLOURS))]
        text(ev, f["name"], f"🎨 شونسوی رنگ «{c[0]}» رو انتخاب کرد و به همون قسمت ضربه زد!",
             f"🎨 Shunsui picks {c[1]} and strikes the part of the foe that colour!", foe["name"])
    if spec.get("crit"):
        E.add_bf(f, {"crit": spec["crit"], "t": 1}, side, "kit_tmp")
    if spec.get("mult"):
        power = spec["mult"]
        lh = spec.get("low_hp")
        if lh and foe["hp"] < foe["max_hp"] * lh[0]:
            power *= 1 + lh[1]
        E._deal(state, side, power, rng, ev, "bt", allow_procs=True, extra_pierce=spec.get("pierce", 0.0))
    _drop_bf(f, "kit_tmp")
    if foe["hp"] > 0:
        for b in spec.get("bf_foe", ()):
            E.add_bf(foe, dict(b), side)
        if spec.get("fear"):
            E.add_fx(foe, "fear", int(spec["fear"]))
            text(ev, f["name"], "😨 فشار روحی سنگینی روی {d} افتاد!", "😨 A crushing dread falls on {d}!", foe["name"])
        if spec.get("daruma"):
            E._x(foe)["daruma"] = 2
    if f["hp"] > 0:
        for b in spec.get("bf_self", ()):
            E.add_bf(f, dict(b), side)
        if spec.get("reflect"):   # Getsuga Counter: the next blow that lands is partly thrown back (engine._apply reads x["refl"])
            x["refl"] = float(spec["reflect"])
    if spec.get("txt"):
        text(ev, f["name"], spec["txt"][0], spec["txt"][1], foe["name"])
    if spec.get("once"):
        refresh(f)
    if spec.get("horn"):   # Horn of Salvation: the Bankai powers turn into the horn powers for the next 2 actions
        x["horn"] = ZG_HORN_TURNS
        refresh(f)


def daruma(state, side, action, rng):
    """Before `side` acts: a foe caught in Daruma-san ga Koronda that moves (anything but a Guard) pays for it. Returns events."""
    E = _E()
    f = state[side]
    x = E._x(f)
    if int(x.get("daruma", 0)) <= 0 or action in ("df", "sd"):
        return []
    x["daruma"] = 0
    ev = []
    other = "b" if side == "a" else "a"
    text(ev, f["name"], "🎎 تکون خوردی! {d} حرکتت رو دید!", "🎎 You moved! {d} saw it!", state[other]["name"])
    E._deal(state, other, 3.0 * KIT_POWER, rng, ev, "bt", allow_procs=False)
    if f["hp"] > 0 and rng.random() < 0.30:
        E.add_fx(f, "skip", 1)
        ev.append({"k": "fx", "a": state[other]["name"], "d": f["name"], "fx": "freeze"})
    return ev


# ---------------------------------------------------------------- passives and damage hooks
def passive(f) -> dict:
    """Katen's Theatrical Master: dodge / counter chance / damage reduction by phase (Yamamoto's passives are buffs)."""
    if not is_kit(f) or f["kit"]["id"] != "katen_kyokotsu":
        return {"dodge": 0.0, "counter": 0.0, "red": 0.0}
    if phase(f) == "shikai":
        return {"dodge": 0.15, "counter": 0.10, "red": 0.15}
    return {"dodge": 0.10, "counter": 0.10, "red": 0.0}


def share(state, att, dfn, dmg, ev):
    """Act I: every wound is shared. The attacker takes the same wound the target just took; the mirrored wound is never
    lethal (it leaves 1 HP) and ignores shields."""
    for holder in (att, dfn):
        if is_kit(holder) and (holder.get("x") or {}).get("kt_share"):
            n = min(int(dmg), int(att["hp"]) - 1)
            if n > 0:
                att["hp"] -= n
                ev.append({"k": "kit_share", "a": dfn["name"], "d": att["name"], "n": n})
            return


# ---------------------------------------------------------------- text for the blade panel
def describe(blade, fa: bool):
    """Panel lines (HTML) for the phases of a kit blade."""
    def pct(v):
        return f"{int(round(v * 100))}٪" if fa else f"{int(round(v * 100))}%"

    def line(sp):
        ex = []
        if sp.get("mult"):
            ex.append(f"{pct(sp['mult'])} آسیب" if fa else f"{pct(sp['mult'])} damage")
        if sp.get("pierce"):
            ex.append(f"{pct(sp['pierce'])} نادیده‌گرفتن دفاع" if fa else f"ignores {pct(sp['pierce'])} defence")
        if sp.get("crit"):
            ex.append(f"{pct(sp['crit'])} شانس کریت" if fa else f"{pct(sp['crit'])} crit chance")
        if sp.get("low_hp"):
            ex.append(f"+{pct(sp['low_hp'][1])} اگه HP دشمن زیر {pct(sp['low_hp'][0])}" if fa else f"+{pct(sp['low_hp'][1])} if foe HP < {pct(sp['low_hp'][0])}")
        if sp.get("once"):
            ex.append("فقط یک بار" if fa else "once only")
        if sp.get("txt"):
            ex.append(sp["txt"][0 if fa else 1])
        ic = sp.get("ic", "🗡")
        tail = (f" · هزینه {pct(sp['cost'])}" if fa else f" · cost {pct(sp['cost'])}")
        if sp["cd"] < 99:
            tail += (f" · کول‌داون {sp['cd']}" if fa else f" · cooldown {sp['cd']}")
        return f"{ic} <b>{sp['fa' if fa else 'en']}</b> — " + " · ".join(ex) + tail

    head = {"base": ("⚪ حالت عادی", "⚪ Normal"), "shikai": (f"🗡 شیکای ({SHIKAI_T - 1} نوبت، {SHIKAI_CD - SHIKAI_T} نوبت کول‌داون)",
                                                      f"🗡 Shikai ({SHIKAI_T - 1} turns, {SHIKAI_CD - SHIKAI_T} turn cooldown)"),
            "bankai": ("💥 بانکای (فقط یک بار در مبارزه)", "💥 Bankai (once per fight)"),
            "horn": ("🔱 فرم شاخ رستگاری (۲ نوبت، فقط داخل بانکای)", "🔱 Horn of Salvation (2 turns, only inside the Bankai)")}
    out = []
    phases = ("base", "shikai", "bankai") + (("horn",) if blade == "zangetsu" else ())
    for ph in phases:
        sp = specs_for(blade, ph)
        items = [v for v in sp.values() if isinstance(v, dict)]
        if blade == "zanka_no_tachi" and ph != "bankai":
            if ph == "base":
                out.append(f"<b>{head[ph][0 if fa else 1]}</b>")
                out.append("🗡 " + ("تکنیک و مهارت دوم ریوجین جاکا" if fa else "Ryūjin Jakka's technique and second ability"))
                continue
        if not items and blade == "katen_kyokotsu" and ph == "bankai":
            out.append(f"<b>{head[ph][0 if fa else 1]}</b>")
            for k_ in ("a1", "a2", "a3", "a4"):
                out.append("🎭 " + KT_ACT_NAMES[k_][0 if fa else 1])
            out.append(("⏳ شروع با ۲ نوبت تأخیر؛ پرده‌ها به‌ترتیب و خودکار اجرا میشن؛ بعدش ۳ نوبت مهارت ویژه قفله."
                        if fa else "⏳ Starts after a 2-turn delay; the acts run in order, automatically; special skills are sealed for 3 turns afterwards."))
            continue
        out.append(f"<b>{head[ph][0 if fa else 1]}</b>")
        if blade == "zanka_no_tachi" and ph == "shikai":
            out.append("🔥 " + ("+۲۵٪ قدرت آتش · ۲۰٪ آسیب کمتر · ۱۵٪ شانس سوزاندن با هر حمله" if fa else "+25% fire power · 20% less damage taken · 15% to burn with every attack"))
        if blade == "zanka_no_tachi" and ph == "bankai":
            out.append("☀️ " + ("+۴۰٪ حمله · ۴۰٪ آسیب کمتر · +۲۵٪ قدرت مهارت‌های بانکای · مهاجم نزدیک می‌سوزه · حداکثر ۲ نوبت" if fa
                              else "+40% attack · 40% less damage · +25% Bankai skill power · close attackers burn · 2 turns at most"))
        if blade == "katen_kyokotsu" and ph == "shikai":
            out.append("🎭 " + ("پسیو: ۲۰٪ قدرت مهارت بیشتر · ۱۵٪ جاخالی · ۱۵٪ آسیب کمتر" if fa else "Passive: +20% skill power · 15% dodge · 15% less damage"))
        if blade == "katen_kyokotsu" and ph == "base":
            out.append("🎭 " + ("پسیو: ۱۰٪ جاخالی · ۱۰٪ ضدحمله" if fa else "Passive: 10% dodge · 10% counter"))
        if blade == "zangetsu":
            p = ZG_PASSIVE[ph]
            parts_fa = [f"+{pct(p['dmg'])} حمله", f"+{pct(p['hoho'])} سرعت"] + ([f"{pct(p['red'])} آسیب کمتر"] if p.get("red") else [])
            parts_en = [f"+{pct(p['dmg'])} attack", f"+{pct(p['hoho'])} speed"] + ([f"{pct(p['red'])} less damage taken"] if p.get("red") else [])
            out.append("🌑 " + (("پسیو «قدرتِ همه»: " + " · ".join(parts_fa)) if fa else ("Passive «The Power of All»: " + " · ".join(parts_en))))
        out += [line(v) for v in items]
    return out
