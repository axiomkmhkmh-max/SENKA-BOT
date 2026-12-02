"""Abyss Raid (رید ورطه) and Hadō Awakening (بیداری هادو) screens + announcements. Rules: data_abyss.py; database: service_abyss.py.
Panel code «abr». Button args: new:<tier>:<solo|open> · join:<id> · hit · had · awk · st:<n> · off:<n> · items."""
import logging
import time

from data_abyss import (AWAKEN, BIG_DROPS, ESSENCE_NAME, ESSENCE_RANGE, GRAND, GRAND_CHANCE, HADO, PHASE_NOTE, RB_MAX_PARTY, STRIKE, TIERS, charges, phase)
from fmt import nm
from i18n import bar, esc, fnum
from service_abyss import act, create, join, known_had, my_raid, open_raids, quest_offer, quest_start, quest_view
from ui import Out, action, head, nav

log = logging.getLogger("senka.abyss")


def _T(L, fa, en):
    return fa if L == "fa" else en


def _tn(t: int, L: str) -> str:
    x = TIERS[t]
    return f"{x['icon']} {x['fa'] if L == 'fa' else x['en']}"


def _left(sec: float, L: str) -> str:
    sec = max(0, int(sec))
    h, m = sec // 3600, (sec % 3600) // 60
    if h >= 24:
        return _T(L, f"{fnum(h // 24, L)} روز و {fnum(h % 24, L)} ساعت", f"{h // 24}d {h % 24}h")
    return (_T(L, f"{fnum(h, L)} ساعت و ", f"{h}h ") if h else "") + _T(L, f"{fnum(m, L)} دقیقه", f"{m}m")


def _wait(sec: int, L: str) -> str:
    return _T(L, f"{fnum(max(1, int(sec)) // 60 + 1, L)} دقیقه", f"{max(1, int(sec)) // 60 + 1} min")


def _short(n: int) -> str:
    n = int(n)
    return f"{n / 1e6:.2f}M" if n >= 1_000_000 else (f"{n / 1e3:.0f}K" if n >= 1000 else str(n))


def _stage_text(n: int, q: dict, L: str) -> str:
    s = int(q.get("s", 0))
    a = AWAKEN[n]
    it1, it2 = a["items"]
    name = a["fa"] if L == "fa" else a["en"]
    if s == 1:
        return _T(L, f"① آیتم {nm(it1, L)} را از رید (حداقل {TIERS[a['tier'][0]]['fa']}) بگیر و تقدیم کن.",
                  f"① Find {nm(it1, L)} in a raid (tier {a['tier'][0]}+) and offer it.")
    if s == 2:
        return _T(L, f"② آیتم {nm(it2, L)} را از رید (حداقل {TIERS[a['tier'][1]]['fa']}) بگیر و تقدیم کن.",
                  f"② Find {nm(it2, L)} in a raid (tier {a['tier'][1]}+) and offer it.")
    if s == 3:
        d = int(q.get("d", 0))
        return _T(L, f"③ با هادوی {name} در رید {_short(a['dmg'])} آسیب بزن: {bar(min(d, a['dmg']), a['dmg'], 10)} {_short(d)}/{_short(a['dmg'])}",
                  f"③ Deal {_short(a['dmg'])} damage with {name} in raids: {bar(min(d, a['dmg']), a['dmg'], 10)} {_short(d)}/{_short(a['dmg'])}")
    return ""


def _row_text(r: dict, L: str) -> str:
    st = ESSENCE_NAME[r["stat"]][0 if L == "fa" else 1]
    s = _T(L, f"+{fnum(r['xp'], L)} تجربه · +{fnum(r['coins'], L)} 🪙 · ✨ +{fnum(r['pts'], L)} {st}" + (" (جکپات!)" if r.get("grand") else ""),
           f"+{fnum(r['xp'], L)} XP · +{fnum(r['coins'], L)} 🪙 · ✨ +{r['pts']} {st}" + (" (JACKPOT!)" if r.get("grand") else ""))
    for it in r.get("items") or []:
        s += "\n🎁 " + nm(it, L)
    if r.get("quest"):
        s += "\n🗝 " + nm(r["quest"], L) + _T(L, " (آیتم کوئست بیداری)", " (Awakening quest item)")
    return s


