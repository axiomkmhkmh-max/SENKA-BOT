"""Dec 16: the world boss fights back (boss raid).

Until now a world boss never touched anyone: a player pressed Attack, the shared HP bar dropped, and that was the whole fight.
This module makes every hit a real exchange. It is a hook module in the same style as dec12_patch.py: nothing in service_world.py,
render.py or handlers_combat.py is edited, install() wraps three things once at start-up (main.py -> dec12_patch.install()):

  * service_world.boss_hit  -> after the player's strike lands, the boss answers that player (same call, no extra button).
  * render.boss_text        -> the boss panel gets a raid block: signature move, fighters, who is down, the last boss strikes.
  * the "bh" button handler -> the popup shows what the boss did back (damage, HP left, KO, bind ...).
Every part is fail-safe: if anything here raises, the player's hit is still counted exactly as before.

How a raid works
  * HP persists for the whole life of one boss. Each player has a raid HP bar (boss_sessions.rp.<uid>) that refills over time
    (REGEN per minute) and is the player's real max HP (build_player), so levels, Hakuda, armour, Hohō dodge, mitigation artifacts and
    revive artifacts (Armor of the Undying King, Hōgyoku ...) all matter.
  * Every strike the boss answers with is a share of the player's max HP: stronger bosses hit harder, the level gap counts, the boss
    gets +18% / +40% in phase 2 / 3, the player's own defence and dodge cut it down, and one blow never takes more than HIT_CAP.
  * Reaching 0 HP knocks the player out for 40-110 seconds (longer for stronger bosses). They come back with 40% HP.
  * Signature move: every few boss strikes (7 / 6 / 5 by phase) the boss uses a move of its own type, see MOVES:
        heavy (crush), cero (cannot be dodged), multi (3 quick blows), bind (the target cannot strike for a few seconds),
        drain (the boss heals), rend (bleed), inferno (burn), venom (poison), wither (max HP shrinks), berserk (guaranteed crit).
    Which move a boss uses follows its trait (data_bosses) and, for a few iconic bosses, its name (NAMED).
  * Shockwave: on a timer (45 / 36 / 28 s, shorter for stronger bosses) the boss hits EVERY recently active fighter for a share of max HP.
    It never knocks anyone out by itself (it leaves at least 1 HP), so the next strike is the dangerous one.
  * Traits now work both ways: bleed / burn / poison stack damage over time, decay shrinks max HP, armor reflects a little of every
    blow, regen / drain heals the boss, illusion can bind, dodge answers an evaded blow with a riposte, enrage hits harder as it dies.

Tune CFG below. One knob each. Set game setting boss_fight_on = 0 to switch the whole thing off without a deploy.
The pure functions at the top (exchange, aoe_hit, move_of ...) import nothing from the bot, so tests can load this file on its own.
"""
import contextvars
import logging
import random
import sys
import time

log = logging.getLogger("senka.dec16")

CFG = {
    "base_share": (0.042, 0.068),   # share of the player's max HP one plain boss strike takes, weakest .. strongest boss (before gap and phase)
    "gap": (-0.35, 0.80, 60.0),     # level gap (boss - player) / 60, clamped to -0.35 .. +0.80, added to the strike (a much lower level hurts more)
    "phase_mult": {1: 1.00, 2: 1.18, 3: 1.40},
    "crit_p": 0.10, "crit_k": 1.5,
    "hit_cap": 0.30,                # one normal blow never takes more than this share of max HP (same idea as data_misc.BOSS_HIT_CAP)
    "sig_cap": 0.42,                # ... and a signature blow never more than this
    "def_floor": 0.40,              # armour can cut a strike down to 40% at most
    "regen_per_min": 0.25,          # share of max HP a fighter recovers per minute (poison halves it)
    "down_base": 40, "down_tier": 70,   # seconds knocked out: 40 s .. 110 s
    "revive_hp": 0.40,              # share of max HP they come back with
    "sig_every": {1: 7, 2: 6, 3: 5},    # a signature move every N boss strikes (counted over everyone's hits)
    "aoe_interval": {1: 45.0, 2: 36.0, 3: 28.0}, "aoe_tier_cut": 0.30,  # seconds between shockwaves, up to 30% shorter for the strongest bosses
    "aoe_share": {1: 0.05, 2: 0.07, 3: 0.09},   # share of max HP a shockwave takes (never below 1 HP)
    "aoe_window": 90.0,             # only fighters who struck in the last 90 s are caught by a shockwave
    "aoe_dodge_k": 0.6,             # a shockwave is dodged this share as often as a single blow
    "dot": {"bleed": 0.012, "burn": 0.018, "poison": 0.015},   # share of max HP per stack, ticked once per exchange; a stack is removed each tick
    "dot_max": 4, "decay_per_stack": 0.04, "decay_max": 5,
    "proc": {"bleed": ("b", 0.30), "burn": ("bn", 0.30), "poison": ("p", 0.35), "decay": ("dc", 0.25)},   # chance a normal strike adds a stack
    "bind_s": (8, 6),               # signature bind: 8 s .. 14 s without striking (stronger boss = longer)
    "illusion_bind": (0.12, 4),     # illusion bosses: 12% of normal strikes bind for 4 s
    "thorns": 0.015,                # armor bosses: share of max HP the attacker loses on a strike that lands (never kills)
    "drain_cap": 0.004,             # a draining boss heals at most this share of its max HP per strike
    "grace": (2, 0.6),              # a fighter's first 2 exchanges are at 60%: no instant punishment for walking in
}

