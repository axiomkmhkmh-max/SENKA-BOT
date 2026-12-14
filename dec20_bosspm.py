"""Dec 20: skills against the world boss, from the boss panel in the private chat.

Until now the boss panel in the bot's private chat (`bossinfo`, opened from the world menu) had one attack button and a blade / Hadō
switch. This adds a "⚡ Skills" page (code `bsk`) listing every damaging skill the player could press in a normal fight (heavy strike,
Hadō, race and blade techniques, general skill ...), exactly the buttons of the normal attack panel. A tap (`bsa`) runs the real
boss_hit flow once: same shared cooldown, same combo, same boss answer (dec16_bossfight), same payout. The chosen action replaces the plain
blade blow of that one hit, so nothing in service_world.py is edited.

Why a cooldown of its own: boss_hit builds the player fresh for every hit (full reiatsu, no cooldowns), so a skill would be free to
repeat. Every skill therefore has its own cooldown in seconds (SKILL_CD), on top of the shared boss-hit cooldown.

Installed by dec12_patch.install() (last in its list). The engine hook is installed at once, the two panels a moment later, once every
handler module has been imported (same reason as dec16 / dec18 / dec19). Tune SKILL_CD below.
"""
import asyncio
import contextvars
import logging
import sys
import time

log = logging.getLogger("senka.dec20")

DEFAULT_CD = 45   # seconds between two uses of the same skill
SKILL_CD = {"hvy": 25, "kd": 30, "gs": 30, "t1": 40, "t2": 50, "t3": 60, "sg": 45, "bt": 50, "b2": 45, "b3": 55, "b4": 55, "b5": 60}
# buttons of the normal attack panel that make sense as ONE blow at the boss (no moves, no guard, no multi-turn setup)
ALLOWED = ("hvy", "kd", "gt", "sg", "t1", "t2", "t3", "bt", "b2", "b3", "b4", "b5", "gs", "blv", "bla", "bal", "neg", "bnt", "if",
           "ks1", "ks2", "ks3", "ks4", "ks5")

_ACTION = contextvars.ContextVar("dec20_action", default=None)
_installed = False


def pick_skills(rows) -> list:
    """[(label, action)] of the skill buttons in the rows of handlers_combat._act_rows (pure, easy to test)."""
    out = []
    for row in rows:
        for b in row:
            if len(b) < 3 or b[1] not in ("ba", "pa"):
                continue
            _, _, act = str(b[2]).partition(".")
            if act in ALLOWED:
                out.append((b[0], act))
    return out


def T(ctx, fa, en):
    return fa if ctx.lang == "fa" else en


# ---- engine hook ------------------------------------------------------------------------------------------------------------------
def _wrap_deal(orig):
    """While a skill is armed, the plain blade blow of service_world.boss_hit is replaced by the chosen action (once per hit)."""
    def _deal(state, side, power, rng, ev, kind="atk", *a, **kw):
        act = _ACTION.get()
        if (act and kind == "atk" and side == "a" and power == 1.0 and not state.get("_dec20")
                and (state.get("b") or {}).get("foe") == "world_boss"):
            state["_dec20"] = 1   # the action itself calls _deal again: let those inner blows through untouched
            import engine as E
            new = E._do_action(state, act, rng)
            ev.extend(new)
            return sum(int(e.get("n", 0) or 0) for e in new if e.get("k") == "hit")
        return orig(state, side, power, rng, ev, kind, *a, **kw)
    _deal.__wrapped__ = orig
    return _deal


def _rebind(orig, new):
    for mod in list(sys.modules.values()):
        try:
            d = mod.__dict__
        except Exception:
            continue
        for key, val in list(d.items()):
            if val is orig:
                d[key] = new


