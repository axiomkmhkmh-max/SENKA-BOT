"""Race Awakening (بیداری نژاد): the road after the last evolution. Pure data, no I/O.

Three awakening stages per race, opened only by a character who finished the whole evolution path. Each stage needs a level, coins,
evolution relics (spent only when the trial is won) and a trial against a shadow far stronger than an evolution trial.
The bonuses use the same keys as data_evolution (dmg / def / hp / kido / crit / pierce / regen / release_turns / sig_cd / sig_mult /
cero_mult / blut / mask_rage / mask_turns / bleed / aware), are cumulative, and are merged on top of the evolution bonuses by
`merge_with_evo`, so the fight engine needs no change. The stage is stored on the character as `rawake` (0..3)."""

AWAKEN_MAX = 3
LEVEL_GATES = [100, 160, 240]            # character level for stage 1, 2, 3
COINS = [300_000, 1_200_000, 4_000_000]  # taken when the trial is won
RELICS = [(4, 2), (5, 3), (6, 3)]        # (evolution relics, minimum rarity index) per stage
RELIC_VALUE = (1, 2, 4, 8, 16, 32)         # Dec 3: what one evolution relic is worth by colour (Common 1 ... Legendary 16). A stage needs
#                                           count x value(min colour) points: 4 Rare = 16 points = also 16 Common, or 8 Uncommon, or 2 Rare + 8 Common...
TRIAL_SCALE = [1.9, 2.3, 2.8]            # shadow strength per stage (x evo_trial_scale / 1.3)
NAMES = [("بیداری ۱", "Awakening I"), ("بیداری ۲", "Awakening II"), ("بیداری ۳", "Awakening III")]

_ADD = ("dmg", "def", "hp", "kido", "crit", "pierce", "regen", "release_turns", "mask_turns")
_MUL = ("sig_mult", "cero_mult", "blut")

# race -> three stages: ((fa, en) title, bonus added at this stage, (fa, en) what it gives)
PATHS = {
    "shinigami": [
        (("ریاتسوی لبریز", "Overflowing Reiatsu"), {"dmg": 0.06, "kido": 0.08}, ("+۶٪ آسیب، +۸٪ کیدو", "+6% damage, +8% Kidō")),
        (("اراده‌ی کاپیتان", "Captain's Will"), {"release_turns": 1, "crit": 0.05}, ("بانکای ۱ نوبت بیشتر، +۵٪ کریتیکال", "Bankai +1 turn, +5% crit")),
        (("فرمانروای روح", "Soul Sovereign"), {"dmg": 0.10, "sig_cd": 2, "pierce": 0.08}, ("+۱۰٪ آسیب، شونپو هر ۲ نوبت، +۸٪ نفوذ", "+10% damage, Shunpo every 2 turns, +8% pierce")),
    ],
    "visored": [
        (("ماسک پایدار", "Steady Mask"), {"mask_turns": 1, "dmg": 0.06}, ("ماسک ۱ نوبت بیشتر، +۶٪ آسیب", "Mask +1 turn, +6% damage")),
        (("ماسک بی‌خشم", "Rageless Mask"), {"mask_rage": 0.0, "crit": 0.06}, ("خشم ماسک صفر، +۶٪ کریتیکال", "No mask rage, +6% crit")),
        (("چهره‌ی دوم", "Second Face"), {"cero_mult": 1.25, "dmg": 0.10, "mask_turns": 1}, ("سرو ×۱٫۲۵، +۱۰٪ آسیب، ماسک ۱ نوبت بیشتر", "Cero ×1.25, +10% damage, Mask +1 turn")),
    ],
    "quincy": [
        (("تیر شفاف", "Clear Arrow"), {"dmg": 0.06, "crit": 0.04}, ("+۶٪ آسیب، +۴٪ کریتیکال", "+6% damage, +4% crit")),
        (("خون پاک", "Pure Blut"), {"blut": 1.25, "pierce": 0.06}, ("بلوت ×۱٫۲۵، +۶٪ نفوذ", "Blut ×1.25, +6% pierce")),
        (("ولشتاندیگ بیدار", "Vollständig Awake"), {"dmg": 0.12, "crit": 0.06}, ("+۱۲٪ آسیب، +۶٪ کریتیکال", "+12% damage, +6% crit")),
    ],
    "hollow": [
        (("گرسنگی بی‌پایان", "Endless Hunger"), {"hp": 0.10, "regen": 0.01}, ("+۱۰٪ جان، ۱٪ بازیابی", "+10% HP, 1% regen")),
        (("پوست خشن", "Brutal Hide"), {"dmg": 0.08, "regen": 0.01}, ("+۸٪ آسیب، ۱٪ بازیابی", "+8% damage, 1% regen")),
        (("پادشاه ورطه", "King of the Abyss"), {"release_turns": 1, "dmg": 0.10, "pierce": 0.08}, ("رسورکسیون ۱ نوبت بیشتر، +۱۰٪ آسیب، +۸٪ نفوذ", "Resurrección +1 turn, +10% damage, +8% pierce")),
    ],
    "arrancar": [
        (("هیرو آهنین", "Iron Hierro"), {"def": 0.08, "hp": 0.05}, ("+۸٪ دفاع، +۵٪ جان", "+8% defence, +5% HP")),
        (("سرو سیاه", "Black Cero"), {"cero_mult": 1.2, "crit": 0.04}, ("سرو ×۱٫۲، +۴٪ کریتیکال", "Cero ×1.2, +4% crit")),
        (("رسورکسیون کامل", "Perfect Resurrección"), {"release_turns": 1, "dmg": 0.10, "hp": 0.08}, ("رسورکسیون ۱ نوبت بیشتر، +۱۰٪ آسیب، +۸٪ جان", "Resurrección +1 turn, +10% damage, +8% HP")),
    ],
    "fullbringer": [
        (("روح شیء", "Soul of the Object"), {"crit": 0.05, "dmg": 0.05}, ("+۵٪ کریتیکال، +۵٪ آسیب", "+5% crit, +5% damage")),
        (("تیغ خونین", "Bleeding Edge"), {"bleed": 0.85, "dmg": 0.08}, ("خونریزی براینگر ۸۵٪، +۸٪ آسیب", "Bringer bleed 85%, +8% damage")),
        (("فول‌برینگ مطلق", "Absolute Fullbring"), {"release_turns": 1, "hp": 0.10, "dmg": 0.08}, ("رهاسازی ۱ نوبت بیشتر، +۱۰٪ جان، +۸٪ آسیب", "Release +1 turn, +10% HP, +8% damage")),
    ],
    "human": [
        (("چشم روح‌بین", "Spirit-Seer's Eye"), {"aware": 1.25, "hp": 0.10}, ("+۲۵٪ آسیب به هالو، +۱۰٪ جان", "+25% damage to Hollows, +10% HP")),
        (("صدای ارواح", "Voice of Spirits"), {"sig_mult": 1.12, "crit": 0.05}, ("ضربه‌ی روح ×۱٫۱۲، +۵٪ کریتیکال", "Soul Strike ×1.12, +5% crit")),
        (("قلب کاراکورا", "Heart of Karakura"), {"release_turns": 1, "dmg": 0.10, "regen": 0.02}, ("بیداری روح ۱ نوبت بیشتر، +۱۰٪ آسیب، ۲٪ بازیابی", "Soul awakening +1 turn, +10% damage, 2% regen")),
    ],
}


