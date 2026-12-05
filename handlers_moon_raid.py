"""Moon Raid (رید ماه شکسته) screens + announcements. Rules: data_moon_raid.py; database: service_moon_raid.py.
Panel code «mnr». Button args: new · join:<id> · hit · spc · rly · shop:<page> · buy:<item> · ttl · tt:<key> · info."""
import logging
import time

import data_moon_raid as M
from fmt import nm
from i18n import bar, esc, fnum
from service_moon_raid import act, buy, coins_of, create, join, live_rallies, my_raid, open_raids, set_title, shop_state
from ui import Out, action, head, nav

log = logging.getLogger("senka.moon")
PAGE = 7


def _T(L, fa, en):
    return fa if L == "fa" else en


def _name(L):
    return f"{M.RAID['icon']} {M.RAID['fa'] if L == 'fa' else M.RAID['en']}"


def _left(sec, L):
    sec = max(0, int(sec))
    h, m = sec // 3600, (sec % 3600) // 60
    if h >= 24:
        return _T(L, f"{fnum(h // 24, L)} روز و {fnum(h % 24, L)} ساعت", f"{h // 24}d {h % 24}h")
    return (_T(L, f"{fnum(h, L)} ساعت و ", f"{h}h ") if h else "") + _T(L, f"{fnum(m, L)} دقیقه", f"{m}m")


def _wait(sec, L):
    return _T(L, f"{fnum(max(1, int(sec)) // 60 + 1, L)} دقیقه", f"{max(1, int(sec)) // 60 + 1} min")


def _short(n):
    n = int(n)
    if n >= 1_000_000_000:
        return f"{n / 1e9:.2f}B"
    return f"{n / 1e6:.1f}M" if n >= 1_000_000 else (f"{n / 1e3:.0f}K" if n >= 1000 else str(n))


def _row_text(r, L):
    s = _T(L, f"+{fnum(r['xp'], L)} تجربه · +{fnum(r['coins'], L)} 🪙 · +{fnum(r['mc'], L)} 🌕 سکه‌ی ماه",
           f"+{fnum(r['xp'], L)} XP · +{fnum(r['coins'], L)} 🪙 · +{fnum(r['mc'], L)} 🌕 Moon Coins")
    for it in r.get("items") or []:
        s += "\n🎁 " + nm(it, L)
    for k in r.get("titles") or []:
        t = M.TITLES[k]
        s += "\n🏷 " + _T(L, f"لقب «{t['fa']}»", f"Title “{t['en']}”") + f" {t['icon']}"
    return s


