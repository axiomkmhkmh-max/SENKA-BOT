"""Dec 26, batch 4: two more existing loops get a new layer (no new menus, nothing renumbered).

  1. NPC TEAMMATES IN THE WORLD BOSS FIGHT. When few real players are fighting the boss, the gacha characters of your party fight beside
     you, so a boss is never a wall for a small player base:
       * "few" = fewer than `ally_below` (3) OTHER players struck in the last 3 minutes. With nobody else there, up to `ally_max` (3)
         characters join; each real player who shows up takes one slot back, and with `ally_below` fighters the NPCs are gone;
       * the party is the characters you picked in the party screen (max 3). Without a party the strongest characters you own come.
         A character that is out on a dispatch is away and does not come;
       * every hit of yours is followed by the strikes of the NPCs: a share of YOUR damage by rarity x role x stars x level
         (an attacker hits hardest, a tank / support little), the total never above `ALLY_TOTAL_CAP` of your hit;
       * the NPCs never land the killing blow (they leave at least 1 HP), so the kill, the last-hit bonus and the loot stay with real players;
       * only `ally_contrib` (50%) of the NPC damage counts for YOUR share of the prize pool, so a lone player cannot out-earn a full raid;
       * a tank or a support of the team also mends part of your raid HP after each hit (a little, capped);
       * the hit popup gets a short "🤝 N +damage" suffix. Nothing in service_world.py or dec16 / dec20 is edited.
  2. CAPTAIN TRIALS IN THE SOUL TOWER. Every 10th floor (10, 20, 30 ...) the Warden is a Captain fought with HIS real kit: the same AI mirror
     of YOUR build that the Hogyoku duel and the ghost duel use, but wielding the captain's blade (Shikai and Bankai open, full bond):
     Byakuya (Senbonzakura), Kenpachi (Nozarashi), Mayuri (Ashisogi Jizo), Shinji (Sakanade), Urahara (Benihime), Kyoraku (Katen
     Kyokotsu), Yamamoto (Ryujin Jakka), then round again, stronger each time (more damage and HP by floor, see captain_boost).
       * the first time you clear a captain floor in a tower season it pays SEASON POINTS (`captain_pts` + 10 per 10 floors, max 200) and
         an extra drop; replaying it pays only the normal floor reward (the tower's own "record" rule, so it cannot be farmed);
       * the fight panel is headed "🎖 Captain Trial", the result card shows the points. The daily modifier / element / phases of batch 2
         skip captain floors (the captain's kit is the variety).
     A captain that cannot be built falls back to the normal Warden of the floor: the fight is never blocked.

Live knobs (read with .get, no config edit needed):
  ally_on 1 | ally_below 3 | ally_max 3 | ally_k 1.0 | ally_contrib 0.5 | captain_on 1 | captain_pts 40

Installed by dec12_patch.install(). The pure helpers import nothing from the game, so tests can load this file on its own.
"""
import asyncio
import contextvars
import inspect
import logging
import sys
import time

log = logging.getLogger("senka.dec26d")

# ---- knobs (allies) -------------------------------------------------------------------------------------------------------------
ALLY_BELOW = 3          # NPCs fight while fewer than this many OTHER players are active
ALLY_MAX = 3            # at most this many NPCs
ALLY_TOTAL_CAP = 0.90   # all NPCs together never hit for more than this share of the player's own hit
ALLY_CONTRIB = 0.50     # share of the NPC damage that counts for the player's prize pool share
ALLY_RECENT = 180.0     # seconds: another player who struck within this long counts as "there"
RARITY_ORDER = ("Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic")
RARITY_SHARE = {"Common": 0.06, "Uncommon": 0.08, "Rare": 0.11, "Epic": 0.16, "Legendary": 0.22, "Mythic": 0.30}
ROLE_K = {"attacker": 1.25, "caster": 1.0, "tank": 0.6, "support": 0.5}
HEAL_SHARE = {"tank": 0.06, "support": 0.04}   # share of the player's raid max HP mended per hit
HEAL_CAP = 0.12
STAR_AT = (3, 6, 10)    # copies that give awakening stars 1..3 (data_chars.STAR_AT)

