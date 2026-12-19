"""Dec 26, batch 2: variety inside the fights that already exist (Soul Tower and the fixed dungeons). No new menus, no new event kinds.

  1. DAILY MODIFIER. Every day one modifier changes how the enemies of the Soul Tower and of the fixed dungeons behave
     (Brutal / Glass / Iron / Hunter / Calm, see MODS). Harder days pay more: the win pays `pay` x XP (and coins, in the tower).
     The modifier is shown in the enemy's name ("<name> · 💀 Brutal Day · 🔥"), so no screen had to change.
  2. DAILY ELEMENT. The element of the enemies of one dungeon (or of the tower) is fixed for the day, so a player can bring the
     weapon that beats it. The engine already had the maths (engine.elem_mult: x1.5 / x0.75, the hit line shows 🔺 / 🔻); the
     enemy's element was random and invisible, now it is predictable and printed in the name.
  3. BOSS PHASES. The last-stage boss of a dungeon and a Soul Tower Warden now go through the same phases the Final Judgment
     bosses use (engine.start_turn: at 1/3 and 2/3 of its HP lost the boss hits +12% harder and is faster, from the second phase
     it dodges more, from the third it sets the arena on fire). The engine and render.py already print those lines in both languages.
     It is switched on by giving the battle state a `final_judgment` block with stage 0, so nothing of the real Final Judgment
     (stage 5 / 10 extras, its own settle) is touched.

Live knobs (read with .get, no config edit needed; add them to config.GAME_DEFAULTS to make them `set`-able):
  daymod_on        1 = daily modifier on (default 1)
  boss_element_on  1 = daily element on (default 1)
  boss_phases      number of boss phases, 0 = off (default 3)

Only plain Soul Tower floors and fixed dungeons are touched; war, Christmas, Final Judgment, guild quests, level bosses,
Hogyoku duels and evolution trials are skipped (see `eligible`). Installed by dec12_patch.install().
The pure helpers import nothing from the game, so tests can load this file on its own.
"""
import contextvars
import inspect
import logging
import random as _random
import sys
import time

log = logging.getLogger("senka.dec26b")

# key: icon, fa, en, hp = enemy HP x, dmg = enemy damage x, crit = enemy crit chance added, pay = reward x of a win
MODS = {
    "brutal": {"icon": "💀", "fa": "روز بی‌رحم", "en": "Brutal Day", "hp": 1.15, "dmg": 1.20, "crit": 0.0, "pay": 1.25},
    "glass": {"icon": "🔮", "fa": "روز شیشه‌ای", "en": "Glass Day", "hp": 0.70, "dmg": 1.35, "crit": 0.0, "pay": 1.10},
    "iron": {"icon": "🛡️", "fa": "روز آهنین", "en": "Iron Day", "hp": 1.45, "dmg": 0.85, "crit": 0.0, "pay": 1.15},
    "hunter": {"icon": "🎯", "fa": "روز شکارچی", "en": "Hunter Day", "hp": 1.00, "dmg": 1.10, "crit": 0.15, "pay": 1.10},
    "calm": {"icon": "🍃", "fa": "روز آرام", "en": "Calm Day", "hp": 1.00, "dmg": 0.90, "crit": 0.0, "pay": 1.00},
}
MOD_ORDER = tuple(MODS)
ELEMENT_ICON = {"fire": "🔥", "water": "💧", "wind": "🌪️", "earth": "🪨", "lightning": "⚡", "thunder": "⚡", "ice": "❄️",
                "light": "✨", "dark": "🌑", "poison": "☠️", "shadow": "🌑", "holy": "✨"}
DEFAULT_PHASES = 3
# dungeon keys that mean "not a plain tower floor / fixed dungeon": these fights are never touched
SKIP_KEYS = ("hog", "war", "xmas", "final_judgment", "gq", "lboss")

_CTX = contextvars.ContextVar("dec26_ctx", default=None)
_installed = False