def relic_points(n: int, tier: int) -> int:
    """Relic value a stage needs: `n` relics of colour `tier`, expressed in points (RELIC_VALUE)."""
    return int(n) * RELIC_VALUE[max(0, min(len(RELIC_VALUE) - 1, int(tier)))]


def plan_relics(n: int, tier: int, owned: list):
    """owned: [(item_id, colour index, qty)]. Spend the cheapest relics first until the points are covered.
    Returns ({item_id: qty}, points held) - the plan is None when the points are not there."""
    need = relic_points(n, tier)
    held = sum(RELIC_VALUE[c] * q for _i, c, q in owned)
    if held < need:
        return None, held
    plan, got = {}, 0
    for iid, c, q in sorted(owned, key=lambda x: (x[1], x[0])):
        take = min(q, -(-(need - got) // RELIC_VALUE[c]))   # ceil: the fewest relics of this colour that still cover what is left
        if take > 0:
            plan[iid] = take
            got += take * RELIC_VALUE[c]
        if got >= need:
            break
    return plan, held


def awaken_stage(ch: dict) -> int:
    try:
        return max(0, min(AWAKEN_MAX, int((ch or {}).get("rawake", 0) or 0)))
    except (TypeError, ValueError):
        return 0


def awaken_bonus(race: str, stage: int) -> dict:
    """Cumulative awakening bonus of `race` at `stage` (0..3)."""
    out = {}
    for _t, add, _d in (PATHS.get(race) or [])[: max(0, min(AWAKEN_MAX, int(stage or 0)))]:
        for k, v in add.items():
            if k in _ADD:
                out[k] = out.get(k, 0) + v
            elif k in _MUL:
                out[k] = out.get(k, 1.0) * v
            elif k in ("sig_cd", "mask_rage"):
                out[k] = min(out.get(k, v), v)
            else:
                out[k] = max(out.get(k, v), v)
    return out


def merge_with_evo(evb: dict, awb: dict) -> dict:
    """Awakening on top of the evolution bonus dict (same keys). Additive keys add, multipliers multiply, lower-is-better keys take the min."""
    out = dict(evb)
    for k, v in awb.items():
        if k in _ADD:
            out[k] = out.get(k, 0) + v
        elif k in _MUL:
            out[k] = out.get(k, 1.0) * v
        elif k in ("sig_cd", "mask_rage"):
            out[k] = min(out.get(k, v), v)
        else:
            out[k] = max(out.get(k, v), v)
    return out


def next_requirement(ch: dict):
    """(stage, level_gate, coins, relic_count, relic_min_rarity) of the next awakening, or None (maxed)."""
    s = awaken_stage(ch) + 1
    if s > AWAKEN_MAX:
        return None
    return s, LEVEL_GATES[s - 1], COINS[s - 1], RELICS[s - 1][0], RELICS[s - 1][1]


def title(race: str, stage: int, lang: str) -> str:
    stage = max(1, min(AWAKEN_MAX, int(stage)))
    return (PATHS.get(race) or PATHS["human"])[stage - 1][0][0 if lang == "fa" else 1]


def desc(race: str, stage: int, lang: str) -> str:
    stage = max(1, min(AWAKEN_MAX, int(stage)))
    return (PATHS.get(race) or PATHS["human"])[stage - 1][2][0 if lang == "fa" else 1]
