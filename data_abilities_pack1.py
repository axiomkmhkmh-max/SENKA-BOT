"""Big update, pack 1: new ability TYPES for existing families (pure data, no I/O, no imports from data_abilities).

Why types and not new buttons: every type is a card (id ab_<family>_<type>, built from the family tables), race-locked, levelled
with the family, and fired by the button the family already has. So no new slot, no new engine action and no old id changes.
data_abilities appends EXTRA_TYPES to its families before it builds the card items.

Spec keys used here are only ones engine._ab_run already reads (see the data_abilities docstring).
Numbers sit next to existing types of the same rarity (cost 0.06-0.20, cooldown 3-7, m 0.9-2.8).
Sources for the Schrift letters: the Sternritter and their Schrift in Bleach (Thousand-Year Blood War). The Almighty is not here:
it already exists as a one-of-a-kind artifact.
"""


def _t(tid, fa, en, sfa, sen, rar, cost, cd, gate=None, **spec):
    return {"id": tid, "fa": fa, "en": en, "src": (sfa, sen), "rar": rar, "cost": cost, "cd": cd, "gate": gate, "spec": spec}


_S_FA, _S_EN = "شریفت", "Schrift"

EXTRA_TYPES = {
    # ---- Quincy: Schrift letters (spread over the three Quincy technique buttons by what the letter does) ----
    "arrow": [
        _t("sch_heat", "شریفت: هیت", "Schrift: The Heat", "بز-بی", "Bazz-B", 3, 0.12, 4, m=1.5, fx=("burn", 3)),
        _t("sch_explode", "شریفت: اکسپلود", "Schrift: The Explode", "بامبیتا", "Bambietta", 3, 0.16, 5, trap=2.4),
        _t("sch_thunderbolt", "شریفت: تاندربولت", "Schrift: The Thunderbolt", "کندیس", "Candice", 3, 0.14, 5,
           m=1.3, fx=("skip", 1), fx_p=0.45),
        _t("sch_power", "شریفت: پاور", "Schrift: The Power", "مننیس", "Meninas", 3, 0.16, 5, m=2.2),
        _t("sch_visionary", "شریفت: ویژنری", "Schrift: The Visionary", "گرمی", "Gremmy", 3, 0.15, 5, rand_m=(0.5, 3.2)),
    ],
    "lblade": [
        _t("sch_glutton", "شریفت: گلاتن", "Schrift: The Glutton", "لیلوتو", "Liltotto", 2, 0.10, 4, m=1.0, ls=0.30, steal_re=0.10),
        _t("sch_zombie", "شریفت: زامبی", "Schrift: The Zombie", "جیزل", "Giselle", 2, 0.10, 5,
           m=0.9, debuff={"dmg": -0.15, "t": 3}),
    ],
    "ginto": [
        _t("sch_balance", "شریفت: بالانس", "Schrift: The Balance", "هاشوالث", "Haschwalth", 4, 0.14, 6, shield=0.12, reflect=0.30),
        _t("sch_miracle", "شریفت: میراکل", "Schrift: The Miracle", "جرارد", "Gerard", 4, 0.18, 7, heal=0.20, cleanse=True, once=True),
        # Gintō stores reishi in a vial: a cheap button that gives more reiatsu than it costs and primes the next blow
        _t("ginto_vial", "گینتو: شیشه‌ی ریشی", "Gintō: Reishi Vial", "اوریو", "Uryū", 1, 0.04, 5, re=0.22, buff={"dmg": 0.08, "t": 2}),
    ],
    # ---- Arrancar: the second release. Needs Resurrección to be active (gate "res"). ----
    "hierro": [
        _t("segunda_armor", "سگوندا اتاپا: زره", "Segunda Etapa: Armour", "آرانکارهای اسپادا", "Espada", 4, 0.12, 6, "res",
           buff={"red": 0.20, "dmg": 0.15, "t": 3, "tag": "hierro"}),
        _t("segunda_rend", "سگوندا اتاپا: دریدن", "Segunda Etapa: Rend", "آرانکارهای اسپادا", "Espada", 5, 0.20, 5, "res",
           m=2.8, pierce=0.30),
    ],
    # ---- Shinigami: a clash of spirit pressure (takes some of the foe's reiatsu and weakens its next blows) ----
    "shunpo": [
        _t("reiatsu_clash", "برخورد ریاتسو", "Reiatsu Clash", "کنپاچی، آیزن", "Kenpachi, Aizen", 2, 0.10, 5,
           m=0.8, steal_re=0.20, debuff={"dmg": -0.10, "t": 2}),
    ],
}

# Dec 26, batch 5: counterplay moves (Shunpo: Behind, Snare Mine ...) - every one has a clear answer, see data_abilities_pack2.
from data_abilities_pack2 import COUNTER_TYPES  # noqa: E402
for _fid, _lst in COUNTER_TYPES.items():
    _have = {t["id"] for t in EXTRA_TYPES.get(_fid, [])}
    EXTRA_TYPES.setdefault(_fid, []).extend(t for t in _lst if t["id"] not in _have)