# ---- main panel ---------------------------------------------------------------------------------------------------------------
@action("abr")
async def abyss_panel(ctx, arg):
    L = ctx.lang
    parts = (arg or "").split(":")
    cmd = parts[0]
    note = ""
    if cmd == "new" and len(parts) == 3:
        res, doc = await create(ctx.uid, int(parts[1]) if parts[1].isdigit() else 0, parts[2] == "open")
        if res != "ok":
            return Out(alert=_T(L, {"off": "رید فعلاً خاموش است.", "tier": "این رید وجود ندارد.", "nochar": "اول کاراکتر بساز.", "busy": "تو الان در یک رید هستی.",
                                    "daily": "امروز سهمیه‌ی باز کردن رید تمام شد؛ فردا دوباره.", "level": "لولت برای این رید کافی نیست."}.get(res, "نشد."),
                              {"off": "Raids are off.", "tier": "No such raid.", "nochar": "Create a character first.", "busy": "You are already in a raid.",
                               "daily": "Daily raid openings used up; come back tomorrow.", "level": "Your level is too low for this raid."}.get(res, "Failed.")))
        note = _T(L, "🕳️ رید باز شد! ضربه‌ها را بزن.", "🕳️ Raid opened! Start striking.")
    elif cmd == "join" and len(parts) == 2:
        res, doc = await join(ctx.uid, parts[1])
        if res != "ok":
            return Out(alert=_T(L, {"gone": "این رید دیگر نیست.", "full": "ظرفیت رید پر است.", "level": "لولت کافی نیست.", "busy": "تو الان در یک رید هستی.",
                                    "nochar": "اول کاراکتر بساز.", "off": "رید خاموش است."}.get(res, "نشد."),
                              {"gone": "That raid is gone.", "full": "The raid is full.", "level": "Level too low.", "busy": "You are already in a raid.",
                               "nochar": "Create a character first.", "off": "Raids are off."}.get(res, "Failed.")))
        note = _T(L, "✅ به رید پیوستی!", "✅ You joined the raid!")
    elif cmd in ("hit", "had"):
        res, doc, info = await act(ctx.uid, cmd)
        if res == "none":
            return await _home(ctx, "")
        if res == "cd":
            return Out(alert=_T(L, f"شارژ نداری؛ بعدی {_wait(info.get('wait', 60), L)} دیگر.", f"No charge; the next one in {_wait(info.get('wait', 60), L)}."))
        if res == "rage":
            return Out(alert=_T(L, "😈 ماسک هالو کنترل را گرفت و ضربه از دست رفت!", "😈 The Hollow mask took over; the strike was lost!"))
        if res == "norace":
            return Out(alert=_T(L, "هادو فقط برای شینیگامی و ویزورد است.", "Hadō is for Shinigami and Visored only."))
        if res == "noskill":
            return Out(alert=_T(L, "هیچ هادویی یاد نگرفته‌ای.", "You know no Hadō yet."))
        if res == "gone":
            return await _home(ctx, "")
        if cmd == "had":
            sp = _T(L, f"هادوی {fnum(info['n'], L)}", f"Hadō {info['n']}") + (" ✦" if info["n"] in (getattr(ctx, "_aw", None) or []) else "")
            note = _T(L, f"🔮 {sp}: {fnum(info['dmg'], L)} آسیب!", f"🔮 {sp}: {fnum(info['dmg'], L)} damage!")
        else:
            note = _T(L, f"⚔️ ضربه: {fnum(info['dmg'], L)} آسیب!", f"⚔️ Strike: {fnum(info['dmg'], L)} damage!")
        if info.get("awakened"):
            note += "\n" + _T(L, "🌟 <b>هادویت بیدار شد!</b> از حالا همه‌جا قوی‌تر می‌زند.", "🌟 <b>Your Hadō has awakened!</b> It hits harder everywhere now.")
        if res == "dead":
            return Out(_dead_text(ctx, doc, info.get("settled") or [], L, note), [[(_T(L, "🕳️ رید جدید", "🕳️ New raid"), "abr", "")], nav(ctx, ("adv", ""))])
        return await _home(ctx, note)
    elif cmd == "awk":
        return await _awaken(ctx, "")
    elif cmd == "st" and len(parts) == 2 and parts[1].isdigit():
        r = await quest_start(ctx.uid, int(parts[1]))
        msg = {"ok": "", "none": "کاراکتر نداری.", "race": "فقط شینیگامی/ویزورد.", "unknown": "این هادو کوئست ندارد.", "known": "اول این هادو را یاد بگیر.",
               "done": "قبلاً بیدار شده.", "started": "کوئست قبلاً شروع شده."}[r]
        return await _awaken(ctx, msg or _T(L, "📜 کوئست شروع شد!", "📜 Quest started!"))
    elif cmd == "off" and len(parts) == 2 and parts[1].isdigit():
        r, s = await quest_offer(ctx.uid, int(parts[1]))
        msg = {"ok": _T(L, "✅ آیتم تقدیم شد؛ مرحله‌ی بعد باز شد!", "✅ Offered; the next step is open!"),
               "noitem": _T(L, "آیتم این مرحله را نداری. از رید بگیرش.", "You do not hold this step's item. Find it in a raid."),
               "none": _T(L, "کوئست را شروع نکرده‌ای.", "Quest not started."), "nostep": _T(L, "این مرحله آیتم نمی‌خواهد.", "This step needs no item.")}[r]
        return await _awaken(ctx, msg)
    elif cmd == "items":
        return await _items(ctx)
    return await _home(ctx, note)


