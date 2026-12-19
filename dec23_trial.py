"""Dec 23: the Bankai spirit trial. A blade's Bankai opens only after its spirit approves of the wielder in a fight.

One hook module, installed by dec12_patch.install() after dec23_originals. Nothing in a core file is edited:
  * a new panel `d23t` (the trial) and a new action `d23g` (fight the spirit) are put in the handler registry, a moment after start-up,
    once every handler module has been imported (same reason as dec18 / dec19);
  * `znp` (the Zanpakutō panel) gets a button to the trial while the wielder needs it;
  * `zrel` (release) is wrapped: pressing the Bankai button without the spirit's approval opens the trial instead.

The rule
  * It applies to the four original blades (dec23_originals). TRIAL_ALL_BLADES = True makes every blade ask for it.
  * Needs the Shikai to be open (the spirit answers a wielder who already carries the blade) and the usual Bankai gate (level and Mastery)
    still applies on top: the trial replaces nothing, it is one more condition.
  * The fight is the Inner World duel (service_soul.inner_duel) with a harder spirit: a mirror of the player with TRIAL_SPIRIT_DMG x damage
    and TRIAL_SPIRIT_HP x HP, simulated at once. A loss costs TRIAL_CD seconds of waiting; a win is kept for good
    (characters.zanpakuto.trial.<blade_id> = True) and pays XP once.
  * A player whose Bankai is already open is never asked: nothing already earned is touched.
Every number is a knob below.
"""
import asyncio
import logging
import random
import sys
import time

log = logging.getLogger("senka.dec23trial")

# ---- knobs ----------------------------------------------------------------------------------------------------------------
TRIAL_ALL_BLADES = True      # Every registered Zanpakuto needs its spirit's approval before Bankai; existing Bankai stays grandfathered.
TRIAL_SPIRIT_DMG = 1.30      # the spirit's damage multiplier (the Inner World duel uses 1.10)
TRIAL_SPIRIT_HP = 1.25       # the spirit's HP multiplier (1.0 = same pool as the player)
TRIAL_CD = 6 * 3600          # seconds to wait after a lost trial (per blade)
TRIAL_XP_K = 10              # XP of the first win = TRIAL_XP_K plain wins of the player's level (as the Inner World duel)
TRIAL_MAX_TURNS = 600        # safety cap of the simulated fight
_installed = False


def T(ctx, fa, en):
    return fa if ctx.lang == "fa" else en


# ---- pure helpers (tests call these) -----------------------------------------------------------------------------------------
def trial_blades() -> set:
    """Blade ids whose Bankai needs the spirit's approval."""
    if TRIAL_ALL_BLADES:
        import data_zanpakuto as Z
        return set(Z.BLADE_STAGES)
    import dec23_originals as O
    return set(O.blade_ids())


def trial_passed(z: dict, bid=None) -> bool:
    z = z or {}
    bid = bid or z.get("blade_id")
    return bool(bid and (z.get("trial") or {}).get(bid))


def trial_needed(z: dict) -> bool:
    """True when this Zanpakutō state (characters.zanpakuto) holds a blade that asks for approval that has not been given yet."""
    z = z or {}
    bid = z.get("blade_id")
    if not bid or not z.get("shikai") or z.get("bankai") or bid not in trial_blades():
        return False
    return not trial_passed(z, bid)


def spirit_boost(spirit: dict) -> dict:
    """Make the mirror the spirit: more damage, more HP (in place)."""
    from dec12_patch import scale_hp
    mods = spirit.setdefault("mods", {})
    mods["dmg"] = float(mods.get("dmg", 1.0)) * TRIAL_SPIRIT_DMG
    scale_hp(spirit, TRIAL_SPIRIT_HP)
    return spirit


def duel(me: dict, spirit: dict, rng, max_turns: int = None):
    """Simulate the fight (both sides on the AI). -> (player won, turns)."""
    import engine as E
    me["ai"] = spirit["ai"] = True
    st = E.new_state(me, spirit, rng, pvp=True)
    guard, cap = 0, int(max_turns or TRIAL_MAX_TURNS)
    while not st["done"] and guard < cap:
        E.do_action(st, E.ai_choose(st, st["cur"], rng), rng)
        guard += 1
    return st.get("winner") == "a", int(st.get("turn", 0))


# ---- storage / state ---------------------------------------------------------------------------------------------------------
async def _load(uid):
    """(character, validated zanpakuto state) as the Zanpakutō panel sees them."""
    from handlers_zanpakuto import _state
    return await _state(uid)


async def _cooldown(uid, bid) -> int:
    from database import col
    from service_soul import left
    d = await col("soul").find_one({"user_id": uid}) or {}
    return left((d.get(f"trial_{bid}") or {}).get("at"), TRIAL_CD)


