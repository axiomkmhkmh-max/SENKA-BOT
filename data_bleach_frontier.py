"""Bleach-native combat disciplines: one specialization layered over existing race/release systems."""
DISCIPLINES = {
    "zanjutsu": {
        "fa": "راه شمشیر — زانجوتسو", "en": "Blade Path — Zanjutsu",
        "desc_fa": "قدرت ضربات تیغه را افزایش می‌دهد.", "desc_en": "Strengthens direct blade damage.",
        "mods": {"dmg": 0.08},
    },
    "kido": {
        "fa": "راه鬼道 — کیدو", "en": "Spell Path — Kidō",
        "desc_fa": "قدرت تکنیک‌های کیدو را افزایش می‌دهد.", "desc_en": "Strengthens Kidō techniques.",
        "mods": {"kido": 0.12},
    },
    "hakuda": {
        "fa": "راه مبارزه تن‌به‌تن — هاکودا", "en": "Hand-to-Hand Path — Hakuda",
        "desc_fa": "سلامتی و دفاع را تقویت می‌کند.", "desc_en": "Improves health and defence.",
        "mods": {"hp": 0.10, "def": 0.03},
    },
    "hoho": {
        "fa": "راه گام — هوهو", "en": "Flash-Step Path — Hohō",
        "desc_fa": "احتمال جاخالی‌دادن را افزایش می‌دهد.", "desc_en": "Improves the chance to evade.",
        "mods": {"dodge": 0.06},
    },
    "reiatsu": {
        "fa": "راه ریهاتسو — فشار روحی", "en": "Reiatsu Path — Spiritual Pressure",
        "desc_fa": "ذخیره ریهاتسو را افزایش می‌دهد.", "desc_en": "Increases the Reiatsu pool.",
        "mods": {"reiatsu": 0.10},
    },
}
DISCIPLINE_LEVEL = 25
DISCIPLINE_CHANGE_COST = 25000


def discipline_mods(ch: dict) -> dict:
    """Return a fresh, safe modifier dict for the character's selected discipline."""
    key = (ch or {}).get("bleach_discipline")
    spec = DISCIPLINES.get(key)
    return dict(spec["mods"]) if spec else {}


def discipline_available(ch: dict) -> bool:
    return bool(ch) and int(ch.get("level", 1)) >= DISCIPLINE_LEVEL