async def _home(ctx, note: str):
    L = ctx.lang
    doc = await my_raid(ctx.uid)
    if doc:
        return _raid_screen(ctx, doc, note)
    lines = [head(ctx, "ttl_abr")]
    if note:
        lines += [note, ""]
    lines.append(_T(L, "غول‌های عظیم از ورطه آمده‌اند؛ تنها یا گروهی بزن. هر نفر شارژ ضربه دارد و در پایان همه بر اساس سهم آسیب جایزه می‌گیرند: "
                       "<b>اِسِنس‌های دائمی (هادو/هوهو/هاکودا)</b>، آیتم‌های بسیار کمیاب و آیتم‌های کوئست بیداری هادو.",
                    "Colossal horrors crawl out of the Abyss; strike alone or together. Everyone has strike charges and is paid by damage share: "
                    "<b>permanent Essences (Hadō/Hohō/Hakuda)</b>, very rare items and the Hadō Awakening quest items."))
    rows = []
    for t, x in TIERS.items():
        lines.append(f"\n{_tn(t, L)} — {_short(x['hp'])} HP · " + _T(L, f"از لول {fnum(x['min_level'], L)}", f"from level {x['min_level']}"))
        lines.append("<i>" + (x["line_fa"] if L == "fa" else x["line_en"]) + "</i>")
        rows.append([(_T(L, f"{x['icon']} تنها", f"{x['icon']} Solo") + f" {t}", "abr", f"new:{t}:solo"),
                     (_T(L, f"{x['icon']} گروهی", f"{x['icon']} Party") + f" {t}", "abr", f"new:{t}:open")])
    ors = await open_raids()
    if ors:
        lines += ["", _T(L, "👥 رید‌های باز برای پیوستن:", "👥 Open raids to join:")]
        for d in ors:
            nmap = d.get("names") or {}
            lines.append(f"{_tn(d['tier'], L)} · {esc(nmap.get(str(d['owner']), '?'))} · 👥 {len(d.get('mem') or {})}/{RB_MAX_PARTY} · "
                         f"{_short(d['hp'])}/{_short(d['max_hp'])} · ⏳ {_left(d['end_at'] - time.time(), L)}")
            rows.append([(_T(L, "➕ پیوستن", "➕ Join") + f" {d['tier']} · {esc(nmap.get(str(d['owner']), '?'))[:14]}", "abr", f"join:{d['_id']}")])
    rows.append([(_T(L, "🌟 بیداری هادو", "🌟 Hadō Awakening"), "abr", "awk"), (_T(L, "🎁 جایزه‌ها", "🎁 Rewards"), "abr", "items")])
    rows.append(nav(ctx, ("adv", "")))
    return Out("\n".join(lines), rows)