# ---- knobs (captains) -----------------------------------------------------------------------------------------------------------
CAPTAIN_EVERY = 10
CAPTAINS = (   # (blade id, name fa, name en): the order of the rounds, easiest first
    ("senbonzakura", "بیاکویا کوچیکی", "Byakuya Kuchiki"),
    ("nozarashi", "کنپاچی زاراکی", "Kenpachi Zaraki"),
    ("ashisogi_jizo", "مایوری کوروتسوچی", "Mayuri Kurotsuchi"),
    ("sakanade", "شینجی هیراکو", "Shinji Hirako"),
    ("benihime", "کیسوکه اوراهارا", "Kisuke Urahara"),
    ("katen_kyokotsu", "شونسویی کیوراکو", "Shunsui Kyoraku"),
    ("zanka_no_tachi", "گنریوسای یاماموتو", "Genryusai Yamamoto"),
)
CAPTAIN_BOND = 250
CAPTAIN_PTS_BASE, CAPTAIN_PTS_STEP, CAPTAIN_PTS_CAP = 40, 10, 200

_ALLY = contextvars.ContextVar("dec26d_ally", default=None)
_CAPT = contextvars.ContextVar("dec26d_capt", default=None)
_installed = False


# ---- pure helpers: allies (tests call these) --------------------------------------------------------------------------------------
def recent_others(rp, uid, now, window: float = ALLY_RECENT) -> int:
    """How many players other than `uid` struck the boss within `window` seconds (`rp` = boss_sessions.rp, written by dec16)."""
    return sum(1 for u, v in (rp or {}).items()
               if str(u) != str(uid) and now - float((v or {}).get("t", 0) or 0) <= window)


def ally_slots(others: int, party_n: int, below: int = ALLY_BELOW, cap: int = ALLY_MAX) -> int:
    """How many NPCs fight: free slots below `below` fighters, never more than the party and `cap`."""
    return max(0, min(int(party_n), int(cap), int(below) - int(others)))


def ally_share(rarity: str, role: str, copies: int, k: float = 1.0) -> float:
    """Share of the player's hit one NPC adds. Stars and level follow data_chars (level = copies up to 10)."""
    copies = max(1, int(copies))
    lvl = min(10, copies)
    star = sum(1 for t in STAR_AT if copies >= t)
    return RARITY_SHARE.get(rarity, 0.06) * ROLE_K.get(role, 1.0) * (1 + 0.25 * star) * (1 + 0.05 * (lvl - 1)) * float(k)


def ally_hits(team, dmg: int, k: float = 1.0, cap: float = ALLY_TOTAL_CAP) -> list:
    """team: [{"rarity", "role", "copies", ...}] -> [(member, damage)] with the sum capped at cap x dmg."""
    raw = [(a, ally_share(a.get("rarity"), a.get("role"), a.get("copies", 1), k)) for a in team]
    total = sum(s for _, s in raw)
    f = min(1.0, float(cap) / total) if total > 0 else 0.0
    return [(a, int(int(dmg) * s * f)) for a, s in raw]


def fit_to_hp(hits, hp: int) -> list:
    """Scale the NPC damage down so that at least 1 HP stays on the boss (NPCs never land the killing blow)."""
    allowed = max(0, int(hp) - 1)
    total = sum(d for _, d in hits)
    if total <= allowed:
        return list(hits)
    f = allowed / total if total else 0.0
    return [(a, int(d * f)) for a, d in hits]


def heal_share(team) -> float:
    """Share of the player's raid max HP the tanks / supports of the team mend after a hit."""
    return min(HEAL_CAP, sum(HEAL_SHARE.get(a.get("role"), 0.0) for a in team))