@action("mnr")
async def moon_panel(ctx, arg):
    L = ctx.lang
    parts = (arg or "").split(":")
    cmd = parts[0]
    note = ""
    if cmd == "new":
        res, doc = await create(ctx.uid)
        if res != "ok":
            return Out(alert=_T(L, {"off": "رید ماه فعلاً خاموش است.", "nochar": "اول کاراکتر بساز.", "busy": "تو الان در یک رید هستی.",
                                    "daily": "امروز یک بار رید باز کرده‌ای؛ فردا دوباره.", "level": f"برای رید ماه لول {M.RAID['min_level']} لازم است.",
                                    "many": "الان ریدهای ماه به سقف رسیده؛ به یکی از آن‌ها بپیوند."}.get(res, "نشد."),
                          {"off": "The Moon Raid is off for now.", "nochar": "Create a character first.", "busy": "You are already in a raid.",
                           "daily": "You already opened a raid today; come back tomorrow.", "level": f"The Moon Raid needs level {M.RAID['min_level']}.",
                           "many": "The Moon Raid limit is reached right now; join one that is open."}.get(res, "Failed.")))
        note = _T(L, "🌕 رید باز شد! به دوستانت بگو بپیوندند؛ تنها نمی‌شود زدش.", "🌕 Raid opened! Tell your friends to join; it cannot be beaten alone.")
    elif cmd == "join" and len(parts) == 2:
        res, doc = await join(ctx.uid, parts[1])
        if res != "ok":
            return Out(alert=_T(L, {"gone": "این رید دیگر نیست.", "full": "ظرفیت رید پر است.", "level": "لولت کافی نیست.", "busy": "تو الان در یک رید هستی.",
                                    "nochar": "اول کاراکتر بساز.", "off": "رید خاموش است."}.get(res, "نشد."),
                          {"gone": "That raid is gone.", "full": "The raid is full.", "level": "Level too low.", "busy": "You are already in a raid.",
                           "nochar": "Create a character first.", "off": "The raid is off."}.get(res, "Failed.")))
        note = _T(L, "✅ به رید پیوستی!", "✅ You joined the raid!")
    elif cmd in ("hit", "spc", "rly"):
        res, doc, info = await act(ctx.uid, cmd)
        if res in ("none", "gone"):
            return await _home(ctx, "")
        if res == "off":
            return Out(alert=_T(L, "رید ماه فعلاً خاموش است.", "The Moon Raid is off for now."))
        if res == "cd":
            return Out(alert=_T(L, f"شارژ نداری؛ بعدی {_wait(info.get('wait', 60), L)} دیگر.", f"No charge; the next one in {_wait(info.get('wait', 60), L)}."))
        if res == "rage":
            return Out(alert=_T(L, "😈 ماسک هالو کنترل را گرفت و ضربه از دست رفت!", "😈 The Hollow mask took over; the strike was lost!"))
        if res == "capped":
            return Out(alert=_T(L, f"به سقف سهمت رسیدی ({_short(info['cap'])}). حالا فقط می‌توانی رالی بزنی و بقیه را قوی‌تر کنی.",
                                f"You reached your cap ({_short(info['cap'])}). You can still Rally to power up the others."))
        if res == "has":
            return Out(alert=_T(L, "رالی تو هنوز فعال است.", "Your Rally is still active."))
        if res == "maxed":
            return Out(alert=_T(L, "ظرفیت رالی‌های هم‌زمان پر است؛ کمی بعد دوباره.", "The Rally limit is reached; try again in a moment."))
        if res == "rally":
            note = _T(L, f"📣 رالی زدی! آسیب همه {fnum(int(M.RALLY_PER * 100), L)}٪ بیشتر می‌شود ({fnum(info['live'], L)} رالی فعال، {fnum(M.RALLY_MINUTES, L)} دقیقه).",
                      f"📣 Rally! Everyone's damage is +{int(M.RALLY_PER * 100)}% ({info['live']} live, {M.RALLY_MINUTES} min).")
        else:
            kind_t = _T(L, "✨ ویژه", "✨ Special") if cmd == "spc" else _T(L, "⚔️ ضربه", "⚔️ Strike")
            note = f"{kind_t}: {fnum(info['dmg'], L)} " + _T(L, "آسیب!", "damage!")
            if info.get("retal"):
                note += "\n" + _T(L, "🌑 نبض ماه یکی از شارژهای ذخیره‌ات را مکید.", "🌑 A Moon Pulse drained one of your stored charges.")
            if info.get("mine", 0) >= info.get("cap", 1 << 60):
                note += "\n" + _T(L, "🏁 به سقف سهمت رسیدی.", "🏁 You reached your cap.")
        if res == "dead":
            return Out(_dead_text(ctx, doc, info.get("settled") or [], L, note), [[(_T(L, "🌕 رید ماه", "🌕 Moon Raid"), "mnr", "")], nav(ctx, ("adv", ""))])
    elif cmd == "shop":
        return await _shop(ctx, int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0, "")
    elif cmd == "buy" and len(parts) == 2:
        res, left = await buy(ctx.uid, parts[1])
        msg = {"ok": _T(L, "✅ خریدی!", "✅ Bought!"), "poor": _T(L, "سکه‌ی ماه کافی نداری.", "Not enough Moon Coins."),
               "limit": _T(L, "سقف خرید هفتگی این آیتم پر شده.", "The weekly limit for this item is reached."),
               "item": _T(L, "این آیتم در فروشگاه نیست.", "Not sold here."), "none": _T(L, "کاراکتر نداری.", "No character."),
               "fail": _T(L, "نشد؛ سکه‌ات برگشت.", "Failed; your coins were returned.")}[res]
        return await _shop(ctx, _page_of(parts[1]), msg)
    elif cmd == "ttl":
        return await _titles(ctx, "")
    elif cmd == "tt":
        r = await set_title(ctx.uid, parts[1] if len(parts) > 1 else "")
        msg = {"ok": _T(L, "✅ انجام شد.", "✅ Done."), "locked": _T(L, "این لقب را هنوز نگرفته‌ای.", "You do not own this title yet."),
               "unknown": _T(L, "لقب نامعتبر.", "Unknown title."), "none": _T(L, "کاراکتر نداری.", "No character.")}[r]
        return await _titles(ctx, msg)
    elif cmd == "info":
        return await _info(ctx)
    return await _home(ctx, note)


