"""Shinji / Sakanade Bankai (Dec 15). The design text stops after one power (Enemy Conversion), so the owner asked for the rest to be filled in.

Enemy Conversion is the design's. The other three Bankai powers are CHOICES MADE HERE in the same style (inversion, confusion, control);
change the numbers or the names below. Installed from dec21_patch.install(); kit_captains' own table is extended in place.
"""
import engine_kit as K
import kit_captains as C

BANKAI_ADD = {
    "bt": C.A("ضربه‌ی واژگون", "Inverted Blow", 0.10, 2, mult=4.5, bf_foe=C.me(miss=0.20)),
    "b3": C.A("بدن وارونه", "Reversed Body", 0.12, 3, bf_self=C.me(dodge=0.50, red=0.30)),
    "b4": C.A("فروپاشی واژگونی", "Inversion Collapse", 0.16, 3, mult=5.5, pierce=0.35, bf_foe=C.me(dmg=-0.40)),
}
_installed = False


def install() -> bool:
    global _installed
    if _installed:
        return False
    for slot, spec in BANKAI_ADD.items():
        C.KITS["sakanade"]["bankai"].setdefault(slot, spec)
        K.ICONS.setdefault(("sakanade", "bankai", slot), {"bt": "🗡", "b3": "🌀", "b4": "💥"}[slot])
    _installed = True
    return True