def _raid_screen(ctx, doc: dict, note: str = ""):
    L = ctx.lang
    now = time.time()
    mem = (doc.get("mem") or {}).get(str(ctx.uid)) or {}
    sh, sw = charges(mem, now, "strike")
    hh, hw = charges(mem, now, "hado")
    frac = max(0.0, doc["hp"]) / max(1, doc["max_hp"])
    ph = phase(frac)
    nmap = doc.get("names") or {}
    hits = sorted(((int(u), int(v)) for u, v in (doc.get("hits") or {}).items()), key=lambda kv: -kv[1])
    lines = [head(ctx, "ttl_abr")]
    if note:
        lines += [note, ""]
    lines += [f"<b>{_tn(doc['tier'], L)}</b> · " + _T(L, "مرحله", "phase") + f" {fnum(ph, L)}/۳" if L == "fa" else f"<b>{_tn(doc['tier'], L)}</b> · phase {ph}/3",
              f"❤️ {bar(int(max(0, doc['hp'])), doc['max_hp'], 14)} {_short(max(0, doc['hp']))}/{_short(doc['max_hp'])} ({fnum(int(frac * 100), L)}٪)" if L == "fa"
              else f"❤️ {bar(int(max(0, doc['hp'])), doc['max_hp'], 14)} {_short(max(0, doc['hp']))}/{_short(doc['max_hp'])} ({int(frac * 100)}%)",
              _T(L, f"⏳ {_left(doc['end_at'] - now, L)} مانده · 👥 {fnum(len(doc.get('mem') or {}), L)} نفر", f"⏳ {_left(doc['end_at'] - now, L)} left · 👥 {len(doc.get('mem') or {})} fighters")]
    if ph > 1:
        lines.append(PHASE_NOTE[ph][0 if L == "fa" else 1])
    lines += ["", _T(L, f"⚔️ شارژ ضربه: {fnum(sh, L)}/{fnum(STRIKE['cap'], L)}" + (f" (بعدی {_wait(sw, L)})" if sw else ""),
                      f"⚔️ Strike charges: {sh}/{STRIKE['cap']}" + (f" (next in {_wait(sw, L)})" if sw else "")),
              _T(L, f"🔮 شارژ هادو: {fnum(hh, L)}/{fnum(HADO['cap'], L)}" + (f" (بعدی {_wait(hw, L)})" if hw else ""),
                 f"🔮 Hadō charges: {hh}/{HADO['cap']}" + (f" (next in {_wait(hw, L)})" if hw else ""))]
    if hits:
        lines += ["", _T(L, "🏅 بیشترین آسیب:", "🏅 Top damage:")]
        for i, (u, d) in enumerate(hits[:5]):
            you = " ← " + _T(L, "تو", "you") if u == ctx.uid else ""
            lines.append(f"{['🥇', '🥈', '🥉', '4.', '5.'][i]} {esc(nmap.get(str(u), '?'))} — {_short(d)}{you}")
        mine = dict(hits).get(ctx.uid, 0)
        if mine and ctx.uid not in [u for u, _ in hits[:5]]:
            lines.append(_T(L, f"تو: {_short(mine)}", f"You: {_short(mine)}"))
    rows = [[(_T(L, "⚔️ ضربه", "⚔️ Strike"), "abr", "hit"), (_T(L, "🔮 هادو", "🔮 Hadō"), "abr", "had")],
            [(_T(L, "🔄 بروزرسانی", "🔄 Refresh"), "abr", ""), (_T(L, "🌟 بیداری هادو", "🌟 Awakening"), "abr", "awk")], nav(ctx, ("adv", ""))]
    return Out("\n".join(lines), rows)


def _dead_text(ctx, doc: dict, rows: list, L: str, note: str) -> str:
    mine = next((r for r in rows if r["uid"] == ctx.uid), None)
    lines = [head(ctx, "ttl_abr"), note, "", _T(L, f"🏆 <b>{_tn(doc['tier'], L)} شکست خورد!</b>", f"🏆 <b>{_tn(doc['tier'], L)} has fallen!</b>"),
             _T(L, f"👥 {fnum(len(rows), L)} نفر جایزه گرفتند.", f"👥 {len(rows)} fighters were rewarded.")]
    if mine:
        lines += ["", _T(L, "🎁 جایزه‌ی تو:", "🎁 Your reward:"), _row_text(mine, L)]
    return "\n".join(lines)


# ---- awakening + rewards pages -----------------------------------------------------------------------------------------------------------
async def _awaken(ctx, note: str):
    L = ctx.lang
    v = await quest_view(ctx.uid)
    lines = [head(ctx, "ttl_abr"), _T(L, "🌟 <b>بیداری هادو</b>", "🌟 <b>Hadō Awakening</b>")]
    if note:
        lines += [note]
    lines += ["", _T(L, "هادوی ۹۰ / ۹۶ / ۹۹ را بیدار کن: ① آیتم اول از رید ② آیتم دوم (کمیاب‌تر، از رید سخت‌تر) ③ آسیب سنگین با همان هادو داخل رید. "
                       "هادوی بیدار همه‌جا (دوئل، دانجن، رید) قوی‌تر می‌زند و با ✦ نشان داده می‌شود.",
                    "Awaken Hadō 90 / 96 / 99: ① the first item from a raid ② the second, rarer item from a harder raid ③ heavy damage with that Hadō inside raids. "
                    "An awakened Hadō hits harder everywhere (duels, dungeons, raids) and shows a ✦.")]
    rows = []
    if not v or not v["eligible"]:
        lines.append(_T(L, "⚠️ فقط شینیگامی و ویزورد هادو دارند.", "⚠️ Only Shinigami and Visored have Hadō."))
    else:
        for n, a in sorted(AWAKEN.items()):
            name = a["fa"] if L == "fa" else a["en"]
            lines.append(f"\n<b>{_T(L, 'هادوی', 'Hadō')} {fnum(n, L)} — {name}</b> (×{a['mult']:g})")
            if n in v["awakened"]:
                lines.append(_T(L, "🌟 بیدار شده!", "🌟 Awakened!"))
            elif n not in v["known"]:
                lines.append(_T(L, "🔒 این هادو را هنوز یاد نگرفته‌ای.", "🔒 You have not learned this Hadō yet."))
            elif str(n) not in v["awk"]:
                lines.append(_T(L, "کوئست را شروع کن.", "Start the quest."))
                rows.append([(_T(L, f"📜 شروع کوئست {n}", f"📜 Start quest {n}"), "abr", f"st:{n}")])
            else:
                q = v["awk"][str(n)]
                lines.append(_stage_text(n, q, L))
                if int(q.get("s", 0)) in (1, 2):
                    rows.append([(_T(L, f"🎁 تقدیم آیتم مرحله {int(q['s'])} ({n})", f"🎁 Offer step {int(q['s'])} item ({n})"), "abr", f"off:{n}")])
    rows.append(nav(ctx, ("abr", "")))
    return Out("\n".join(lines), rows)


