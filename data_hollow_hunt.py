"""Hidden Hollow: a deduction game, not a quiz.

A hollow hides on one cell of a 4x4 grid. The player taps cells and gets a hint each time:
"hot" if the tapped cell touches the hollow (including diagonals), "cold" otherwise.
Five taps to find it.
"""
import random

GRID = 4
TRIES = 5


def new_target(rng=random):
    return rng.randrange(GRID * GRID)


def hint(target, cell):
    if cell == target:
        return "hit"
    tr, tc = divmod(target, GRID)
    cr, cc = divmod(cell, GRID)
    return "hot" if max(abs(tr - cr), abs(tc - cc)) == 1 else "cold"


def judge(target, guesses, cell):
    """Return ("invalid" | "repeat" | "win" | "lose" | "hot" | "cold", hint-or-None)."""
    if not (0 <= cell < GRID * GRID):
        return "invalid", None
    if cell in guesses:
        return "repeat", None
    h = hint(target, cell)
    if h == "hit":
        return "win", None
    if len(guesses) + 1 >= TRIES:
        return "lose", None
    return h, None