async def run_trial(uid: int):
    """Fight the spirit of the chosen blade. -> (status, data). Status: noreg, race, noblade, done, noshikai, wait, fighting, cooldown, ok."""
    from database import col, try_cooldown
    from service_combat import blocking_pve, build_player
    from service_player import add_xp
    from service_soul import plain_xp
    from data_zanpakuto import stage_name
    ch, z = await _load(uid)
    if not ch:
        return "noreg", None
    if ch.get("race") not in ("shinigami", "visored"):
        return "race", None
    bid = z.get("blade_id")
    if not bid or bid not in trial_blades():
        return "noblade", None
    if z.get("bankai") or trial_passed(z, bid):
        return "done", None
    if not z.get("shikai"):
        return "noshikai", None
    if await try_cooldown(f"d23t:cd:{uid}", 4):      # double tap
        return "wait", None
    cd = await _cooldown(uid, bid)
    if cd:
        return "cooldown", cd
    if await blocking_pve(uid):
        return "fighting", None
    nm_en = stage_name(bid, "shikai", "en") or bid
    me = await build_player(ch)
    spirit = spirit_boost(await build_player(ch, name=f"\U0001f47b {nm_en} (Spirit)"))
    win, turns = duel(me, spirit, random.Random())
    await col("soul").update_one({"user_id": uid}, {"$set": {f"trial_{bid}": {"at": int(time.time()), "win": win}}}, upsert=True)
    xp = 0
    if win:
        r = await col("characters").update_one({"user_id": uid, f"zanpakuto.trial.{bid}": {"$ne": True}},
                                               {"$set": {f"zanpakuto.trial.{bid}": True}})
        if getattr(r, "modified_count", 0):
            _, _, xp = await add_xp(uid, plain_xp(int(ch["level"])) * TRIAL_XP_K, "spirit_trial")
    return "ok", {"win": win, "turns": turns, "xp": xp, "blade": bid}


# ---- panels ------------------------------------------------------------------------------------------------------------------
def _title(ctx):
    from ui import SEP
    return f"⚔️ <b>𝖲𝖤𝖭𝖪𝖠</b> | <b>{T(ctx, 'چالش روح تیغه', 'Spirit Trial')}</b>\n{SEP}\n"


def _pct(k):
    return f"{round((float(k) - 1) * 100)}%"