def _page_of(item_id):
    ids = [i for i, _p, _l in M.shop_list()]
    return ids.index(item_id) // PAGE if item_id in ids else 0


async def _home(ctx, note):
    L = ctx.lang
    doc = await my_raid(ctx.uid)
    if doc:
        return _raid_screen(ctx, doc, note)
    lines = [head(ctx, "ttl_mnr")]
    if note:
        lines += [note, ""]
    lines += [f"<b>{_name(L)}</b> — {_short(M.RAID['hp'])} HP · " + _T(L, f"از لول {fnum(M.RAID['min_level'], L)}", f"from level {M.RAID['min_level']}"),
              "<i>" + (M.RAID["line_fa"] if L == "fa" else M.RAID["line_en"]) + "</i>", "",
              _T(L, f"👥 فقط گروهی: سهم هر نفر از جان غول حداکثر {fnum(int(M.CAP_SHARE * 100), L)}٪ حساب می‌شود، پس دست‌کم {fnum(M.min_party(), L)} نفر لازم است. "
                    "هر کس سه دکمه دارد: ⚔️ ضربه، ✨ ویژه و 📣 رالی (آسیب همه را بالا می‌برد). در پایان همه بر اساس سهم جایزه می‌گیرند: "
                    "<b>🌕 سکه‌ی ماه</b> برای فروشگاه، آیتم‌های اسطوره‌ای و لقب.",
                 f"👥 Party only: one fighter's damage counts for at most {int(M.CAP_SHARE * 100)}% of its HP, so it takes at least {M.min_party()} fighters. "
                 "Everyone has three buttons: ⚔️ Strike, ✨ Special and 📣 Rally (raises everyone's damage). At the end all are paid by share: "
                 "<b>🌕 Moon Coins</b> for the shop, Mythic items and titles.")]
    rows = [[(_T(L, "🌕 باز کردن رید", "🌕 Open a raid"), "mnr", "new")]]
    ors = await open_raids()
    if ors:
        lines += ["", _T(L, "👥 ریدهای باز برای پیوستن:", "👥 Open raids to join:")]
        for d in ors:
            nmap = d.get("names") or {}
            lines.append(f"{esc(nmap.get(str(d['owner']), '?'))} · 👥 {len(d.get('mem') or {})}/{M.MAX_PARTY} · {_short(d['hp'])}/{_short(d['max_hp'])} · ⏳ {_left(d['end_at'] - time.time(), L)}")
            rows.append([(_T(L, "➕ پیوستن", "➕ Join") + f" · {esc(nmap.get(str(d['owner']), '?'))[:14]}", "mnr", f"join:{d['_id']}")])
    rows.append([(_T(L, "🛒 فروشگاه سکه‌ی ماه", "🛒 Moon Coin shop"), "mnr", "shop:0"), (_T(L, "🏷 لقب‌ها", "🏷 Titles"), "mnr", "ttl")])
    rows.append([(_T(L, "🎁 جایزه‌ها", "🎁 Rewards"), "mnr", "info")])
    rows.append(nav(ctx, ("adv", "")))
    return Out("\n".join(lines), rows)