TRAIT_K = {"armor": 0.95, "regen": 0.95, "dodge": 0.90, "poison": 0.95, "illusion": 0.95, "enrage": 1.05}
ENRAGE_K = 0.35   # enrage bosses: up to +35% strike power as their HP runs out

# kind -> parameters of the signature move
MOVES = {
    "heavy":   {"power": 2.00},
    "cero":    {"power": 1.80, "unavoid": True, "soft": True},
    "multi":   {"power": 0.75, "hits": 3},
    "bind":    {"power": 1.10, "bind": True},
    "drain":   {"power": 1.30, "drain": 0.40},
    "rend":    {"power": 1.40, "fx": ("b", 2)},
    "inferno": {"power": 1.30, "fx": ("bn", 2)},
    "venom":   {"power": 1.20, "fx": ("p", 2)},
    "wither":  {"power": 1.20, "fx": ("dc", 2)},
    "berserk": {"power": 1.90, "crit": True},
}

# trait -> (kind, name fa, name en)
BY_TRAIT = {
    "bleed":    ("rend", "برش زخم‌گشا", "Rending Slash"),
    "armor":    ("heavy", "سقوط آهنین", "Iron Crush"),
    "enrage":   ("berserk", "جنون خون", "Blood Frenzy"),
    "regen":    ("drain", "بلعیدن روح", "Soul Devour"),
    "dodge":    ("multi", "رقص تیغه‌ها", "Blade Dance"),
    "decay":    ("wither", "نفس پوسیدگی", "Breath of Decay"),
    "burn":     ("inferno", "شعله‌ی نابودگر", "Annihilating Flame"),
    "poison":   ("venom", "نیش زهرآگین", "Venomous Fang"),
    "illusion": ("bind", "سراب بی‌پایان", "Endless Mirage"),
}
# a few iconic bosses keep their own canon move (name_en in data_bosses)
NAMED = {
    "Zaraki":            ("berserk", "ضربه‌ی بی‌مهار", "Unbound Slaughter"),
    "Yamamoto":          ("inferno", "ریوجین جاکا: شعله‌ی هزارساله", "Ryūjin Jakka: Thousand-Year Flame"),
    "Aizen":             ("bind", "کانزن سایمین", "Kanzen Saimin"),
    "Ulquiorra":         ("cero", "سرو اوسکوراس", "Cero Oscuras"),
    "Grimmjow":          ("rend", "دسگارون", "Desgarrón"),
    "Starrk":            ("cero", "زوزه‌ی گرگ‌ها", "Howl of the Wolves"),
    "Byakuya Kuchiki":   ("multi", "سنبون‌زاکورا کاگه‌یوشی", "Senbonzakura Kageyoshi"),
    "Hollow Ichigo":     ("berserk", "گتسوگای سیاه", "Black Getsuga"),
    "Ichigo Kurosaki":   ("heavy", "گتسوگا تنشو", "Getsuga Tenshō"),
    "Yhwach":            ("drain", "ربودن ریاتسو", "Reiatsu Plunder"),
    "Toshiro Hitsugaya": ("bind", "زندان یخ: هیورینمارو", "Hyōrinmaru: Ice Prison"),
}
# bosses without a trait: the move follows what kind of creature the name says
KEYWORDS = (
    (("hollow", "menos", "gillian", "vasto", "adjuchas", "maw", "crawler", "fisher", "abyss", "arrancar", "espada"),
     ("cero", "سرو ویرانگر", "Devastating Cero")),
    (("sternritter", "archer", "star cross", "quincy", "valkyrie"), ("cero", "هایلیگ پفایل", "Heilig Pfeil")),
)
DEFAULT_MOVE = ("heavy", "ضربه‌ی کوبنده", "Crushing Blow")