async def trial_panel(ctx, arg):
    from data_zanpakuto import stage_name
    from ui import Out, nav
    ch, z = await _load(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"), [nav(ctx)])
    back = nav(ctx, ("znp", ""))
    title = _title(ctx)
    bid = z.get("blade_id")
    if not bid or bid not in trial_blades():
        return Out(title + T(ctx, "تیغه‌ای که انتخاب کرده‌ای برای بانکای نیازی به چالش روح ندارد.",
                                    "The blade you carry needs no spirit trial for its Bankai."), [back])
    name = stage_name(bid, "shikai", ctx.lang) or bid
    if z.get("bankai") or trial_passed(z, bid):
        return Out(title + T(ctx, f"✅ روح <b>{name}</b> تو را پذیرفته است. بانکای را از پانل زانپاکتو آزاد کن (با سطح و مهارت لازم).",
                                    f"✅ The spirit of <b>{name}</b> has accepted you. Unlock the Bankai from the Zanpakutō panel (level and Mastery still apply)."), [back])
    if not z.get("shikai"):
        return Out(title + T(ctx, f"روح <b>{name}</b> فقط با کسی حرف می‌زند که شیکای را آزاد کرده باشد. ابتدا شیکای را باز کن.",
                                    f"The spirit of <b>{name}</b> only speaks to a wielder whose Shikai is open. Unlock the Shikai first."), [back])
    cd = await _cooldown(ctx.uid, bid)
    text = title + T(
        ctx,
        f"👻 <b>{name}</b> به همه بانکای نمی‌دهد. روح تیغه خودت را در آینه می‌بیند و با تو می‌جنگد: حریفی با توان تو، اما قوی‌تر.\n"
        f"⚔️ روح: +{_pct(TRIAL_SPIRIT_DMG)} آسیب، +{_pct(TRIAL_SPIRIT_HP)} جان.\n"
        f"برد = تأیید همیشگی (دوباره لازم نیست). باخت = {TRIAL_CD // 3600} ساعت صبر.",
        f"👻 <b>{name}</b> does not hand its Bankai to just anyone. Its spirit sees you in the mirror and fights you: your own power, but stronger.\n"
        f"⚔️ Spirit: +{_pct(TRIAL_SPIRIT_DMG)} damage, +{_pct(TRIAL_SPIRIT_HP)} HP.\n"
        f"A win is kept for good. A loss means {TRIAL_CD // 3600} hours of waiting.")
    rows = []
    if cd:
        text += "\n\n" + T(ctx, f"⏳ روح هنوز استراحت می‌کند: {cd // 3600} ساعت و {cd % 3600 // 60} دقیقه مانده.",
                                f"⏳ The spirit is resting: {cd // 3600}h {cd % 3600 // 60}m left.")
    else:
        rows.append([(T(ctx, "⚔️ با روح بجنگ", "⚔️ Fight the spirit"), "d23g", "")])
    rows.append(back)
    return Out(text, rows)


async def trial_go(ctx, arg):
    from data_zanpakuto import stage_name
    from ui import Out, nav
    status, d = await run_trial(ctx.uid)
    if status == "wait":
        return Out(alert=T(ctx, "کمی صبر کن.", "Slow down a moment."))
    if status == "fighting":
        return Out(alert=T(ctx, "الان در نبرد هستی.", "You are in a fight right now."))
    if status == "noreg":
        return Out(ctx.t("not_registered"), [nav(ctx)])
    if status == "race":
        return Out(alert=T(ctx, "این مسیر فقط برای شینیگامی و ویزورد است.", "This path is for Shinigami and Visored only."))
    if status != "ok":
        out = await trial_panel(ctx, "")     # cooldown / done / noblade / noshikai: show where things stand
        if status == "cooldown":
            out.alert = T(ctx, "روح هنوز استراحت می‌کند.", "The spirit is still resting.")
        return out
    name = stage_name(d["blade"], "shikai", ctx.lang) or d["blade"]
    if d["win"]:
        text = _title(ctx) + T(
            ctx,
            f"👻 روح <b>{name}</b> بعد از {d['turns']} نوبت سر فرو آورد: «تو شایستهٔ بانکای منی.»\n✅ تأیید روح برای همیشه ثبت شد." + (f"\n✨ +{d['xp']} XP" if d["xp"] else ""),
            f"👻 The spirit of <b>{name}</b> bows after {d['turns']} turns: «You are worthy of my Bankai.»\n✅ The spirit's approval is yours for good." + (f"\n✨ +{d['xp']} XP" if d["xp"] else ""))
    else:
        text = _title(ctx) + T(
            ctx,
            f"👻 روح <b>{name}</b> تو را نپذیرفت (بعد از {d['turns']} نوبت). {TRIAL_CD // 3600} ساعت بعد دوباره بیا.",
            f"👻 The spirit of <b>{name}</b> did not accept you (after {d['turns']} turns). Come back in {TRIAL_CD // 3600} hours.")
    return Out(text, [nav(ctx, ("znp", ""))])


# ---- hooks -------------------------------------------------------------------------------------------------------------------
def _wrap_release(orig):
    """zrel: the Bankai button (arg "2") opens the trial while the spirit has not approved."""
    async def zrel(ctx, arg):
        if arg == "2":
            try:
                ch, z = await _load(ctx.uid)
                if ch and trial_needed(z):
                    out = await trial_panel(ctx, "")
                    out.alert = T(ctx, "روح تیغه هنوز تو را نپذیرفته: ابتدا چالش روح را ببر.", "The blade's spirit has not accepted you yet: win the spirit trial first.")
                    return out
            except Exception:
                log.exception("dec23 trial gate failed; the Bankai release goes on as before")
        return await orig(ctx, arg)
    zrel.__wrapped__ = orig
    return zrel


def _wrap_panel(orig):
    """znp: a button to the trial while this wielder needs it (Shikai open, spirit not yet won)."""
    async def znp(ctx, arg):
        out = await orig(ctx, arg)
        try:
            rows = getattr(out, "rows", None)
            if rows is not None and not any(b[1] == "d23t" for row in rows for b in row):
                ch, z = await _load(ctx.uid)
                if ch and z.get("shikai") and trial_needed(z):
                    rows.insert(max(0, len(rows) - 1), [(T(ctx, "👻 چالش روح تیغه", "👻 Spirit trial"), "d23t", "")])
        except Exception:
            log.exception("dec23 trial button failed")
        return out
    znp.__wrapped__ = orig
    return znp


async def _late_install():
    try:
        for _ in range(240):
            if all(m in sys.modules for m in ("scheduler", "handlers_zanpakuto")):
                break
            await asyncio.sleep(0.5)
        await asyncio.sleep(1.0)
        import handlers_zanpakuto as H
        import ui
        reg = ui.REGISTRY
        reg["d23t"], reg["d23g"] = trial_panel, trial_go
        if "zrel" in reg:
            reg["zrel"] = _wrap_release(reg["zrel"])
        if "znp" in reg:
            orig = reg["znp"]
            new = _wrap_panel(orig)
            reg["znp"] = new
            if getattr(H, "zanpakuto_panel", None) is orig:   # the panel is also called directly (blade_set, train, release): same button there
                H.zanpakuto_panel = new
        log.info("dec23 trial installed")
    except Exception:
        log.exception("dec23 trial failed; the Bankai needs no spirit approval")


def install() -> bool:
    global _installed
    if _installed:
        return False
    try:
        asyncio.get_running_loop().create_task(_late_install())
    except RuntimeError:
        log.warning("dec23 trial: no running loop; panel not installed")
    _installed = True
    log.info("dec23 trial hooks installed (original blades: %s)", sorted(trial_blades()))
    return True