def pick_roster(party, owned: dict, away, chars: dict) -> list:
    """The NPCs that may come, best first: the chosen party, else the strongest owned characters. A character on a dispatch is away.
    `chars` = data_chars.CHAR_BY_ID, `owned` = gacha chars {id: copies}."""
    away = set(away or ())

    def mk(cid):
        c = chars[cid]
        return {"id": cid, "rarity": c["rarity"], "role": c["role"], "copies": int(owned.get(cid, 1) or 1),
                "fa": c["name_fa"], "en": c["name_en"]}
    chosen = [mk(c) for c in (party or []) if c in owned and c in chars and c not in away]
    if chosen:
        return chosen
    rest = [mk(c) for c in owned if c in chars and c not in away]
    rest.sort(key=lambda m: (-RARITY_ORDER.index(m["rarity"]) if m["rarity"] in RARITY_ORDER else 0, -m["copies"], m["id"]))
    return rest


def ally_line(lang: str, n: int, total: int, fnum) -> str:
    """The short popup suffix (Telegram popups hold 200 characters)."""
    return f" · 🤝{fnum(n, lang)} +{fnum(total, lang)}"


# ---- pure helpers: captains (tests call these) -------------------------------------------------------------------------------------
def is_captain_floor(floor) -> bool:
    return int(floor) >= CAPTAIN_EVERY and int(floor) % CAPTAIN_EVERY == 0