async def _items(ctx):
    L = ctx.lang
    lines = [head(ctx, "ttl_abr"), _T(L, "🎁 <b>جایزه‌های رید</b>", "🎁 <b>Raid rewards</b>")]
    for t, x in TIERS.items():
        lo, hi = ESSENCE_RANGE[t]
        lines.append(f"\n{_tn(t, L)}")
        lines.append(_T(L, f"✨ اِسِنس تضمینی: +{fnum(lo, L)} تا +{fnum(hi, L)} هادو/هوهو/هاکودا برای همه‌ی شرکت‌کنندگان",
                        f"✨ Guaranteed Essence: +{lo} to +{hi} Hadō/Hohō/Hakuda for every fighter"))
        lines.append(_T(L, f"💎 جکپات {fnum(int(GRAND_CHANCE[t] * 100), L)}٪: +{GRAND['kido']} هادو، +{GRAND['hoho']} هوهو یا +{GRAND['hakuda']} هاکودا",
                        f"💎 {int(GRAND_CHANCE[t] * 100)}% jackpot: +{GRAND['kido']} Hadō, +{GRAND['hoho']} Hohō or +{GRAND['hakuda']} Hakuda"))
        for iid, p in BIG_DROPS.get(t, []):
            from data_items import ALL
            lines.append(f"🎁 {nm(iid, L)} — " + _T(L, f"لول {fnum(ALL[iid]['level_req'], L)}", f"level {ALL[iid]['level_req']}"))
    return Out("\n".join(lines), [nav(ctx, ("abr", ""))])


# ---- announcements (called by the scheduler) ----------------------------------------------------------------------------------------------------
async def announce_abyss(bot, doc: dict, dead: bool):
    from handlers_world import _send_groups, _user_lang
    from service_pace import bulk_slot
    rows = doc.get("rows") or []
    if dead:
        top = rows[0]["name"] if rows else "?"

        def fn(L):
            return _T(L, f"🕳️ <b>{_tn(doc['tier'], L)} شکست خورد!</b>\n🏅 بیشترین آسیب: {esc(top)}\n👥 {fnum(len(rows), L)} نفر جایزه گرفتند.",
                      f"🕳️ <b>{_tn(doc['tier'], L)} has fallen!</b>\n🏅 Top damage: {esc(top)}\n👥 {len(rows)} fighters were rewarded.")
        try:
            await _send_groups(bot, fn)
        except Exception:
            log.exception("abyss group announce failed")
    sent = 0
    for u in {int(k) for k in (doc.get("mem") or {})}:
        try:
            tl = await _user_lang(u)
            r = next((x for x in rows if x["uid"] == u), None)
            if dead and r:
                txt = _T(tl, f"🏆 <b>{_tn(doc['tier'], tl)} شکست خورد!</b>\n", f"🏆 <b>{_tn(doc['tier'], tl)} has fallen!</b>\n") + _row_text(r, tl)
            elif dead:
                txt = _T(tl, f"🏆 {_tn(doc['tier'], tl)} شکست خورد (سهم آسیب تو برای جایزه کافی نبود).", f"🏆 {_tn(doc['tier'], tl)} has fallen (your share was too small for a prize).")
            else:
                txt = _T(tl, f"⌛ رید {_tn(doc['tier'], tl)} بدون شکست غول تمام شد.", f"⌛ The {_tn(doc['tier'], tl)} raid ended; the boss survived.")
            await bot.send_message(u, txt)
            sent += 1
        except Exception:
            pass
        await bulk_slot()
