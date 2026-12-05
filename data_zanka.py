"""Ryūjin Jakka (blade id zanka_no_tachi): the scorch. Pure data.

Shikai (Ryūjin Jakka) lights a light, steady burn on the foe; Bankai (Zanka no Tachi) lights a strong one that ticks every
turn from the moment of release and cannot be cleansed. Share = part of the foe's base HP pool lost at the start of each
of the foe's turns for as long as the wielder's form lasts. Three kinds of foe: ordinary PvE, bosses (a share of a huge pool
is a lot, so it is small) and PvP (a player has a pool and an answer, so it is mild).
"""
BLADE_ID = "zanka_no_tachi"
RACES = ("shinigami", "visored")
SCORCH = {
    1: {"pve": 0.020, "boss": 0.006, "pvp": 0.010},   # Shikai
    2: {"pve": 0.120, "boss": 0.020, "pvp": 0.035},   # Bankai
}
SHIKAI_TURNS = 99   # Shikai holds for the whole fight, and so does its light burn