def captain_for(floor, known=None):
    """(blade id, fa, en) of the captain of this floor, or None. `known` = the blade ids the game really has (a missing one is skipped)."""
    pool = [c for c in CAPTAINS if known is None or c[0] in known]
    if not pool or not is_captain_floor(floor):
        return None
    return pool[(int(floor) // CAPTAIN_EVERY - 1) % len(pool)]


def captain_boost(floor) -> dict:
    """Damage and HP multipliers of the captain's mirror: stronger every captain floor."""
    rank = max(1, int(floor) // CAPTAIN_EVERY)
    return {"dmg": min(1.8, 1.05 + 0.03 * (rank - 1)), "hp": min(3.0, 1.30 + 0.10 * (rank - 1))}


def captain_points(floor, base: int = CAPTAIN_PTS_BASE, step: int = CAPTAIN_PTS_STEP, cap: int = CAPTAIN_PTS_CAP) -> int:
    rank = max(1, int(floor) // CAPTAIN_EVERY)
    return int(min(cap, base + step * (rank - 1)))


def captain_lines(lang: str, c: dict, iname=None, fnum=None) -> str:
    """The lines under the tower result card of a won captain floor."""
    fa = lang == "fa"
    name = c["fa"] if fa else c["en"]
    num = (lambda v: fnum(v, lang)) if fnum else str
    out = [f"🎖 <b>آزمون کاپیتان {name} گذرانده شد!</b>" if fa else f"🎖 <b>Captain {name} defeated!</b>"]
    if c.get("pts"):
        out.append(f"🏅 +{num(c['pts'])} امتیاز فصل" if fa else f"🏅 +{num(c['pts'])} season points")
    else:
        out.append("این طبقه را در این فصل قبلاً گذرانده‌ای؛ امتیاز فصل فقط بار اول." if fa
                   else "You cleared this floor earlier this season; season points only pay the first time.")
    if c.get("item") and iname:
        out.append(f"🎁 {iname(c['item'], lang)}")
    return "\n".join(out)


def captain_header(lang: str, c: tuple, floor) -> str:
    return (f"🎖 <b>آزمون کاپیتان</b> — {c[1]} · طبقه {floor}\n" if lang == "fa"
            else f"🎖 <b>Captain Trial</b> — {c[2]} · floor {floor}\n")


# ---- hooks ----------------------------------------------------------------------------------------------------------------------------
def _rebind(orig, new):
    """Handlers did `from x import f` at import time: point every module's copy at the new function."""
    for mod in list(sys.modules.values()):
        try:
            d = mod.__dict__
        except Exception:
            continue
        for key, val in list(d.items()):
            if val is orig:
                d[key] = new


# ---- 1. NPC teammates ----------------------------------------------------------------------------------------------------------------
async def _roster(uid: int, ch: dict) -> list:
    from data_chars import CHAR_BY_ID
    from database import col
    from service_economy import gacha_doc
    g = await gacha_doc(uid)
    rows = await col("dispatches").find({"user_id": uid, "active": True}, {"cid": 1}).to_list(20)
    return pick_roster(ch.get("party") or [], g.get("chars") or {}, [d.get("cid") for d in rows], CHAR_BY_ID)


async def _ally_strike(uid: int, sid: str, data: dict) -> dict:
    """After the player's own hit landed: the NPCs strike too. Returns data (data["doc"] is replaced by the fresh boss document)."""
    import service_world as SW
    from database import col, game_settings
    from pymongo import ReturnDocument
    from service_player import get_char
    st = await game_settings()
    if not int(st.get("ally_on", 1)):
        return data
    doc = data.get("doc") or {}
    if int(doc.get("hp", 0)) <= 1:
        return data
    now = time.time()
    others = recent_others(doc.get("rp"), uid, now)
    ch = await get_char(uid)
    if not ch:
        return data
    roster = await _roster(uid, ch)
    n = ally_slots(others, len(roster), int(st.get("ally_below", ALLY_BELOW)), int(st.get("ally_max", ALLY_MAX)))
    team = roster[:n]
    from service_mmorpg_evolution import party_composition
    composition = party_composition(team)
    if n <= 0:
        return data
    hits = fit_to_hp(ally_hits(team, int(data.get("dmg", 0)), float(st.get("ally_k", 1.0)) * composition["synergy"]), int(doc["hp"]))
    total = sum(d for _, d in hits)
    if total <= 0:
        return data
    credit = int(total * float(st.get("ally_contrib", ALLY_CONTRIB)))
    new = await col("boss_sessions").find_one_and_update(
        {"_id": sid, "active": True, "hp": {"$gt": total}},   # the guard keeps at least 1 HP: a real player always lands the kill
        {"$inc": {"hp": -total, f"contrib.{uid}": credit}}, return_document=ReturnDocument.AFTER)
    if not new:   # someone else's blow moved the HP in between: no NPC strike this time
        return data
    if SW.phase(new) > SW.phase(doc):
        data["phase_up"] = SW.phase(new)
    data["doc"] = new
    mend = heal_share(team)
    if mend > 0:
        v = (new.get("rp") or {}).get(str(uid)) or {}
        mx, hp = int(v.get("mx", 0) or 0), int(v.get("hp", 0) or 0)
        if mx > 0 and 0 < hp < mx and float(v.get("dn", 0) or 0) <= now:
            up = min(mx, hp + int(mx * mend))
            r = await col("boss_sessions").update_one({"_id": sid, f"rp.{uid}.hp": hp}, {"$set": {f"rp.{uid}.hp": up}})
            if getattr(r, "modified_count", 0):
                new["rp"][str(uid)]["hp"] = up
    _ALLY.set({"n": len(hits), "total": total})
    return data


def _install_allies():
    import service_world as SW
    orig = SW.boss_hit

    async def boss_hit(uid, sid):
        _ALLY.set(None)
        status, data = await orig(uid, sid)
        if status == "hit" and isinstance(data, dict):
            try:
                data = await _ally_strike(uid, sid, data)
            except Exception:
                log.exception("dec26d: NPC teammates failed; the player's own hit counts as before")
        return status, data

    boss_hit.__wrapped__ = orig
    _rebind(orig, boss_hit)
    SW.boss_hit = boss_hit


def _wrap_cb(fn):
    async def boss_hit_cb(ctx, arg):
        out = await fn(ctx, arg)
        try:
            note = _ALLY.get()
            if note and out is not None and getattr(out, "alert", None) is not None:
                from i18n import fnum
                line = ally_line(ctx.lang, note["n"], note["total"], fnum)
                out.alert = (str(out.alert)[:max(0, 200 - len(line))] + line)[:200]
        except Exception:
            log.exception("dec26d: ally popup suffix failed; the plain popup stays")
        return out
    boss_hit_cb.__wrapped__ = fn
    boss_hit_cb.__dec26d__ = True
    return boss_hit_cb


# ---- 2. Captain trials ----------------------------------------------------------------------------------------------------------------
async def _build_captain(uid: int, lang: str, ch: dict, floor: int):
    """An AI mirror of the player's build wielding the captain's blade; (fighter, captain tuple) or None."""
    import data_zanpakuto as Z
    import service_combat as SC
    from dec12_patch import scale_hp
    from service_bleach_systems import neutral_char
    cap = captain_for(floor, known=Z.BLADE_STAGES)
    if not cap:
        return None
    bid = cap[0]
    c2 = dict(neutral_char(ch))
    zs = dict(c2.get("zanpakuto") or {})
    zs.update(blade_id=bid, shikai=True, bankai=bool(Z.BLADE_STAGES[bid].get("bankai")),
              owned=sorted(set(zs.get("owned") or []) | {bid}))
    c2["zanpakuto"] = zs
    bond = dict(c2.get("bond") or {})
    bond[bid] = max(int(bond.get(bid, 0) or 0), CAPTAIN_BOND)
    c2["bond"] = bond
    foe = await SC.build_player(c2, name="🎖 " + (cap[1] if lang == "fa" else cap[2]))
    foe["ai"], foe["wild"], foe["foe"] = True, False, "boss"
    boost = captain_boost(floor)
    foe["mods"]["dmg"] = float(foe["mods"].get("dmg", 1.0)) * boost["dmg"]
    scale_hp(foe, boost["hp"])
    return foe, cap


def _install_state():
    import engine as E
    orig = E.new_state

    def new_state(a, b, *args, **kw):
        ctx = _CAPT.get()
        if ctx and ctx.get("foe") is not None and not kw.get("pvp"):
            b, ctx["foe"] = ctx["foe"], None   # the plain Warden of the floor is replaced by the captain, once
        return orig(a, b, *args, **kw)

    new_state.__wrapped__ = orig
    E.new_state = new_state


def _install_start():
    import service_combat as SC
    from database import game_settings
    from service_player import get_char
    orig = SC.pve_start
    sig = inspect.signature(orig)

    async def pve_start(uid, lang, *a, **kw):
        try:
            bound = sig.bind(uid, lang, *a, **kw)
        except TypeError:
            return await orig(uid, lang, *a, **kw)
        d = bound.arguments.get("dungeon")
        if not d or not d.get("tower"):
            return await orig(uid, lang, *a, **kw)
        d = {k: v for k, v in d.items() if k != "cap"}   # the marker belongs to one floor: never carried to the next
        floor = int(d.get("stage", 0) or 0)
        token = None
        try:
            st = await game_settings()
            if int(st.get("captain_on", 1)) and is_captain_floor(floor):
                built = await _build_captain(uid, lang, await get_char(uid), floor)
                if built:
                    foe, cap = built
                    d["cap"] = cap[0]
                    token = _CAPT.set({"foe": foe})
        except Exception:
            log.exception("dec26d: the captain could not be built; the normal Warden fights")
            d.pop("cap", None)
        bound.arguments["dungeon"] = d
        try:
            return await orig(*bound.args, **bound.kwargs)
        finally:
            if token is not None:
                _CAPT.reset(token)

    pve_start.__wrapped__ = orig
    _rebind(orig, pve_start)
    SC.pve_start = pve_start


async def _pay_captain(doc: dict, out: dict) -> dict:
    from database import game_settings
    from service_economy import inv_add, roll_drop
    from service_player import get_char
    from service_worldcore import season_add
    st = await game_settings()
    uid, d = doc["user_id"], doc["dungeon"]
    floor = int(d["stage"])
    cap = next((c for c in CAPTAINS if c[0] == d["cap"]), ("", "?", "?"))
    res = {"floor": floor, "fa": cap[1], "en": cap[2], "pts": 0, "item": None}
    if (out.get("tower") or {}).get("record"):   # the first clear of this floor in this tower season
        pts = captain_points(floor, int(st.get("captain_pts", CAPTAIN_PTS_BASE)))
        ch = await get_char(uid)
        await season_add(uid, pts, (ch or {}).get("name", "?"))
        res["pts"] = pts
        iid = await roll_drop(uid, source_mult=1.5, floor_idx=min(4, 1 + floor // 40))
        if iid and await inv_add(uid, iid, 1, force=True):
            res["item"] = iid
    return res


def _install_settle():
    import service_combat as SC
    orig = SC.pve_settle

    async def pve_settle(doc):
        out = await orig(doc)
        d = (doc or {}).get("dungeon") or {}
        if not out or not d.get("tower") or not d.get("cap") or not out.get("win"):
            return out
        try:
            out["captain"] = await _pay_captain(doc, out)
        except Exception:
            log.exception("dec26d: the captain bonus failed; the normal floor reward was already paid")
        return out

    pve_settle.__wrapped__ = orig
    _rebind(orig, pve_settle)
    SC.pve_settle = pve_settle


def _wrap_panel(orig):
    async def battle_panel(ctx, doc, events=None):
        out = await orig(ctx, doc, events)
        try:
            d = (doc or {}).get("dungeon") or {}
            cap = next((c for c in CAPTAINS if c[0] == d.get("cap")), None) if d.get("tower") else None
            if cap and out is not None and getattr(out, "text", None) is not None and not (doc.get("state") or {}).get("done"):
                out.text = captain_header(ctx.lang, cap, int(d.get("stage", 0))) + out.text
        except Exception:
            log.exception("dec26d: captain header failed")
        return out
    battle_panel.__wrapped__ = orig
    return battle_panel


def _wrap_result(orig):
    async def _pve_result(ctx, doc, ev, o):
        out = await orig(ctx, doc, ev, o)
        try:
            c = (o or {}).get("captain")
            if c and out is not None and getattr(out, "text", None) is not None:
                from data_items import iname
                from i18n import fnum
                out.text = out.text + "\n\n" + captain_lines(ctx.lang, c, iname, fnum)
        except Exception:
            log.exception("dec26d: captain result lines failed")
        return out
    _pve_result.__wrapped__ = orig
    return _pve_result


async def _late_install():
    try:
        for _ in range(240):
            if all(m in sys.modules for m in ("handlers_combat", "scheduler")):
                break
            await asyncio.sleep(0.5)
        await asyncio.sleep(1.5)
        import handlers_combat as HC
        import ui
        orig_panel, orig_result = HC.battle_panel, HC._pve_result
        new_panel, new_result = _wrap_panel(orig_panel), _wrap_result(orig_result)
        _rebind(orig_panel, new_panel)
        _rebind(orig_result, new_result)
        HC.battle_panel, HC._pve_result = new_panel, new_result
        cur = ui.REGISTRY.get("bh")
        if cur is not None and not getattr(cur, "__dec26d__", False):
            ui.REGISTRY["bh"] = _wrap_cb(cur)
        log.info("dec26d: panels installed")
    except Exception:
        log.exception("dec26d: panels failed; only the fights themselves changed")


def install() -> bool:
    global _installed
    if _installed:
        return False
    ok = False
    for name, fn in (("ally strike", _install_allies), ("captain state hook", _install_state),
                     ("captain start", _install_start), ("captain settle", _install_settle)):
        try:
            fn()
            ok = True
            log.info("dec26d: %s installed", name)
        except Exception:
            log.exception("dec26d: %s failed; that part is off", name)
    p2 = sys.modules.get("dec26_pack2")   # batch 2's daily modifier / element / phases skip a captain floor
    if p2 is not None and "cap" not in tuple(getattr(p2, "SKIP_KEYS", ())):
        p2.SKIP_KEYS = tuple(p2.SKIP_KEYS) + ("cap",)
    try:
        asyncio.get_running_loop().create_task(_late_install())
    except RuntimeError:
        log.warning("dec26d: no running loop; panels not installed")
    _installed = True
    return ok
