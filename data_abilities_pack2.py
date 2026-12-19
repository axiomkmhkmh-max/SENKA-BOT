"""Dec 26, batch 5: COUNTERPLAY moves (pure data, no I/O, no imports).

Every move here is a normal ability TYPE of an existing family, so it needs no new button, no new engine action and no migration:
it is a card (ab_<family>_<type>), race-locked, levelled with its family and fired by the button the family already has.
Everything it does is already implemented by engine._ab_run / _ab_defend / _ab_turn_start (evade, trap), so the engine is untouched.

The point of each move is that it has ONE clear answer, and the answer is written in the card's source line so the player sees it:

  Shunpo: Behind  (ura_step)       the foe's next PHYSICAL blow misses and is answered with a big counter. It does NOT stop abilities:
                                   the answer is to hit with a Cero / Hadō / technique instead of a plain strike (or a heavy).
  Bakudo: Snare Mine (bakudo_mine) a mine laid on the current gap; it blows up at the start of your next turn. The answer is to change the
                                   gap (Shunpo, retreat, the foe's own move): then it fizzles for nothing.
  Hirenkyaku: Behind (hiren_behind) the Quincy twin of Shunpo: Behind, same answer.
  Reishi Mine (reishi_mine)        the Quincy twin of the Snare Mine, same answer.

Numbers sit next to their closest existing types (Kageuchi: evade all, counter x1.6; Sprenger: trap x3.0 behind a gate).
Behind trades the "all" of Kageuchi for a bigger counter (x2.2 / x2.0): it only ever answers plain strikes. The mines have no gate
and are weaker than Sprenger (x2.8 / x2.4 against x3.0).
"""


def _t(tid, fa, en, sfa, sen, rar, cost, cd, gate=None, **spec):
    return {"id": tid, "fa": fa, "en": en, "src": (sfa, sen), "rar": rar, "cost": cost, "cd": cd, "gate": gate, "spec": spec}


_ANS_PHYS_FA = "ابداعی — جواب: به‌جای ضربه‌ی ساده توانایی ویژه یا هادو بزن"
_ANS_PHYS_EN = "original — answer: use an ability or a Hadō, not a plain strike"
_ANS_MINE_FA = "ابداعی — جواب: فاصله را عوض کن (شونپو یا عقب‌نشینی)"
_ANS_MINE_EN = "original — answer: change the gap (Shunpo or a retreat)"

COUNTER_TYPES = {
    "shunpo": [
        _t("ura_step", "شونپوی پشت‌سر", "Shunpo: Behind", _ANS_PHYS_FA, _ANS_PHYS_EN, 3, 0.11, 5,
           evade={"n": 1, "p": 1.0, "c": 2.2, "t": 1}),
        _t("bakudo_mine", "باکودو: مین گیرانداز", "Bakudō: Snare Mine", _ANS_MINE_FA, _ANS_MINE_EN, 2, 0.13, 5,
           trap=2.8),
    ],
    "hiren": [
        _t("hiren_behind", "هیرن‌کیاکوی پشت‌سر", "Hirenkyaku: Behind", _ANS_PHYS_FA, _ANS_PHYS_EN, 3, 0.11, 5,
           evade={"n": 1, "p": 1.0, "c": 2.0, "t": 1}),
    ],
    "lblade": [
        _t("reishi_mine", "مین ریشی", "Reishi Mine", _ANS_MINE_FA, _ANS_MINE_EN, 2, 0.12, 5,
           trap=2.4),
    ],
}
