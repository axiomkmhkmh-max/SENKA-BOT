"""Kidō Memory: a real game, not a quiz.

The bot shows three spells once, then hides them. The player taps the spells back in the same
order from buttons that are shuffled every round. A wrong tap ends the round.
"""
import random

SPELLS = [
    ("🔥", "حرارت", "Heat"),
    ("❄️", "یخ", "Frost"),
    ("⚡", "رعد", "Thunder"),
    ("🌪", "گرداب", "Vortex"),
]
SEQ_LEN = 3


def make_round(rng=random):
    """Return (sequence of spell indexes, button order as spell indexes)."""
    seq = [rng.randrange(len(SPELLS)) for _ in range(SEQ_LEN)]
    order = list(range(len(SPELLS)))
    rng.shuffle(order)
    return seq, order


def check_step(seq, picks, order, idx):
    """Judge one tap. picks = spells already tapped right; idx = button index shown to the player.
    Returns "invalid", "wrong", "next" or "right"."""
    if not (0 <= idx < len(order)):
        return "invalid"
    pos = len(picks)
    if pos >= len(seq):
        return "invalid"
    if order[idx] != seq[pos]:
        return "wrong"
    return "right" if pos + 1 == len(seq) else "next"


def seq_text(seq, lang):
    return " → ".join(f"{SPELLS[i][0]} {SPELLS[i][1 if lang == 'fa' else 2]}" for i in seq)


def spell_label(lang, idx):
    return f"{SPELLS[idx][0]} {SPELLS[idx][1 if lang == 'fa' else 2]}"