def _raid_screen(ctx, doc, note=""):
    L = ctx.lang
    now = time.time()
    mem = (doc.get("mem") or {}).get(str(ctx.uid)) or {}
    hp = max(0, int(doc["hp"]))
    frac = hp / max(1, doc["max_hp"])
    ph = M.phase(frac)
    nmap = doc.get("names") or {}
    hits = sorted(((int(u), int(v)) for u, v in (doc.get("hits") or {}).items()), key=lambda kv: -kv[1])
    cap = M.cap_for(doc["max_hp"], float(doc.get("cap_share", M.CAP_SHARE)))
    mine = dict(hits).get(ctx.uid, 0)
    live = live_rallies(doc, now)
    lines = [head(ctx, "ttl_mnr")]
    if note:
        lines += [note, ""]
    lines += [f"<b>{_name(L)}</b> · " + _T(L, f"مرحله {fnum(ph, L)}/۳", f"phase {ph}/3"),
              f"❤️ {bar(hp, doc['max_hp'], 14)} {_short(hp)}/{_short(doc['max_hp'])} ({fnum(int(frac * 100), L)}{'٪' if L == 'fa' else '%'})",
              _T(L, f"⏳ {_left(doc['end_at'] - now, L)} مانده · 👥 {fnum(len(doc.get('mem') or {}), L)} نفر", f"⏳ {_left(doc['end_at'] - now, L)} left · 👥 {len(doc.get('mem') or {})} fighters")]
    if ph > 1:
        lines.append(M.PHASE_NOTE[ph][0 if L == "fa" else 1])
    lines += ["", _T(L, f"🏁 سهم تو: {_short(mine)}/{_short(cap)}", f"🏁 Your share: {_short(mine)}/{_short(cap)}")]
    for kind, ic, fa, en in (("hit", "⚔️", "ضربه", "Strike"), ("spc", "✨", "ویژه", "Special"), ("rly", "📣", "رالی", "Rally")):
        have, wait = M.charges(mem, now, kind)
        cfg = M.KINDS[kind]
        lines.append(_T(L, f"{ic} شارژ {fa}: {fnum(have, L)}/{fnum(cfg['cap'], L)}" + (f" (بعدی {_wait(wait, L)})" if wait else ""),
                        f"{ic} {en} charges: {have}/{cfg['cap']}" + (f" (next in {_wait(wait, L)})" if wait else "")))
    lines.append(_T(L, f"📣 رالی فعال: {fnum(live, L)}/{fnum(M.RALLY_MAX, L)} (آسیب همه ×{M.rally_mult(live):g})", f"📣 Live Rallies: {live}/{M.RALLY_MAX} (everyone ×{M.rally_mult(live):g})"))
    if hits:
        lines += ["", _T(L, "🏅 بیشترین آسیب:", "🏅 Top damage:")]
        for i, (u, d) in enumerate(hits[:5]):
            you = " ← " + _T(L, "تو", "you") if u == ctx.uid else ""
            lines.append(f"{['🥇', '🥈', '🥉', '4.', '5.'][i]} {esc(nmap.get(str(u), '?'))} — {_short(d)}{you}")
    rows = [[(_T(L, "⚔️ ضربه", "⚔️ Strike"), "mnr", "hit"), (_T(L, "✨ ویژه", "✨ Special"), "mnr", "spc")],
            [(_T(L, "📣 رالی", "📣 Rally"), "mnr", "rly"), (_T(L, "🔄 بروزرسانی", "🔄 Refresh"), "mnr", "")],
            [(_T(L, "🛒 فروشگاه", "🛒 Shop"), "mnr", "shop:0"), (_T(L, "🏷 لقب‌ها", "🏷 Titles"), "mnr", "ttl")], nav(ctx, ("adv", ""))]
    return Out("\n".join(lines), rows)