AOE_NAME = {
    "burn": ("موج شعله", "Flame Wave"), "poison": ("ابر زهر", "Venom Cloud"), "decay": ("موج پوسیدگی", "Wave of Decay"),
    "bleed": ("طوفان تیغه", "Blade Storm"), "illusion": ("موج سراب", "Mirage Surge"),
}
AOE_DEFAULT = ("موج ریاتسو", "Reiatsu Shockwave")

TXT = {
    "fa": {
        "raid": "نبرد با باس", "sig": "حرکت ویژه", "fighters": "رزمنده‌ها", "down": "از پا افتاده", "strikes": "ضربه‌های باس",
        "f_hit": "👹 {u} −{n}", "f_dodge": "💨 {u} جاخالی داد", "f_sig": "☄️ {u} ← «{m}» −{n}", "f_ko": " 💀",
        "f_aoe": "🌋 «{m}» — {n} نفر", "every": "هر {n} ضربه‌ی باس",
        "a_hit": "👹 −{n} ❤️{p}٪", "a_dodge": "👹💨 جاخالی! ❤️{p}٪", "a_sig": "☄️ «{m}» −{n} ❤️{p}٪",
        "a_sig_dodge": "☄️ «{m}» 💨 ❤️{p}٪",
        "a_ko": "💀 «{m}» از پا افتادی! {s} ثانیه", "a_rev": "✨ از مرگ برگشتی! ❤️{p}٪", "a_bind": "⛓ {s} ثانیه بسته شدی",
        "a_aoe": "🌋 موج −{n}", "a_dot": "🩸−{n}",
        "down_alert": "💀 از پا افتاده‌ای؛ {s} ثانیه‌ی دیگر برمی‌گردی.",
    },
    "en": {
        "raid": "Boss raid", "sig": "Signature move", "fighters": "Fighters", "down": "Knocked out", "strikes": "Boss strikes",
        "f_hit": "👹 {u} −{n}", "f_dodge": "💨 {u} dodged", "f_sig": "☄️ {u} ← «{m}» −{n}", "f_ko": " 💀",
        "f_aoe": "🌋 «{m}» — {n} fighters", "every": "every {n} boss strikes",
        "a_hit": "👹 −{n} ❤️{p}%", "a_dodge": "👹💨 dodged! ❤️{p}%", "a_sig": "☄️ «{m}» −{n} ❤️{p}%",
        "a_sig_dodge": "☄️ «{m}» 💨 ❤️{p}%",
        "a_ko": "💀 «{m}» knocked you out! {s}s", "a_rev": "✨ You came back from death! ❤️{p}%", "a_bind": "⛓ bound for {s}s",
        "a_aoe": "🌋 wave −{n}", "a_dot": "🩸−{n}",
        "down_alert": "💀 You are knocked out; back in {s}s.",
    },
}


# ====================================================================================================================
# pure core (no bot imports)
# ====================================================================================================================
def move_of(name_en, trait) -> tuple:
    """(kind, name fa, name en) of this boss's signature move."""
    if name_en in NAMED:
        return NAMED[name_en]
    if trait in BY_TRAIT:
        return BY_TRAIT[trait]
    low = (name_en or "").lower()
    for words, mv in KEYWORDS:
        if any(w in low for w in words):
            return mv
    return DEFAULT_MOVE


def aoe_name(trait) -> tuple:
    return AOE_NAME.get(trait, AOE_DEFAULT)


def phase_of(hp, max_hp) -> int:
    f = hp / max(1, max_hp)
    return 1 if f > 0.6 else 2 if f > 0.3 else 3


def boss_view(doc, tier) -> dict:
    """The few numbers of a boss session that the strike maths needs."""
    mx = max(1, int(doc.get("max_hp", 1)))
    hp = max(0, int(doc.get("hp", mx)))
    lvl = int(doc.get("level", 1))
    return {"level": lvl, "tier": float(tier), "trait": doc.get("trait"), "atk": 20 + lvl * 7, "phase": phase_of(hp, mx),
            "hp_frac": hp / mx, "max_hp": mx, "name_en": doc.get("name_en", "")}