# ---- pure helpers (tests call these) ------------------------------------------------------------------------------------------
def day_number(now: float = None) -> int:
    return int((time.time() if now is None else now) // 86400)


def _block(block: int) -> list:
    """One shuffled round of all modifiers. If its first one equals the last of the round before, the first two swap places
    (the last of a round is never touched, so the check above stays true for the next round)."""
    order = list(MOD_ORDER)
    _random.Random(f"mod:{int(block)}").shuffle(order)
    if block > 0:
        prev = list(MOD_ORDER)
        _random.Random(f"mod:{int(block) - 1}").shuffle(prev)
        if order[0] == prev[-1]:
            order[0], order[1] = order[1], order[0]
    return order


def modifier_for_day(day: int) -> str:
    """The modifier of a day: the same for everybody, never the same two days in a row, every modifier once in every five days."""
    n = len(MOD_ORDER)
    return _block(int(day) // n)[int(day) % n]


def element_for(day: int, scope: str, elements) -> str:
    """The element of the enemies of `scope` (a dungeon id, or 'tower') on this day."""
    return _random.Random(f"el:{int(day)}:{scope}").choice(sorted(elements))


def eligible(dungeon, trial, known_dungeons) -> str:
    """'tower', 'dungeon' or '' (not touched) for the dungeon block of a pve_start call."""
    if not dungeon or trial:
        return ""
    if any(dungeon.get(k) for k in SKIP_KEYS):
        return ""
    if dungeon.get("tower"):
        return "tower"
    return "dungeon" if dungeon.get("id") in known_dungeons else ""


def apply_mod(foe: dict, key: str) -> dict:
    """The enemy's side of a modifier. The foe is at full HP when the fight starts."""
    m = MODS[key]
    foe["max_hp"] = max(1, int(foe["max_hp"] * m["hp"]))
    foe["hp"] = foe["max_hp"]
    foe["mods"]["dmg"] = float(foe["mods"].get("dmg", 1.0)) * m["dmg"]
    if m["crit"]:
        foe["mods"]["crit"] = float(foe["mods"].get("crit", 0.0)) + m["crit"]
    return foe


def label(mod, element, lang: str) -> str:
    parts = []
    if mod:
        m = MODS[mod]
        parts.append(f"{m['icon']} {m['fa' if lang == 'fa' else 'en']}")
    if element:
        parts.append(ELEMENT_ICON.get(element, str(element)))
    return " · " + " · ".join(parts) if parts else ""


def reward_extra(value: int, mod) -> int:
    """The extra XP / coins a modifier adds on top of a win's normal pay."""
    if not mod or mod not in MODS:
        return 0
    return max(0, int(int(value) * (MODS[mod]["pay"] - 1.0)))


def phase_block(phases: int) -> dict:
    """The `final_judgment` block that switches engine.start_turn's boss phases on (stage 0: none of the stage extras)."""
    return {"stage": 0, "phases": int(phases), "phase": 1}


# ---- hooks ---------------------------------------------------------------------------------------------------------------------
def _rebind(orig, new):
    for mod in list(sys.modules.values()):
        try:
            if getattr(mod, getattr(orig, "__name__", ""), None) is orig:
                setattr(mod, orig.__name__, new)
        except Exception:
            pass


def _install_state_hook():
    import engine as E

    orig_new_state = E.new_state

    def new_state(a, b, *args, **kw):
        state = orig_new_state(a, b, *args, **kw)
        ctx = _CTX.get()
        if not ctx or kw.get("pvp") or not b.get("ai"):
            return state
        try:
            old = b["name"]
            if ctx.get("element"):
                b["weapon"]["element"] = ctx["element"]
            if ctx.get("mod"):
                apply_mod(b, ctx["mod"])
            b["name"] = old + label(ctx.get("mod"), ctx.get("element"), ctx.get("lang", "en"))
            for e in state.get("intro") or []:  # the opening lines were written with the old name
                for key in ("a", "d"):
                    if e.get(key) == old:
                        e[key] = b["name"]
            if int(ctx.get("phases", 0)) > 1 and b.get("foe") == "boss":
                state["final_judgment"] = phase_block(ctx["phases"])
        except Exception:
            log.exception("dec26b: state hook failed; the fight runs as it was")
        return state

    new_state.__wrapped__ = orig_new_state
    E.new_state = new_state


def _install_start():
    import service_combat as SC
    from data_races import DUNGEONS
    from data_weapons import ELEMENTS
    from database import col, game_settings

    orig = SC.pve_start
    sig = inspect.signature(orig)

    async def pve_start(uid, lang, *a, **kw):
        try:
            bound = sig.bind(uid, lang, *a, **kw).arguments
        except TypeError:
            return await orig(uid, lang, *a, **kw)
        scope = eligible(bound.get("dungeon"), bound.get("trial"), DUNGEONS)
        if not scope:
            return await orig(uid, lang, *a, **kw)
        st = await game_settings()
        day = day_number()
        mod = modifier_for_day(day) if int(st.get("daymod_on", 1)) else None
        element = (element_for(day, "tower" if scope == "tower" else str(bound["dungeon"]["id"]), ELEMENTS)
                   if int(st.get("boss_element_on", 1)) else None)
        token = _CTX.set({"mod": mod, "element": element, "phases": int(st.get("boss_phases", DEFAULT_PHASES)), "lang": lang})
        try:
            doc = await orig(uid, lang, *a, **kw)
        finally:
            _CTX.reset(token)
        if mod and doc:
            doc["dmod"] = mod
            try:
                await col("battles").update_one({"sid": doc["sid"]}, {"$set": {"dmod": mod}})
            except Exception:
                log.exception("dec26b: could not store the modifier on the battle")
        return doc

    pve_start.__wrapped__ = orig
    _rebind(orig, pve_start)
    SC.pve_start = pve_start


def _install_settle():
    import service_combat as SC
    from service_player import add_coins, add_xp

    orig = SC.pve_settle

    async def pve_settle(doc):
        out = await orig(doc)
        mod = (doc or {}).get("dmod")
        if not out or not mod or not out.get("win"):
            return out
        try:
            uid = doc["user_id"]
            xp_x, coin_x = reward_extra(out.get("xp", 0), mod), reward_extra(out.get("coins", 0), mod)
            if xp_x > 0:
                res = await add_xp(uid, xp_x, "daymod")
                got = int(res[2]) if isinstance(res, tuple) and len(res) >= 3 else xp_x
                out["xp"] = int(out.get("xp", 0)) + got
                if isinstance(res, tuple) and len(res) >= 2:
                    out["levels"] = int(out.get("levels", 0) or 0) + int(res[1] or 0)
            if coin_x > 0:
                await add_coins(uid, coin_x, "daymod")
                out["coins"] = int(out.get("coins", 0)) + coin_x
            out["daymod"] = mod
        except Exception:
            log.exception("dec26b: modifier bonus failed; the normal reward was already paid")
        return out

    pve_settle.__wrapped__ = orig
    _rebind(orig, pve_settle)
    SC.pve_settle = pve_settle


def install() -> bool:
    global _installed
    if _installed:
        return False
    ok = False
    for name, fn in (("state hook", _install_state_hook), ("pve_start hook", _install_start), ("pve_settle hook", _install_settle)):
        try:
            fn()
            ok = True
            log.info("dec26b: %s installed", name)
        except Exception:
            log.exception("dec26b: %s failed; that part is off", name)
    _installed = True
    return ok