def _dead_text(ctx, doc, rows, L, note):
    mine = next((r for r in rows if r["uid"] == ctx.uid), None)
    lines = [head(ctx, "ttl_mnr"), note, "", _T(L, f"🏆 <b>{_name(L)} شکست خورد!</b>", f"🏆 <b>{_name(L)} has fallen!</b>"),
             _T(L, f"👥 {fnum(len(rows), L)} نفر جایزه گرفتند.", f"👥 {len(rows)} fighters were rewarded.")]
    if mine:
        lines += ["", _T(L, "🎁 جایزه‌ی تو:", "🎁 Your reward:"), _row_text(mine, L)]
    return "\n".join(lines)


async def _shop(ctx, page, note):
    L = ctx.lang
    items = M.shop_list()
    pages = (len(items) + PAGE - 1) // PAGE
    page = max(0, min(page, pages - 1))
    bought = await shop_state(ctx.uid)
    lines = [head(ctx, "ttl_mnr"), _T(L, "🛒 <b>فروشگاه سکه‌ی ماه</b>", "🛒 <b>Moon Coin shop</b>"),
             _T(L, f"موجودی تو: <b>{fnum(await coins_of(ctx.uid), L)}</b> 🌕", f"Your balance: <b>{fnum(await coins_of(ctx.uid), L)}</b> 🌕")]
    if note:
        lines += [note]
    rows = []
    for iid, price, lim in items[page * PAGE:(page + 1) * PAGE]:
        left = "" if not lim else _T(L, f" · این هفته {fnum(bought.get(iid, 0), L)}/{fnum(lim, L)}", f" · this week {bought.get(iid, 0)}/{lim}")
        lines.append(f"\n<b>{nm(iid, L)}</b> — {fnum(price, L)} 🌕{left}")
        rows.append([(f"🛒 {nm(iid, L)[:22]} · {price}", "mnr", f"buy:{iid}")])
    nav_row = []
    if page > 0:
        nav_row.append(("◀️", "mnr", f"shop:{page - 1}"))
    nav_row.append((f"{page + 1}/{pages}", "mnr", f"shop:{page}"))
    if page < pages - 1:
        nav_row.append(("▶️", "mnr", f"shop:{page + 1}"))
    rows += [nav_row, nav(ctx, ("mnr", ""))]
    return Out("\n".join(lines), rows)


async def _titles(ctx, note):
    L = ctx.lang
    from service_player import get_char
    ch = await get_char(ctx.uid) or {}
    owned = set(ch.get("moon_titles") or [])
    cur = ch.get("moon_title")
    lines = [head(ctx, "ttl_mnr"), _T(L, "🏷 <b>لقب‌های اسطوره‌ای ماه</b> (یکی را بپوش؛ بونوس همیشگی دارد)", "🏷 <b>Mythic Moon titles</b> (wear one; it gives a permanent bonus)")]
    if note:
        lines += [note]
    rows = []
    for k, t in M.TITLES.items():
        bon = " ".join(f"+{int(v * 100)}% {kk}" for kk, v in t["bonus"].items())
        state = _T(L, "✅ پوشیده", "✅ worn") if k == cur and k in owned else (_T(L, "🔓 داری", "🔓 owned") if k in owned else _T(L, "🔒 نداری", "🔒 locked"))
        lines.append(f"\n{t['icon']} <b>{t['fa'] if L == 'fa' else t['en']}</b> — {state}\n   {bon}\n   <i>{t['d_fa'] if L == 'fa' else t['d_en']}</i>")
        if k in owned and k != cur:
            rows.append([(_T(L, f"پوشیدن «{t['fa']}»", f"Wear “{t['en']}”"), "mnr", f"tt:{k}")])
    if cur:
        rows.append([(_T(L, "درآوردن لقب", "Take it off"), "mnr", "tt:")])
    rows.append(nav(ctx, ("mnr", "")))
    return Out("\n".join(lines), rows)


