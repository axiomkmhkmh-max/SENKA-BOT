"""Dec 22: owner balance requests (Zanpakutō rarity multiplies Reiatsu, Zanjutsu blows hit harder).

One hook module, installed last by dec12_patch.install(). Nothing in a core file is edited: service_combat.build_player is wrapped
and the fighter it returns is adjusted. Every number is a knob at the top of this file.

What it does
  1. Zanpakutō rarity multiplies the REIATSU stat. Until now the blade only strengthened Zanjutsu (bond + Shikai / Bankai), so a
     Mythic blade did nothing for Reiatsu, although since dec21 blade abilities draw 70% of their power from Reiatsu. The blade the
     character carries now multiplies the effective Reiatsu: Common x1, Rare x1.2, Epic x1.4, Legendary x1.6, Mythic x1.8,
     Special x2.0 (the "base multiplier of swords" table). The first draft of this table was x1.00 .. x1.25 (too low).
     The multiplier is applied to the EFFECTIVE (soft-capped) stat, so x2 really is twice the Reiatsu in a blow, not twice the raw
     points; the pool of Reiatsu (max_re, 15 per effective point as in service_player.max_reiatsu) grows with it.
  2. Zanjutsu blows hit harder. Plain and heavy blows are both built from the same Zanjutsu part (zpart = Zanjutsu x zmult + weapon),
     so ZAN_DMG_K on the fighter's zmult raises both at once and the heavy / plain ratio stays what the engine says (a heavy blow is
     the plain blow x1.6). Every other Zanjutsu-fed blow (finishers, blade techniques: 30% Zanjutsu) follows.

Players only: wild enemies, bosses and the raid maths (dec16 / dec20) call build_player too and follow it by design.
"""
import logging
import sys

log = logging.getLogger("senka.dec22")

# ---- knobs --------------------------------------------------------------------------------------------------------------
# blade tier (data_zanpakuto.blade_tier) -> multiplier on the effective Reiatsu stat. Tier 6 "Special" is for the original blades
# (the roadmap's Mythic-plus swords); no blade has it yet. Without a blade: 1.0.
REIATSU_BLADE_K = {1: 1.0, 2: 1.2, 3: 1.4, 4: 1.6, 5: 1.8, 6: 2.0}
ZAN_DMG_K = 1.5                  # on the fighter's zmult: plain AND heavy Zanjutsu blows (was 1.0)
RE_POOL_PER_POINT = 15           # service_player.max_reiatsu: 15 Reiatsu pool per effective Reiatsu point
SPECIAL_TIER_NAME = ("🌟", "ویژه", "Special")
_installed = False


# ---- pure helpers (tests call these) ---------------------------------------------------------------------------------------
def inv_soft(y: float) -> float:
    """The raw stat whose data_races.soft_stat is y (soft_stat: x1 to 150, x0.85 to 300, x0.6 to 600, x0.4 beyond)."""
    y = max(0.0, float(y))
    if y <= 150:
        return y
    if y <= 150 + 150 * 0.85:
        return 150 + (y - 150) / 0.85
    if y <= 150 + 150 * 0.85 + 300 * 0.6:
        return 300 + (y - (150 + 150 * 0.85)) / 0.6
    return 600 + (y - (150 + 150 * 0.85 + 300 * 0.6)) / 0.4


def reiatsu_k(blade_id) -> float:
    """The Reiatsu multiplier of the blade a character carries (1.0 for none)."""
    if not blade_id:
        return 1.0
    from data_zanpakuto import blade_tier
    t = max(1, min(max(REIATSU_BLADE_K), int(blade_tier(blade_id))))
    return float(REIATSU_BLADE_K[t])


def boost_fighter(f: dict) -> dict:
    """Apply the Reiatsu blade multiplier and the Zanjutsu damage knob to a built player, in place."""
    from data_races import soft_stat
    k = reiatsu_k(f.get("blade"))
    if k != 1.0:
        old = soft_stat(f["stats"].get("reiatsu", 0))
        new = old * k
        f["stats"]["reiatsu"] = inv_soft(new)
        gain = int((new - old) * RE_POOL_PER_POINT)
        f["max_re"] = int(f["max_re"]) + gain
        f["re"] = int(f["re"]) + gain
    f["zmult"] = float(f.get("zmult", 1.0)) * ZAN_DMG_K
    f["_dec22"] = True   # marker: the fighter has been boosted (never boost twice)
    return f


def _wrap_build(orig):
    async def build_player(ch, name=None):
        f = await orig(ch, name)
        try:
            if isinstance(f, dict) and not f.get("_dec22"):
                boost_fighter(f)
        except Exception:
            log.exception("dec22 boost failed; the player keeps the old numbers")
        return f
    build_player.__wrapped__ = orig
    return build_player


def _rebind(orig, new):
    """Modules that did `from service_combat import build_player` hold their own copy: point them at the wrapper too."""
    for mod in list(sys.modules.values()):
        try:
            d = mod.__dict__
        except Exception:
            continue
        for k, v in list(d.items()):
            try:
                if v is orig:
                    d[k] = new
            except Exception:
                pass


def install() -> bool:
    global _installed
    if _installed:
        return False
    import service_combat as SC
    import data_zanpakuto as Z
    Z.TIER_NAMES.setdefault(6, SPECIAL_TIER_NAME)   # tier_label() must not fail for a Special blade
    orig = SC.build_player
    new = _wrap_build(orig)
    SC.build_player = new
    _rebind(orig, new)
    _installed = True
    log.info("dec22 installed (Reiatsu blade k %s, Zanjutsu x%s)", REIATSU_BLADE_K, ZAN_DMG_K)
    return True