def _share(boss, prof) -> float:
    lo, hi = CFG["base_share"]
    base = lo + (hi - lo) * float(boss["tier"])
    g_lo, g_hi, g_div = CFG["gap"]
    gap = max(g_lo, min(g_hi, (float(boss["level"]) - float(prof["level"])) / g_div))
    s = base * (1.0 + gap) * CFG["phase_mult"][int(boss["phase"])]
    s *= TRAIT_K.get(boss.get("trait"), 1.0)
    if boss.get("trait") == "enrage":
        s *= 1.0 + ENRAGE_K * (1.0 - float(boss["hp_frac"]))
    return s


def _mit(prof, boss) -> float:
    """Armour: atk / (atk + 0.6 * defence), never below def_floor. `defence` is the engine's total_def of the player."""
    atk = max(1.0, float(boss["atk"]))
    return max(CFG["def_floor"], atk / (atk + 0.6 * max(0.0, float(prof["defense"]))))


def _blow(prof, boss, rng, power=1.0, unavoid=False, soft=False, force_crit=False, scale=1.0) -> dict:
    """One blow of the boss on one player: {"d": damage, "dodged": bool, "crit": bool}."""
    if not unavoid and rng.random() < float(prof["dodge"]):
        return {"d": 0, "dodged": True, "crit": False}
    mx = max(1, int(prof["max_hp"]))
    share = _share(boss, prof) * power * rng.uniform(0.88, 1.12) * scale
    crit = bool(force_crit) or rng.random() < CFG["crit_p"]
    if crit:
        share *= CFG["crit_k"]
    mit = _mit(prof, boss)
    if soft:
        mit = (1.0 + mit) / 2.0
    dmg = mx * share * mit * float(prof["take"])
    cap = mx * (CFG["sig_cap"] if power > 1.5 else CFG["hit_cap"])
    return {"d": int(max(1, min(dmg, cap))), "dodged": False, "crit": crit}


def down_seconds(tier) -> int:
    return int(CFG["down_base"] + CFG["down_tier"] * float(tier))


def down_left(v, now) -> int:
    """Seconds a knocked-out player still has to wait (0 = on their feet)."""
    dn = float((v or {}).get("dn", 0) or 0)
    return max(0, int(dn - now + 0.999)) if dn > now else 0


