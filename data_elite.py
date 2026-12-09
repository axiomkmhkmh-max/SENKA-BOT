"""Elite wheel prizes (Dec 9): six new Mythic (red) items for the strong-player wheel, `w_elite`.

Every item reuses an effect type the bag already handles (hp, reiatsu, buff, relic with dmg/xp, kido_book), so no new rules
are needed. They are bound to the owner (Mythic is never tradeable) and kept out of every random pool: they come only
from the elite wheel's Mythic and Legacy prizes. Ids it_n001..it_n006 are new (it_e001..it_e003 are the Legendary eggs). Pure data, no I/O."""


def _e(iid, cat, en, fa, d_en, d_fa, price, eff, stack=99):
    return {"_id": iid, "item_id": iid, "category": cat, "subtype": cat, "name_en": en, "name_fa": fa, "desc_en": d_en,
            "desc_fa": d_fa, "rarity": "Mythic", "stats": {}, "effect": eff, "slot": None, "level_req": 1,
            "base_price": price, "sell_price": int(price * 0.4), "tradeable": False, "stack_max": stack, "special": True}


ELITE_ITEMS = [
    _e("it_n001", "potion", "Ember of the Hōgyoku", "شرار هوگیوکو",
       "A spark from the orb's core. Restores 75% HP at once.",
       "جرقه‌ای از هسته‌ی گوی خواسته‌ها. ۷۵٪ جان را فوراً بازمی‌گرداند.",
       15000, {"type": "hp", "pct": 75}),
    _e("it_n002", "potion", "Vasto Lorde Blood Elixir", "اکسیر خون واستو لوردو",
       "Blood of a Vasto Lorde, still burning with reiatsu. Restores 75% reiatsu at once.",
       "خون یک واستو لوردو که هنوز با ریاتسو می‌سوزد. ۷۵٪ ریاتسو را فوراً بازمی‌گرداند.",
       15000, {"type": "reiatsu", "pct": 75}),
    _e("it_n003", "charm", "Bankai Resonance Charm", "طلسم طنین بانکای",
       "A thread that hums with a Bankai's pressure. Your strikes hit 22% harder for 180 minutes.",
       "رشته‌ای که با فشار بانکای می‌لرزد. ۱۸۰ دقیقه ضربه‌هایت ۲۲٪ سنگین‌تر می‌زنند.",
       22000, {"type": "buff", "stat": "dmg", "pct": 0.22, "minutes": 180}),
    _e("it_n004", "charm", "Zanpakutō Edge Charm", "طلسم لبه‌ی زنپاکتو",
       "The edge of a sealed blade, kept sharp by a single thought. Critical chance +18% for 180 minutes.",
       "لبه‌ی یک تیغه‌ی مهروموم، تیز نگه‌داشته‌شده با یک فکر. ۱۸۰ دقیقه شانس کریتیکال ۱۸٪ بیشتر.",
       22000, {"type": "buff", "stat": "crit", "pct": 0.18, "minutes": 180}),
    _e("it_n005", "relic", "Captain's Seal of the Gotei", "مهر کاپیتان گوتی",
       "The seal every captain carries. An old power that answers when attuned: a solid boost to damage.",
       "مهری که هر کاپیتان همراه دارد. قدرتی کهن که با هم‌سازی بیدار می‌شود: افزایش خوب آسیب.",
       32000, {"type": "relic", "kind": "dmg", "loc": None, "v": 0.09}),
    _e("it_n006", "relic", "Seireitei Archive Scroll", "طومار آرشیو سیرییتی",
       "Every technique the Gotei ever recorded, one page at a time. An old power that answers when attuned: you learn much faster.",
       "هر تکنیکی که گوتی ثبت کرده، صفحه‌به‌صفحه. قدرتی کهن که با هم‌سازی بیدار می‌شود: خیلی سریع‌تر یاد می‌گیری.",
       32000, {"type": "relic", "kind": "xp", "loc": None, "v": 0.18}),
]
ELITE_ITEM_IDS = [x["_id"] for x in ELITE_ITEMS]
