"""Dec 23: four ORIGINAL Zanpakutō (not from the source): a Mythic fire sword, a Legendary thunder sword, a Mythic shadow sword and the
first Special (tier 6) sword.

One hook module, installed by dec12_patch.install() after dec22. Nothing in a core file is edited: the entries are written into the
shared tables of data_zanpakuto (the same dicts every other module already reads), so the blade picker, the paid-blade shop, the
abilities panel, the Shikai / Bankai call and the Bankai scene all work for them without any other change. Every number is a knob here.

  blade                tier         gate  price   idea
  kagutsuchi           5 Mythic      70   30M     fire: a bleeding blow, a burning finisher; just below Ryūjin Jakka (the strongest Bankai)
  ikazuchi             4 Legendary   60   15M     thunder: piercing blow, a bolt that may stun
  yomi_no_tsuki        5 Mythic      75   30M     shadow: bleeds the foe and heals the wielder
  senka_shinku         6 Special    100   60M     the Special tier (Reiatsu x2.0, see dec22): the best blade of the game

All four are PAID blades (bought once with coins, blade_buy) and open at their level; the owner account reaches them for testing like
every blade (znp_lock.gate / owned_for). Their tier is read by dec22 for the Reiatsu multiplier (Mythic x1.8, Legendary x1.6, Special x2.0).
"""
import logging

log = logging.getLogger("senka.dec23")

# ---- the blades -----------------------------------------------------------------------------------------------------------
# id -> everything the shared tables need. `tech`: kind + override numbers; `b2`: (kind, fa, en, bankai fa, bankai en);
# `ult`: finisher with its Bankai form under "bk"; `scene`: the Bankai activation line ({a} wielder, {d} opponent).
ORIGINALS = {
    "kagutsuchi": {
        "tier": 5, "gate": 70, "price": 30_000_000,
        "shikai": ("کاگوتسوچی", "Kagutsuchi"), "bankai": ("کاگوتسوچی: آسمانِ سوزان", "Kagutsuchi: Burning Heavens"),
        "bonus": (0.16, 0.32), "style": {"dmg": 1.22, "crit": 0.05},
        "call": ("جهان را به آتش بکش، کاگوتسوچی!", "Set the world ablaze, Kagutsuchi!"),
        "tech": ("bleed", {"mult": 2.8, "pierce": 0.25, "cd": 2, "cost": 0.10, "fa": "تیغ ققنوس", "en": "Phoenix Blade"}),
        "tech_bk": ("کاگوتسوچی: برش ققنوس", "Kagutsuchi: Phoenix Cut"),
        "b2": ("hex", "شعله‌ی ققنوس", "Phoenix Flame", "ققنوس: خاکستر و بازآفرینی", "Phoenix: Ash and Rebirth"),
        "ult": {"fa": "کاگوتسوچی: سوزش آسمان", "en": "Kagutsuchi: Heaven's Burn", "mult": 7.2, "pierce": 0.35, "fx": "burn", "cd": 5,
                "bk": {"fa": "کاگوتسوچی: دروازه‌ی جهنم", "en": "Kagutsuchi: Gate of Hell", "mult": 9.6, "pierce": 0.50, "fx": "burn", "cost": 0.30}},
        "scene": ("🔥 آسمان قرمز شد و ققنوسی از آتش بالای سر {d} بال گشود؛ هر چی سوخت، دوباره از خاکسترش زاده شد!",
                  "🔥 The sky turns red and a phoenix of fire spreads its wings over {d}; whatever burns is born again from its ash!"),
    },
    "ikazuchi": {
        "tier": 4, "gate": 60, "price": 15_000_000,
        "shikai": ("ایکازوچی", "Ikazuchi"), "bankai": ("ایکازوچی: خشم رعد", "Ikazuchi: Thunder's Wrath"),
        "bonus": (0.12, 0.24), "style": {"dmg": 1.12, "crit": 0.06},
        "call": ("بتاب بر آسمان، ایکازوچی!", "Blaze across the heavens, Ikazuchi!"),
        "tech": ("pierce", {"mult": 2.4, "pierce": 0.45, "cd": 2, "fa": "نیزه‌ی صاعقه", "en": "Lightning Lance"}),
        "tech_bk": ("ایکازوچی: نیزه‌ی هزار برق", "Ikazuchi: Thousand-Bolt Lance"),
        "b2": ("snare", "برق فلج‌کننده", "Paralysing Bolt", "رعدِ بی‌پایان", "Endless Thunder"),
        "ult": {"fa": "ایکازوچی: خشم آسمان", "en": "Ikazuchi: Wrath of Heaven", "mult": 5.6, "pierce": 0.45, "fx": "skip", "skip_p": 0.45, "cd": 5,
                "bk": {"fa": "ایکازوچی: داوری رعد", "en": "Ikazuchi: Judgement of Thunder", "mult": 7.4, "pierce": 0.55, "fx": "skip", "skip_p": 0.60, "cost": 0.28}},
        "scene": ("⚡ ابرها غرید و صاعقه‌ای بی‌پایان بر {d} فرود آمد؛ آسمان خودش حکم را خواند!",
                  "⚡ The clouds roar and an endless bolt falls on {d}; the sky itself reads the verdict!"),
    },
    "yomi_no_tsuki": {
        "tier": 5, "gate": 75, "price": 30_000_000,
        "shikai": ("ماهِ یومی", "Yomi no Tsuki"), "bankai": ("یومی نو تسوکی: شبِ بی‌سحر", "Yomi no Tsuki: Night Without Dawn"),
        "bonus": (0.15, 0.30), "style": {"dmg": 1.16, "def": 1.08},
        "call": ("از سایه برخیز، یومی نو تسوکی!", "Rise from the shadow, Yomi no Tsuki!"),
        "tech": ("bleed", {"mult": 2.5, "pierce": 0.20, "cd": 2, "fa": "هلالِ تاریک", "en": "Dark Crescent"}),
        "tech_bk": ("یومی: هلالِ خون‌بار", "Yomi: Blood Crescent"),
        "b2": ("drain", "نوشیدنِ سایه", "Shadow Drink", "شبِ سیری‌ناپذیر", "The Insatiable Night"),
        "ult": {"fa": "یومی: خسوفِ مطلق", "en": "Yomi: Total Eclipse", "mult": 6.4, "pierce": 0.40, "fx": "bleed", "heal": 0.12, "cd": 5,
                "bk": {"fa": "یومی: ماهِ مرگ", "en": "Yomi: Moon of Death", "mult": 8.8, "pierce": 0.52, "fx": "bleed", "heal": 0.22, "cost": 0.30}},
        "scene": ("🌑 ماه بالا آمد و هر چه نور بود بلعیده شد؛ {d} در شبی ایستاده که هرگز سحر نمی‌شود!",
                  "🌑 The moon rises and every light is swallowed; {d} stands in a night that never dawns!"),
    },
    "senka_shinku": {
        "tier": 6, "gate": 100, "price": 60_000_000,
        "shikai": ("سنکا شینکو", "Senka Shinku"), "bankai": ("سنکا شینکو: گل سرخ جنگ", "Senka Shinku: Crimson Bloom of War"),
        "bonus": (0.20, 0.40), "style": {"dmg": 1.25, "crit": 0.06, "def": 1.08},
        "call": ("شکوفه کن در میدان جنگ، سنکا شینکو!", "Bloom upon the battlefield, Senka Shinku!"),
        "tech": ("heavy", {"mult": 3.2, "pierce": 0.30, "cd": 2, "cost": 0.10, "fa": "برش گل‌سرخ", "en": "Crimson Cut"}),
        "tech_bk": ("شینکو: برش هزار گل", "Shinku: Thousand-Bloom Cut"),
        "b2": ("focus", "اوج نبرد", "Battle Zenith", "شکوفه‌ی بی‌پایان", "Endless Bloom"),
        "ult": {"fa": "سنکا شینکو: شکوفه‌ی نابودی", "en": "Senka Shinku: Bloom of Ruin", "mult": 8.5, "pierce": 0.40, "fx": "weaken", "cd": 5,
                "bk": {"fa": "سنکا شینکو: باغ سرخ", "en": "Senka Shinku: The Red Garden", "mult": 11.4, "pierce": 0.55, "fx": "weaken", "cost": 0.30}},
        "scene": ("🌺 هزاران گلبرگ سرخ از تیغه شکفت؛ میدان جنگ به باغی از قرمز بدل شد و {d} میان گل‌ها آخرین نفسش را شمرد!",
                  "🌺 A thousand crimson petals bloom from the blade; the battlefield becomes a red garden and {d} counts the last breaths among the flowers!"),
    },
}
SPECIAL_TIER_NAME = ("🌟", "ویژه", "Special")
_installed = False