# ---- panels -----------------------------------------------------------------------------------------------------------------------
async def skills_panel(ctx, arg):
    import engine as E
    import ui
    from data_bosses import BOSS_BY_ID
    from data_weapons import ELEMENTS
    from handlers_combat import _act_rows
    from render import boss_text
    from service_combat import build_player
    from service_player import get_char
    from service_world import active_boss
    from ui import Out, chunk, nav
    d = await active_boss()
    if not d or d.get("hp", 0) <= 0:
        return await ui.REGISTRY["bossinfo"](ctx, "")
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"), [nav(ctx)])
    b = BOSS_BY_ID[d["boss_id"]]
    player = await build_player(ch)
    foe = E.new_fighter("Boss", b["level"], {"zanjutsu": 1, "kido": 1, "hakuda": b["defense"] * 2, "hoho": 1, "reiatsu": 1}, 10 ** 9, 100,
                        {"attack": 1, "element": ELEMENTS[sum(map(ord, b["_id"])) % 8], "skills": [], "weapon_type": "melee"}, armor=0)
    foe["foe"] = "world_boss"
    skills = pick_skills(_act_rows(ctx, player, d["_id"], pub=False, dist=None))
    btns = [(label, "bsa", f"{d['_id']}.{act}") for label, act in skills]
    rows = chunk(btns, 2) if btns else []
    rows.append([(ctx.t("b_attack"), "bh", d["_id"], True)])
    rows.append(nav(ctx, ("bossinfo", "")))
    hint = T(ctx, "\n\n⚡ <b>اسکیل‌ها</b>: هر اسکیل یک ضربه به باس می‌زند و کول‌داون جدا دارد."
                  + ("" if btns else "\nالان اسکیلی آماده نداری؛ ضربه‌ی ساده بزن."),
             "\n\n⚡ <b>Skills</b>: each skill is one strike at the boss with its own cooldown."
             + ("" if btns else "\nNo skill is ready right now; use the plain attack."))
    return Out(boss_text(ctx.lang, d) + hint, rows)


async def skill_use(ctx, arg):
    import ui
    from database import col, try_cooldown
    from service_world import active_boss
    from ui import Out
    sid, _, act = (arg or "").partition(".")
    if act not in ALLOWED:
        return Out(alert=T(ctx, "این اسکیل برای باس قابل استفاده نیست.", "This skill cannot be used on the boss."))
    now = time.time()
    rec = await col("cooldowns").find_one({"key": f"bosshit:{ctx.uid}"})
    left = int(float((rec or {}).get("until", 0) or 0) - now + 0.999)
    if left > 0:   # the shared boss-hit cooldown: say so before the skill's own cooldown is spent
        return Out(alert=ctx.t("wait_s", n=left))
    wait = await try_cooldown(f"bsk:{ctx.uid}:{act}", SKILL_CD.get(act, DEFAULT_CD))
    if wait:
        return Out(alert=T(ctx, f"⏳ این اسکیل {wait} ثانیه‌ی دیگر آماده می‌شود.", f"⏳ This skill is ready in {wait}s."))
    token = _ACTION.set(act)
    try:
        out = await ui.REGISTRY["bh"](ctx, sid)
    finally:
        _ACTION.reset(token)
    d = await active_boss()
    if d and d["_id"] == sid and d.get("hp", 0) > 0 and getattr(out, "alert", None):
        new = await skills_panel(ctx, "")
        new.alert = out.alert
        return new
    return out


def _wrap_info(fn):
    async def boss_info_with_skills(ctx, arg):
        out = await fn(ctx, arg)
        try:
            if ctx.private and out is not None and out.rows and any(b[1] == "bh" for row in out.rows for b in row) \
                    and not any(b[1] == "bsk" for row in out.rows for b in row):
                out.rows.insert(1, [(T(ctx, "⚡ اسکیل‌ها", "⚡ Skills"), "bsk", "")])
        except Exception:
            log.exception("dec20: skills button not added")
        return out
    boss_info_with_skills.__wrapped__ = fn
    return boss_info_with_skills


async def _late_install():
    try:
        for _ in range(240):
            if all(m in sys.modules for m in ("handlers_combat", "scheduler")):
                break
            await asyncio.sleep(0.5)
        await asyncio.sleep(1.0)
        import ui
        reg = ui.REGISTRY
        reg["bsk"], reg["bsa"] = skills_panel, skill_use
        if "bossinfo" in reg:
            reg["bossinfo"] = _wrap_info(reg["bossinfo"])
        log.info("dec20 boss skill panels installed")
    except Exception:
        log.exception("dec20 panels failed; boss skills are off")


def install() -> bool:
    global _installed
    if _installed:
        return False
    import engine as E
    orig = E._deal
    new = _wrap_deal(orig)
    _rebind(orig, new)
    E._deal = new
    try:
        asyncio.get_running_loop().create_task(_late_install())
    except RuntimeError:
        log.warning("dec20: no running loop; panels not installed")
    _installed = True
    log.info("dec20 installed")
    return True
