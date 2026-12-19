"""Dec 12 balance hooks: more HP for ranked duels, a little more HP for PvE foes.

Why a hook module and not an edit inside service_combat.py: the change is two numbers and a flag, so it lives in one small file that is
easy to tune or remove. install() is called once from main.py before the handlers are imported. The pure helper scale_hp() has no
database or Telegram import, so tests can load this file on its own.

What it does
  * RANKED player-vs-player duels (not friendly duels, not the Gotei Trial training duel, not Hogyoku / war shadows):
    both fighters get DUEL_HP_K x HP. The duel hit cap stays a SHARE of max HP (data_misc.DUEL hit_cap, bankai_hit_cap), so a
    bigger pool means the cap is bigger in raw numbers and a strong build is no longer clipped by it. Heals, shields, DoT and
    regen are measured on the old pool (engine._hb divides by fighter['hpk']), so they stay the same in raw numbers.
  * Wild enemies, dungeon foes and bosses built by service_combat.make_enemy get PVE_HP_K x HP. Their damage is untouched.
  * Part 2 (revive chance, Gotei and Division missions, Level Dungeon, craft info) is dec12b_patch.py, the Dec 13 content pack
    (new dungeons, items, events) is dec13_patch.py and part 3 (lite dungeon keys) is dec12c_patch.py; all are installed at the end.
    The order matters: the content pack comes before the lite keys, so its dungeons get lite keys too.

Tune DUEL_HP_K and PVE_HP_K below. One knob each.
"""
import contextvars
import logging
import sys

log = logging.getLogger("senka.dec12")

DUEL_HP_K = 5.0   # ranked duels only. 1.0 = off
PVE_HP_K = 1.25   # wild enemies, dungeons, bosses (service_combat.make_enemy). 1.0 = off

_RANKED_DUEL = contextvars.ContextVar("dec12_ranked_duel", default=False)
_installed = False


def scale_hp(f: dict, k: float) -> dict:
    """Multiply a fighter's HP pool by k (>= 1) and keep heals / shields / DoT / regen on the old pool (engine._hb uses hpk)."""
    k = max(1.0, float(k))
    f["max_hp"] = max(1, int(f["max_hp"] * k))
    f["hp"] = max(1, int(f["hp"] * k))
    f["hpk"] = float(f.get("hpk", 1.0) or 1.0) * k
    return f


def install() -> bool:
    """Hook the engine and service_combat once. Returns False when it was already installed."""
    global _installed
    if _installed:
        return False
    import engine as E
    import service_combat as SC
    from database import col

    orig_new_state = E.new_state

    def new_state(a, b, *args, **kw):
        if _RANKED_DUEL.get() and kw.get("pvp"):
            scale_hp(a, DUEL_HP_K)
            scale_hp(b, DUEL_HP_K)
        return orig_new_state(a, b, *args, **kw)

    E.new_state = new_state

    orig_accept = SC.duel_accept

    async def duel_accept(sid, uid):
        # the flag is set only while this one call runs, so shadows, Hogyoku rounds and training duels are never touched
        doc = await col("battles").find_one({"sid": sid, "mode": "pvp", "status": "pending", "b_uid": uid})
        token = _RANKED_DUEL.set(bool(doc and doc.get("ranked") and not doc.get("tournament")))
        try:
            return await orig_accept(sid, uid)
        finally:
            _RANKED_DUEL.reset(token)

    duel_accept.__wrapped__ = orig_accept
    for mod in list(sys.modules.values()):  # handlers_combat did `from service_combat import duel_accept`: rebind every copy
        try:
            if getattr(mod, "duel_accept", None) is orig_accept:
                setattr(mod, "duel_accept", duel_accept)
        except Exception:
            pass
    SC.duel_accept = duel_accept

    orig_make = SC.make_enemy

    def make_enemy(*a, **kw):
        foe = orig_make(*a, **kw)
        foe["max_hp"] = max(1, int(foe["max_hp"] * PVE_HP_K))
        foe["hp"] = foe["max_hp"]
        return foe

    SC.make_enemy = make_enemy
    _installed = True
    log.info("dec12 hooks installed: ranked duel HP x%s, PvE HP x%s", DUEL_HP_K, PVE_HP_K)
    for modname in ("dec12b_patch", "dec13_patch", "dec14_patch", "dec15_patch", "dec12c_patch", "dec16_bossfight", "dec17_patch", "dec18_patch", "dec19_patch", "dec20_bosspm", "dec21_patch", "dec22_patch", "dec23_originals", "dec23_trial", "dec24_cardwheel", "dec25_special", "znp_power_pack", "dec26_pack1", "dec26_pack2", "dec26_pack3", "dec26_pack4", "dec26_pack6", "dec27_soul_sync"):  # original blades first, then all-blade spirit trial hooks
        try:
            __import__(modname).install()
        except Exception:
            log.exception("%s failed; that part is off", modname)
    return True