def blade_ids():
    return tuple(ORIGINALS)


def install_into(Z) -> list:
    """Write every original blade into data_zanpakuto's shared tables (idempotent). Returns the ids written."""
    Z.TIER_NAMES.setdefault(6, SPECIAL_TIER_NAME)   # tier_label() must not fail for a Special blade (dec22 sets it too)
    for bid, b in ORIGINALS.items():
        Z.BLADE_STAGES[bid] = {"shikai": b["shikai"], "bankai": b["bankai"], "shikai_bonus": b["bonus"][0], "bankai_bonus": b["bonus"][1]}
        Z.BLADE_TIER[bid] = b["tier"]
        Z.BLADE_UNLOCK[bid] = b["gate"]
        Z.PAID_BLADES[bid] = b["price"]
        Z.BLADE_STYLE[bid] = dict(b["style"])
        Z.RELEASE_CALL[bid] = b["call"]
        kind, over = b["tech"]
        Z.BLADE_TECH[bid] = kind
        Z.BLADE_TECH_OVERRIDE[bid] = dict(over)
        Z.BANKAI_TECH_NAME[bid] = b["tech_bk"]
        Z.BLADE_B2[bid] = b["b2"]
        Z.BLADE_ULT[bid] = {**b["ult"], "bk": dict(b["ult"]["bk"])}
        Z.BANKAI_SCENE[bid] = b["scene"]
    return list(ORIGINALS)


def install() -> bool:
    global _installed
    if _installed:
        return False
    import data_zanpakuto as Z
    ids = install_into(Z)
    _installed = True
    log.info("dec23 installed: original blades %s", ids)
    return True