def exchange(v, prof, boss, kind, move, rng, now):
    """One exchange of the boss with one player.

    v: the player's stored raid state (or {}). prof: {"max_hp", "level", "defense", "dodge", "take", "lives", "revive", "regen"}.
    boss: boss_view(). kind: "normal" | "riposte" | "sig". move: key of MOVES (used for "sig").
    Returns (new_state, result). The new state is what gets stored under boss_sessions.rp.<uid>."""
    mx = max(1, int(prof["max_hp"]))
    v = dict(v or {})
    old_mx = max(1, int(v.get("mx", mx)))
    hp = float(v.get("hp", old_mx)) * mx / old_mx          # a changed pool (new gear) keeps the same share of HP
    dt = max(0.0, min(300.0, now - float(v.get("t", now) or now)))
    dn = float(v.get("dn", 0) or 0)
    fx = {k: int(v.get(k, 0) or 0) for k in ("b", "bn", "p", "dc")}
    lv, ko_n, ex = int(v.get("lv", 0) or 0), int(v.get("ko", 0) or 0), int(v.get("ex", 0) or 0)
    if dn and now >= dn:                                  # back on their feet
        hp, dn = mx * CFG["revive_hp"], 0.0
        fx = {k: 0 for k in fx}
    fx["dc"] = max(0, fx["dc"] - int(dt // 60))            # decay fades one stack a minute
    mx_eff = max(1, int(mx * (1.0 - CFG["decay_per_stack"] * min(CFG["decay_max"], fx["dc"]))))
    rate = CFG["regen_per_min"] + min(0.12, float(prof.get("regen", 0.0)) * 1.5)
    if fx["p"]:
        rate *= 0.5
    hp = min(float(mx_eff), hp + mx * rate * dt / 60.0)
    # damage over time ticks once per exchange, each stack lasts one tick
    dot = 0.0
    for key, name in (("b", "bleed"), ("bn", "burn"), ("p", "poison")):
        if fx[key] > 0:
            dot += mx * CFG["dot"][name] * fx[key]
            fx[key] -= 1
    dot = int(dot)
    if dot:
        hp = max(1.0, hp - dot)
    grace = CFG["grace"][1] if ex < CFG["grace"][0] else 1.0
    hits = []
    spec = MOVES.get(move) if kind == "sig" else None
    if spec:
        for _ in range(int(spec.get("hits", 1))):
            hits.append(_blow(prof, boss, rng, spec["power"], bool(spec.get("unavoid")), bool(spec.get("soft")), bool(spec.get("crit")), grace))
    else:
        hits.append(_blow(prof, boss, rng, 1.3 if kind == "riposte" else 1.0, scale=grace))
    total = sum(h["d"] for h in hits)
    landed = any(not h["dodged"] for h in hits)
    hp -= total
    bind = 0
    if landed:
        if spec and spec.get("fx"):
            k, n = spec["fx"]
            fx[k] = min(CFG["decay_max"] if k == "dc" else CFG["dot_max"], fx[k] + n)
        elif not spec:
            pk = CFG["proc"].get(boss.get("trait"))
            if pk and rng.random() < pk[1]:
                fx[pk[0]] = min(CFG["decay_max"] if pk[0] == "dc" else CFG["dot_max"], fx[pk[0]] + 1)
            if boss.get("trait") == "illusion" and rng.random() < CFG["illusion_bind"][0]:
                bind = CFG["illusion_bind"][1]
        if spec and spec.get("bind"):
            bind = int(CFG["bind_s"][0] + CFG["bind_s"][1] * float(boss["tier"]))
        if boss.get("trait") == "armor":
            hp = max(1.0, hp - mx * CFG["thorns"])
    heal_boss = 0
    if spec and spec.get("drain") and total:
        heal_boss = int(min(total * spec["drain"], boss["max_hp"] * CFG["drain_cap"]))
    elif boss.get("trait") == "regen" and total:
        heal_boss = int(min(total * 0.15, boss["max_hp"] * CFG["drain_cap"] / 2))
    ko = revived = False
    if hp <= 0:
        if int(prof.get("lives", 0)) - lv > 0:             # a revive artifact answers death once per boss
            lv += 1
            hp, revived = max(1.0, mx_eff * float(prof.get("revive", 0.5))), True
            fx = {k: 0 for k in fx}
        else:
            ko, hp = True, 0.0
            dn, ko_n = now + down_seconds(boss["tier"]), ko_n + 1
            fx = {k: 0 for k in fx}
    hp = int(max(0, min(mx_eff, hp)))
    new = {"hp": hp, "mx": mx, "t": now, "dn": dn, "ko": ko_n, "lv": lv, "ex": ex + 1, "dg": round(float(prof["dodge"]), 3),
           "mit": round(_mit(prof, boss) * float(prof["take"]), 3), **fx}
    res = {"dmg": total, "dot": dot, "dodged": not landed, "crit": any(h["crit"] for h in hits), "ko": ko, "revived": revived,
           "bind": bind, "heal_boss": heal_boss, "hp_pct": int(hp * 100 // mx), "down_s": down_seconds(boss["tier"]) if ko else 0}
    return new, res


def aoe_hit(v, boss, rng, share):
    """A shockwave on one fighter's stored state. Returns (new hp, damage, dodged). Never lowers HP below 1."""
    mx = max(1, int(v.get("mx", 1)))
    hp = int(v.get("hp", mx))
    if rng.random() < float(v.get("dg", 0.05)) * CFG["aoe_dodge_k"]:
        return hp, 0, True
    dmg = int(max(1, mx * share * rng.uniform(0.9, 1.1) * float(v.get("mit", 1.0))))
    return max(1, hp - dmg), min(dmg, max(0, hp - 1)), False


def aoe_victims(rp, now) -> list:
    """uids caught by a shockwave: struck recently, on their feet, still alive."""
    return [u for u, v in (rp or {}).items()
            if float(v.get("t", 0) or 0) >= now - CFG["aoe_window"] and float(v.get("dn", 0) or 0) <= now and int(v.get("hp", 0)) > 0]


def aoe_interval(phase, tier) -> float:
    return CFG["aoe_interval"][int(phase)] * (1.0 - CFG["aoe_tier_cut"] * float(tier))


def alert_suffix(lang, note, fnum) -> str:
    """The short text added to the popup of the Attack button (Telegram allows 200 characters in a popup)."""
    T = TXT.get(lang) or TXT["en"]
    i = 0 if lang == "fa" else 1
    p = fnum(note.get("hp_pct", 0), lang)
    mv = (note.get("move") or ("", ""))[i]
    parts = []
    if note.get("ko"):
        parts.append(T["a_ko"].format(m=mv or "—", s=fnum(note.get("down_s", 0), lang)))
    else:
        if note.get("sig"):
            parts.append(T["a_sig_dodge"].format(m=mv, p=p) if note.get("dodged") else T["a_sig"].format(m=mv, n=fnum(note["dmg"], lang), p=p))
        elif note.get("dodged"):
            parts.append(T["a_dodge"].format(p=p))
        else:
            parts.append(T["a_hit"].format(n=fnum(note["dmg"], lang), p=p))
        if note.get("revived"):
            parts.append(T["a_rev"].format(p=p))
        if note.get("bind"):
            parts.append(T["a_bind"].format(s=fnum(note["bind"], lang)))
    if note.get("aoe"):
        parts.append(T["a_aoe"].format(n=fnum(note["aoe"], lang)))
    return " · " + " · ".join(parts)


def panel_extra(lang, d, now, esc, fnum) -> str:
    """The raid block under the boss panel: signature move, fighters, who is down and the last boss strikes."""
    T = TXT.get(lang) or TXT["en"]
    i = 0 if lang == "fa" else 1
    rp = d.get("rp") or {}
    names = d.get("nm") or {}
    kind, mfa, men = move_of(d.get("name_en", ""), d.get("trait"))
    ph = phase_of(int(d.get("hp", 0)), int(d.get("max_hp", 1)))
    lines = [f"☠️ <b>{T['raid']}</b>", f"🌀 {T['sig']}: <b>{esc((mfa, men)[i])}</b> · {T['every'].format(n=fnum(CFG['sig_every'][ph], lang))}"]
    on = [v for v in rp.values() if now - float(v.get("t", 0) or 0) <= 120 or float(v.get("dn", 0) or 0) > now]
    if on:
        out = sum(1 for v in rp.values() if float(v.get("dn", 0) or 0) > now)
        lines.append(f"👥 {T['fighters']}: {fnum(len(on), lang)} · 💀 {T['down']}: {fnum(out, lang)}")
    feed = list(d.get("bfeed") or [])[-3:][::-1]
    if feed:
        lines.append(f"{T['strikes']}:")
        an = aoe_name(d.get("trait"))
        for e in feed:
            u = esc(str(e.get("u", "?")))
            if e.get("k") == "aoe":
                lines.append(T["f_aoe"].format(m=esc(an[i]), n=fnum(int(e.get("n", 0)), lang)))
            elif e.get("dg"):
                lines.append(T["f_dodge"].format(u=u))
            elif e.get("k") == "sig":
                lines.append(T["f_sig"].format(u=u, m=esc((mfa, men)[i]), n=fnum(int(e.get("d", 0)), lang)) + (T["f_ko"] if e.get("ko") else ""))
            else:
                lines.append(T["f_hit"].format(u=u, n=fnum(int(e.get("d", 0)), lang)) + (T["f_ko"] if e.get("ko") else ""))
    return "\n".join(lines)


# ====================================================================================================================
# bot glue (imports the bot lazily, so the pure core above stays testable on its own)
# ====================================================================================================================
_NOTE = contextvars.ContextVar("dec16_note", default=None)
_PCACHE: dict = {}
_PCACHE_TTL = 40.0
_installed = False


def player_profile(E, player, boss_level) -> dict:
    """The numbers of a built player (service_combat.build_player) that the boss strike maths needs, read through the real engine
    so defence, Hohō dodge, mitigation artifacts, guards and revive artifacts all count."""
    hoho = min(100, 6 + boss_level * 0.5)  # same Hohō a wild enemy of that level gets (service_combat.make_enemy)
    boss = E.new_fighter("Boss", boss_level, {"zanjutsu": 1, "kido": 1, "hakuda": 1, "hoho": hoho, "reiatsu": 1}, 10 ** 9, 100, None, armor=0)
    boss["foe"] = "world_boss"
    mods = player.get("mods") or {}
    dodge = E.dodge_chance({"a": player, "b": boss}, "b") + float(mods.get("dodge", 0.0) or 0.0) + E.bsum(player, "dodge")
    return {"max_hp": max(1, int(player["max_hp"])), "level": int(player["level"]), "defense": float(E.total_def(player)),
            "dodge": max(0.0, min(E.DODGE_CAP_ALL, dodge)), "take": float(E._take_mult(player)),
            "lives": int(mods.get("artifact_lives", 0) or 0), "revive": float(mods.get("artifact_revive_hp", 0.5) or 0.5),
            "regen": float(mods.get("regen", 0.0) or 0.0)}


async def _profile(uid, boss_level) -> dict:
    now = time.time()
    hit = _PCACHE.get((uid, boss_level))
    if hit and now - hit[0] < _PCACHE_TTL:
        return hit[1]
    import engine as E
    import service_combat as SC
    from service_player import get_char
    ch = await get_char(uid)
    player = await SC.build_player(ch, name="raid")  # a name is given on purpose: build_player spends one-fight picks only for an unnamed build
    prof = player_profile(E, player, boss_level)
    if len(_PCACHE) > 800:
        _PCACHE.clear()
    _PCACHE[(uid, boss_level)] = (now, prof)
    return prof


async def _down_left(uid, sid) -> int:
    from database import col
    doc = await col("boss_sessions").find_one({"_id": sid, "active": True}, {f"rp.{uid}": 1})
    return down_left(((doc or {}).get("rp") or {}).get(str(uid)), time.time())


async def _shockwave(sid, doc, boss, now, rng) -> int:
    """Claim the shockwave slot (atomic, once per interval) and hit everyone who is fighting. Returns how many were caught."""
    from database import col
    iv = aoe_interval(boss["phase"], boss["tier"])
    claimed = await col("boss_sessions").find_one_and_update(
        {"_id": sid, "active": True, "hp": {"$gt": 0},
         "$or": [{"aoe_at": {"$exists": False}, "spawn_at": {"$lte": now - iv}}, {"aoe_at": {"$lte": now - iv}}]},
        {"$set": {"aoe_at": now}}, return_document=__import__("pymongo").ReturnDocument.AFTER)
    if not claimed:
        return 0
    rp = claimed.get("rp") or {}
    caught = 0
    for u in aoe_victims(rp, now)[:40]:
        v = rp[u]
        new_hp, dmg, dodged = aoe_hit(v, boss, rng, CFG["aoe_share"][boss["phase"]])
        if dodged:
            continue
        caught += 1
        await col("boss_sessions").update_one({"_id": sid}, {"$set": {f"rp.{u}.hp": new_hp}})
        v["hp"] = new_hp
        if doc is not None:
            doc.setdefault("rp", {}).setdefault(u, {})["hp"] = new_hp
    if caught:
        feed = {"k": "aoe", "n": caught, "t": now}
        await col("boss_sessions").update_one({"_id": sid}, {"$push": {"bfeed": {"$each": [feed], "$slice": -5}}})
        if doc is not None:
            doc["bfeed"] = (doc.get("bfeed") or [])[-4:] + [feed]
    return caught


async def _retaliate(uid, sid, status, data):
    """The boss answers one player. Returns the note for the popup (or None). Raises on any problem: the caller swallows it."""
    from data_bosses import BOSS_BY_ID, boss_tier
    from database import col, game_settings
    st = await game_settings()
    if not int(st.get("boss_fight_on", 1)):
        return None
    from pymongo import ReturnDocument
    doc = data["doc"] if status == "hit" and isinstance(data, dict) else await col("boss_sessions").find_one({"_id": sid, "active": True})
    if not doc or not doc.get("active", True) or int(doc.get("hp", 0)) <= 0:
        return None  # a killing blow ends the fight: nobody is struck back
    b = BOSS_BY_ID.get(doc.get("boss_id"))
    if not b:
        return None
    tier = boss_tier(int(doc.get("level", b["level"])))
    boss = boss_view(doc, tier)
    now = time.time()
    rng = random.Random()
    prof = await _profile(uid, boss["level"])
    bs = await col("boss_sessions").find_one_and_update({"_id": sid, "active": True}, {"$inc": {"bs": 1}}, projection={"bs": 1},
                                                        return_document=ReturnDocument.AFTER)
    n = int((bs or {}).get("bs", 1))
    kind_move, mfa, men = move_of(boss["name_en"], boss["trait"])
    sig = n % CFG["sig_every"][boss["phase"]] == 0
    if sig:
        kind = "sig"
    elif status == "evade" and boss["trait"] in ("dodge", "illusion"):
        kind = "riposte"
    else:
        kind = "normal"
    key = str(uid)
    v = (doc.get("rp") or {}).get(key) or {}
    new, res = exchange(v, prof, boss, kind, kind_move, rng, now)
    await col("boss_sessions").update_one({"_id": sid}, {"$set": {f"rp.{key}": new}})
    names = doc.get("nm") or {}
    entry = {"u": (names.get(key) or "?")[:24], "d": res["dmg"], "k": "sig" if sig else "hit", "ko": int(res["ko"]), "dg": int(res["dodged"]), "t": now}
    await col("boss_sessions").update_one({"_id": sid}, {"$push": {"bfeed": {"$each": [entry], "$slice": -5}}})
    if res["bind"]:  # the target cannot strike for a few seconds: the same $max cooldown the burst rule uses
        await col("cooldowns").update_one({"key": f"bosshit:{uid}"}, {"$max": {"until": now + res["bind"]}}, upsert=True)
    if res["heal_boss"]:  # only if it fits under the max HP, so a full boss is never over-healed
        await col("boss_sessions").update_one({"_id": sid, "active": True, "hp": {"$gt": 0, "$lte": boss["max_hp"] - res["heal_boss"]}},
                                              {"$inc": {"hp": res["heal_boss"]}})
    doc.setdefault("rp", {})[key] = new  # the panel refresh that follows this hit shows the fresh state
    doc["bfeed"] = (doc.get("bfeed") or [])[-4:] + [entry]
    aoe = await _shockwave(sid, doc, boss, now, rng)
    note = dict(res, sig=sig, move=(mfa, men), aoe=aoe)
    if not sig:
        note["move"] = None
    return note


def _rebind(old, new, name):
    """Every module that did `from x import name` keeps the old function: point them all at the new one."""
    for mod in list(sys.modules.values()):
        try:
            if getattr(mod, name, None) is old:
                setattr(mod, name, new)
        except Exception:
            pass


def _wrap_cb(fn):
    async def boss_hit_cb(ctx, arg):
        out = await fn(ctx, arg)
        try:
            note = _NOTE.get()
            if note and out is not None and getattr(out, "alert", None) is not None:
                from i18n import fnum
                if note.get("downed"):
                    T = TXT.get(ctx.lang) or TXT["en"]
                    out.alert = T["down_alert"].format(s=fnum(int(note["downed"]), ctx.lang))
                else:
                    suffix = alert_suffix(ctx.lang, note, fnum)
                    out.alert = (str(out.alert)[:max(0, 190 - len(suffix))] + suffix)[:196]
        except Exception:
            log.exception("boss raid popup failed; the plain popup stays")
        return out
    boss_hit_cb.__wrapped__ = fn
    boss_hit_cb.__dec16__ = True
    return boss_hit_cb


def install() -> bool:
    """Wrap boss_hit, boss_text and the Attack button once. Returns False when already installed."""
    global _installed
    if _installed:
        return False
    import render as R
    import service_world as SW
    import ui

    orig_hit = SW.boss_hit

    async def boss_hit(uid, sid):
        _NOTE.set(None)
        try:
            left = await _down_left(uid, sid)
        except Exception:
            log.exception("boss raid: knock-out check failed")
            left = 0
        if left > 0:  # knocked out: no strike, no cooldown spent; the button handler shows the knock-out text
            _NOTE.set({"downed": left})
            return "cool", left
        status, data = await orig_hit(uid, sid)
        if status in ("hit", "evade", "miss"):
            try:
                _NOTE.set(await _retaliate(uid, sid, status, data))
            except Exception:
                log.exception("boss raid: the boss answer failed; the hit counts as before")
        return status, data

    boss_hit.__wrapped__ = orig_hit
    _rebind(orig_hit, boss_hit, "boss_hit")
    SW.boss_hit = boss_hit

    orig_text = R.boss_text

    def boss_text(lang, d, result=None):
        text = orig_text(lang, d, result)
        try:
            if result is None and d.get("active") and int(d.get("hp", 0)) > 0:
                from i18n import esc, fnum
                text += "\n\n" + panel_extra(lang, d, time.time(), esc, fnum)
        except Exception:
            log.exception("boss raid panel failed; the plain panel stays")
        return text

    boss_text.__wrapped__ = orig_text
    _rebind(orig_text, boss_text, "boss_text")
    R.boss_text = boss_text

    cur = ui.REGISTRY.get("bh")
    if cur is not None:
        if not getattr(cur, "__dec16__", False):
            ui.REGISTRY["bh"] = _wrap_cb(cur)
    else:  # handlers_combat is not imported yet (the normal case): wrap the handler the moment it registers
        orig_action = ui.action

        def action(code):
            deco = orig_action(code)
            if code != "bh":
                return deco

            def deco2(fn):
                wrapped = _wrap_cb(fn)
                deco(wrapped)
                return wrapped
            return deco2

        ui.action = action
    _installed = True
    log.info("dec16 boss raid installed: bosses strike back (switch off with game setting boss_fight_on = 0)")
    return True