async def _info(ctx):
    L = ctx.lang
    lines = [head(ctx, "ttl_mnr"), _T(L, "🎁 <b>جایزه‌های رید ماه</b>", "🎁 <b>Moon Raid rewards</b>"),
             _T(L, f"🌕 سکه‌ی ماه: تا {fnum(M.COINS_BASE, L)} برای هر نفر + {fnum(M.COINS_TOP[0], L)}/{fnum(M.COINS_TOP[1], L)}/{fnum(M.COINS_TOP[2], L)} برای سه نفر اول",
                f"🌕 Moon Coins: up to {M.COINS_BASE} each + {M.COINS_TOP[0]}/{M.COINS_TOP[1]}/{M.COINS_TOP[2]} for the top three"),
             _T(L, "🪙 سکه و تجربه بر اساس سهم آسیب", "🪙 coins and XP by damage share")]
    for iid, p in M.DROPS.items():
        lines.append(f"🎁 {nm(iid, L)} — " + _T(L, f"شانس {fnum(round(p * 100, 1), L)}٪ (نفر اول ×{M.TOP_DROP_K:g})", f"{round(p * 100, 1)}% chance (top dealer ×{M.TOP_DROP_K:g})"))
    for k, t in M.TITLES.items():
        lines.append(f"{t['icon']} {t['fa'] if L == 'fa' else t['en']} — {t['d_fa'] if L == 'fa' else t['d_en']}")
    lines.append(_T(L, "هر آیتم را می‌شود با سکه‌ی ماه هم خرید.", "Every item can also be bought with Moon Coins."))
    return Out("\n".join(lines), [nav(ctx, ("mnr", ""))])


# ---- announcements (called by the scheduler) -----------------------------------------------------------------------------------------
async def announce_moon(bot, doc: dict, dead: bool):
    from handlers_world import _send_groups, _user_lang
    from service_pace import bulk_slot
    rows = doc.get("rows") or []
    if dead:
        top = rows[0]["name"] if rows else "?"

        def fn(L):
            return _T(L, f"🌕 <b>{_name(L)} شکست خورد!</b>\n🏅 بیشترین آسیب: {esc(top)}\n👥 {fnum(len(rows), L)} نفر جایزه گرفتند.",
                      f"🌕 <b>{_name(L)} has fallen!</b>\n🏅 Top damage: {esc(top)}\n👥 {len(rows)} fighters were rewarded.")
        try:
            await _send_groups(bot, fn)
        except Exception:
            log.exception("moon raid group announce failed")
    for u in {int(k) for k in (doc.get("mem") or {})}:
        try:
            tl = await _user_lang(u)
            r = next((x for x in rows if x["uid"] == u), None)
            if dead and r:
                txt = _T(tl, f"🏆 <b>{_name(tl)} شکست خورد!</b>\n", f"🏆 <b>{_name(tl)} has fallen!</b>\n") + _row_text(r, tl)
            elif dead:
                txt = _T(tl, f"🏆 {_name(tl)} شکست خورد (سهم آسیب تو برای جایزه کافی نبود).", f"🏆 {_name(tl)} has fallen (you did too little damage for a prize).")
            else:
                txt = _T(tl, f"⌛ رید {_name(tl)} بدون شکست غول تمام شد؛ برای بار بعد بیشتر جمع شوید.", f"⌛ The {_name(tl)} raid ended; the boss survived. Bring more fighters next time.")
            await bot.send_message(u, txt)
        except Exception:
            pass
        await bulk_slot()
