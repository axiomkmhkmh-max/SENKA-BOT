"""AI panel art (Cloudflare Workers AI).

Design rules
  * Every picture is generated ONCE per key. The JPEG is kept in MongoDB (`ai_images`) and Telegram's file_id is
    remembered after the first upload, so a panel costs nothing after its first view. The free tier (10,000 neurons per
    day) is spent only on pictures nobody has seen yet.
  * A hard daily cap (AI_IMG_DAILY_MAX) and a circuit breaker (quota / auth errors) stop the spending; when anything fails
    the panel simply shows its text as before. A broken API can never break a panel.
  * Panels are mapped to a picture by their action code (`pick`) so no handler had to change.
  * Pictures are shown as photo + caption (<= 1000 chars of text). Longer panels stay text-only.
  * A request middleware turns "edit_text on a photo message" into "edit_caption", so every old code path that edits a panel
    in place (battle, wheel, trade ...) keeps working on a picture panel.
"""
import asyncio
import base64
import hashlib
import html
import io
import logging
import re
import time
from dataclasses import dataclass
from typing import Optional

from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import EditMessageCaption, EditMessageText
from aiogram.types import BufferedInputFile, InputMediaPhoto
from pymongo import ReturnDocument

from config import settings
from database import col

log = logging.getLogger("senka.aiimg")

STYLE = ("dark fantasy anime key art, Bleach-inspired afterlife world, dramatic cinematic lighting, rich detail, painterly, "
         "moody colour palette, wide composition, no text, no letters, no watermark, no user interface")
CAPTION_MAX = 1000  # Telegram's limit is 1024 characters after entity parsing


def enabled() -> bool:
    return bool(settings.ai_images and settings.cf_account_id and settings.cf_api_token)


# ---- what each panel looks like ------------------------------------------------------------------------------------------
RACE_ART = {
    "shinigami": "a Soul Reaper in a black shihakusho holding a katana, spirit energy swirling, rooftops of a white-walled spirit city",
    "quincy": "a Quincy archer in white with a glowing blue spirit bow made of light, silver cross emblem, cold elegant atmosphere",
    "hollow": "a feral Hollow with a bone-white mask and a hole through the chest, white desert under a crescent moon",
    "arrancar": "an Arrancar in a white uniform with a broken half-mask fragment on the jaw, a sword at the hip, a pale stone palace behind",
    "fullbringer": "a Fullbringer wielding an everyday object transformed into a weapon, urban night street, glowing soul fragments",
    "human": "a young human with latent spiritual power, school uniform, a faint aura, small-town sunset",
    "visored": "a Visored wearing a half-shattered hollow mask on the face, black robes, an inner hollow aura, abandoned warehouse",
}
EVO_ART = {k: f"the awakened final ascended form of: {v}; transcendent power, blinding aura, epic scale" for k, v in RACE_ART.items()}

_STATIC_GROUPS = [
    ("home", "Seireitei's white towers at dusk under a vast sky, a hell butterfly drifting past, serene and ominous",
     ["home"]),
    ("menu", "a stone archway gate into the spirit world flanked by glowing paper lanterns", ["menu2", "set", "cmd", "hlp", "worn"]),
    ("minigame", "a spirit festival game stall lit by lanterns on a Rukongai night street", ["mg", "mga", "mgm"]),
    ("map", "an aerial fantasy map of the spirit worlds: a walled spirit city, a small human town, a white desert beneath a moon",
     ["map", "wrd", "chr", "ssn"]),
    ("event", "a huge portal tearing open in the night sky as armies gather below, an invasion event", ["evt", "evk", "war", "wj", "wf", "wt"]),
    ("territory", "a captured fortress with a victorious banner flying over contested land", ["ter"]),
    ("hunt", "a spiritual hunt in a misty dark alley, a glowing trail of reishi leading to a lurking hollow", ["exp", "hnt", "kns"]),
    ("dungeon", "a dark dungeon gate carved with ancient glowing runes, torches and fog", ["dgn"]),
    ("quest", "a quest board covered in scrolls inside a barracks hall, warm lamplight", ["qst", "qc", "avl", "avs", "lbs", "lbg", "rsh", "rr1"]),
    ("bounty", "a wanted bounty poster pinned to a wooden wall, a hollow silhouette on it, dim lamp", ["bty", "btn", "btp"]),
    ("daily", "a glowing hell butterfly delivering a gift box at dawn over rooftops", ["dly", "prs"]),
    ("rank", "a victory podium with squad banners and a spotlight, a crowd of Soul Reapers cheering", ["rnk", "brk", "brl"]),
    ("guild", "a squad barracks hall with banners and comrades gathered around a long table", ["gld", "gj", "gll", "gdp", "glc", "pty", "pt", "xgn", "xgj", "xgl"]),
    ("bag", "a leather satchel overflowing with glowing artifacts and potion vials on a wooden table", ["bag", "iv", "eq", "ueq", "us", "sl", "bagup"]),
    ("market", "a bustling spirit-world bazaar at night, hanging lanterns, merchants and glowing wares",
     ["mkt", "mkb", "mka", "mkv", "mkby", "mkav", "mkm", "mkc", "abd", "ml", "mlp"]),
    ("shop", "a cluttered mysterious curiosity shop interior, shelves of strange gadgets and candy jars, warm light", ["shp", "sv", "sb"]),
    ("gacha", "a glowing summoning circle with soul cards swirling upward in a dark chamber", ["gch", "gsl", "gsc", "gsy"]),
    ("forge", "a spiritual forge, a glowing blade on an anvil, sparks flying, molten light", ["frg", "wsh", "wshl", "wshi", "wshs", "wshc", "wshx"]),
    ("craft", "a crafting workshop with reishi crystals, tools and half-built gear", ["crf", "crp", "crk", "crw", "crd", "crv", "crt", "crl", "crx"]),
    ("relic", "ancient glowing relics resting on stone pedestals in a hushed vault", ["eqp", "rlc", "rla", "rlu", "rlr"]),
    ("cosmetic", "a wardrobe of ornate spirit-world outfits and haori under soft light", ["cos", "cow", "cor", "ucos"]),
    ("pet", "a small adorable spirit companion creature glowing softly in a moonlit meadow", ["pet", "pdel", "pea", "prl", "pta", "rel", "urel"]),
    ("zanpakuto", "a zanpakutō blade planted in an endless inner world while its spirit manifests behind it",
     ["znp", "znpb", "znpbuy", "znpc", "ztrn", "zrel", "znpa"]),
    ("kido", "a Soul Reaper casting a glowing blue incantation, geometric light seals in the air",
     ["blhub", "kidop", "kidoc", "kidoq", "kidot", "kidob", "kidou", "kidol", "kidox", "fctp", "fctj"]),
    ("awaken", "a warrior awakening, a burst of light and a rising aura breaking the ground", ["awk", "awkgo"]),
    ("bank", "a grand vault with stacks of gold coins and an ornate banker's counter", ["bnk", "bnk_dep", "bnk_wdr", "bnk_loan", "bnk_repay", "bnk_bond", "bnk_upg", "bnk_sec", "bnk_ins", "bnk_stmt", "bnk_send", "xfc"]),
    ("casino", "a neon-lit spirit-world casino with spinning slot reels, dice and playing cards",
     ["cas", "cas_dice", "cas_dice_bet", "cas_slots", "cas_roul", "cas_roul_bet", "cas_crash", "cas_crash_bet", "cas_hilo", "cas_21"]),
    ("senkaimon", "a Senkaimon portal gate opening, glowing paper doors and a bright tunnel of light", ["skm"]),
    ("skins", "costume skins on mannequins in a spectral showroom", ["skn", "sks", "ske", "sku"]),
    ("soul", "an inner soul world: two warriors duelling on an endless sky of calm water", ["soul", "sinr", "suh", "suhc", "shw", "shwc", "sgk", "sgkc", "sdg", "sdgm", "scl"]),
    ("tower", "a colossal spiral tower rising through the clouds, tiny warriors climbing its stairs", ["twr", "twz", "twx", "twg", "twl", "dsp", "dsm", "dss", "dsc", "sat", "sac"]),
    ("abilities", "a warrior channelling different spiritual powers in glowing rings of light", ["abl", "abf", "abt", "abp", "abq", "abk", "abu", "abc"]),
    ("abyss", "a bottomless dark abyss with enormous watching eyes in the gloom", ["abr"]),
    ("allegiance", "three rival factions' banners flying over a stormy battlefield", ["div", "dvi", "dvy"]),
    ("hollowfy", "a Soul Reaper half covered by a cracking white hollow mask, a ritual circle glowing", ["hlf", "hlg"]),
    ("judgment", "a divine final-judgment arena with a giant glowing gate and cosmic scales", ["fjd", "fjs", "fjq", "fjl"]),
    ("season_goals", "a vast Soul Society tournament arena at twilight, a lone black-robed swordsman standing before a monumental stone scoreboard carved with blank panels, distant pagodas, banners, drifting mist, cinematic high-detail MMORPG environment concept art, natural cold blue-gray light with restrained warm lantern highlights, no writing or numbers", ["s6l"]),
    ("renown", "a majestic Japanese spirit-world hall of honor, monumental stone steps leading to an elevated throne and a radiant silver laurel crest, tall banners, drifting clouds and lantern light, cinematic high-detail MMORPG environment concept art, natural colors, no writing, no numbers, no interface", ["s6p"]),
    ("group_goal", "a large guild of Soul Reaper warriors gathered on a fortified Japanese bridge overlooking a vast spirit city, guild banners and distant pagodas, cinematic high-detail MMORPG environment concept art, natural cold blue-gray atmosphere with subtle warm light, no writing or numbers", ["s6g"]),
    ("mentor", "an old master teaching a young apprentice swordsmanship in a grand Japanese temple courtyard at sunrise, both seen at a natural distance, detailed architecture, stone lanterns and drifting leaves, cinematic high-detail MMORPG environment concept art, natural balanced colors, no writing or numbers", ["mnt", "mntfind", "mntask", "mntreq", "mntcr", "mntrq", "mntok", "mntno", "mntap", "mntgf", "mntgi", "mntrl", "mntrx", "mntlv", "mntlx"]),
     ["mnt", "mntfind", "mntask", "mntreq", "mntcr", "mntrq", "mntok", "mntno", "mntap", "mntgf", "mntgi", "mntrl", "mntrx", "mntlv", "mntlx"]),
    ("artifact", "a glowing soul artifact floating above a pedestal inside a dark vault", ["art", "arr", "axs", "axsw", "axsa", "axsd", "axm", "axv", "axy", "axc", "axl", "axp", "axi", "axr", "axk"]),
    ("raceweapon", "a legendary signature weapon of the spirit world planted in stone, radiant energy", ["rwp", "rwc", "rwk", "rwa", "rws", "rwsi", "rwsk"]),
    ("respec", "a lone warrior at a glowing crossroads while spirit particles scatter and re-form", ["resp", "rspst", "rspr", "rspc", "rspx"]),
    ("soulrush", "Soul Reapers flash-stepping across rooftops in a frantic race at dusk", ["rce"]),
    ("inner", "an inner world inside a soul, floating islands and a mirror-like sky", ["inr", "inc", "in2", "in2c", "els", "elb", "pup"]),
    ("catalog", "a grand archive of scrolls and artifacts stacked to a vaulted ceiling", ["cat", "cati", "catk", "catc", "catd", "catpost"]),
    ("dungeonshop", "a merchant's stall at a dungeon entrance selling relics by lantern light", ["dps", "dpb"]),
]
STATIC: dict = {}
for _key, _scene, _codes in _STATIC_GROUPS:
    for _c in _codes:
        STATIC[_c] = (_key, _scene)

RACE_CODES = {"prof", "upg"}  # portrait of the player's own race
EVO_CODES = {"evo", "evs", "revo", "rpath"}  # that race's ascended form


def static_specs() -> dict:
    """key -> prompt for every static panel picture."""
    return {k: s for k, s, _ in _STATIC_GROUPS}


def race_specs() -> dict:
    out = {f"race:{k}": v for k, v in RACE_ART.items()}
    out.update({f"evo:{k}": v for k, v in EVO_ART.items()})
    return out


def loc_prompt(loc_id: str) -> Optional[str]:
    from data_races import LOCATIONS
    loc = LOCATIONS.get(loc_id)
    if not loc:
        return None
    try:
        from data_misc import LOC_DESC
        desc = (LOC_DESC.get(loc_id) or ("", ""))[1]
    except Exception:
        desc = ""
    return f"{loc['en']}, a location in the spirit-world, wide establishing shot, empty of characters, {desc}"


def loc_specs() -> dict:
    from data_races import LOCATIONS
    return {f"loc:{k}": loc_prompt(k) for k in LOCATIONS}


def dungeon_prompt(dungeon_id: str) -> Optional[str]:
    from data_races import DUNGEONS
    d = DUNGEONS.get(dungeon_id)
    return f"{d['en']}, the inside of a dangerous dungeon, ominous, enemies lurking in the dark" if d else None


def dungeon_specs() -> dict:
    from data_races import DUNGEONS
    return {f"dgn:{k}": dungeon_prompt(k) for k in DUNGEONS}


def boss_prompt(boss_id: str) -> Optional[str]:
    from data_bosses import BOSS_BY_ID, EPITHET
    b = BOSS_BY_ID.get(boss_id)
    if not b:
        return None
    ep = EPITHET.get(b["name_en"])
    return f"{b['name_en']}, a towering menacing boss of the spirit world, {ep[1] if ep else ''} full-body, facing the viewer, ominous aura"


def boss_specs() -> dict:
    from data_bosses import BOSSES
    return {f"boss:{b['_id']}": boss_prompt(b["_id"]) for b in BOSSES}


def all_specs(kind: str = "all") -> dict:
    parts = {"panel": static_specs, "race": race_specs, "loc": loc_specs, "dungeon": dungeon_specs, "boss": boss_specs}
    out = {}
    for name, fn in parts.items():
        if kind in ("all", name):
            out.update(fn())
    return out


async def pick(code: Optional[str], arg: str, uid: int) -> Optional[tuple]:
    """(key, prompt) for the panel an action code shows, or None when that panel has no picture."""
    if not code:
        return None
    try:
        if code in STATIC:
            key, scene = STATIC[code]
            return key, scene
        if code == "race":  # registration: the race the player just chose
            if arg in RACE_ART:
                return f"race:{arg}", RACE_ART[arg]
            return None
        if code in RACE_CODES or code in EVO_CODES:
            from service_player import get_char
            ch = await get_char(uid)
            race = (ch or {}).get("race")
            if race in RACE_ART:
                return ((f"evo:{race}", EVO_ART[race]) if code in EVO_CODES else (f"race:{race}", RACE_ART[race]))
            return None
        if code == "tr" or code == "hre":  # travel target / "here and now"
            loc = arg
            if code == "hre" or not loc:
                from service_player import get_char
                loc = ((await get_char(uid)) or {}).get("location")
            p = loc_prompt(loc) if loc else None
            return (f"loc:{loc}", p) if p else None
        if code == "dgd":
            p = dungeon_prompt(arg)
            return (f"dgn:{arg}", p) if p else None
        if code == "bossinfo":
            from service_world import active_boss
            d = await active_boss()
            p = boss_prompt(d["boss_id"]) if d and d.get("boss_id") else None
            return (f"boss:{d['boss_id']}", p) if p else None
    except Exception:
        log.exception("pick failed for %s", code)
    return None


# ---- the cache -------------------------------------------------------------------------------------------------------------
@dataclass
class Pic:
    key: str
    ph: str
    file_id: Optional[str] = None
    data: Optional[bytes] = None

    def media(self):
        return self.file_id or BufferedInputFile(self.data or b"", filename=f"{self.key.replace(':', '_')}.jpg")


_mem: dict = {}
_inflight: dict = {}
_sem = asyncio.Semaphore(2)
_off_until = 0.0
_fail_streak = 0


def _ph(prompt: str) -> str:
    return hashlib.sha1((STYLE + "|" + prompt).encode("utf8")).hexdigest()[:10]


def _day() -> str:
    return time.strftime("%Y%m%d", time.gmtime())


def _next_utc_midnight() -> float:
    now = time.time()
    return now - now % 86400 + 86400


def breaker_state() -> str:
    left = int(_off_until - time.time())
    return f"off for {left // 60} min" if left > 0 else "on"


async def stats() -> dict:
    meta = await col("ai_images_meta").find_one({"_id": "day:" + _day()}) or {}
    return {"cached": await col("ai_images").count_documents({}), "today": int(meta.get("n", 0)),
            "cap": int(settings.ai_img_daily_max), "breaker": breaker_state()}


async def _db_get(key: str, ph: str, with_data: bool = False) -> Optional[Pic]:
    """The stored picture. The JPEG bytes are only loaded when there is no Telegram file_id yet (or when asked for)."""
    d = await col("ai_images").find_one({"_id": key}, None if with_data else {"data": 0})
    if not d or d.get("ph") != ph:
        return None
    if not d.get("file_id") and not d.get("data"):
        d = await col("ai_images").find_one({"_id": key})  # never uploaded to Telegram yet: the bytes are needed
        if not d or not d.get("data"):
            return None
    return Pic(key, ph, d.get("file_id"), bytes(d["data"]) if d.get("data") else None)


async def _remember(pic: Pic, file_id: str):
    pic.file_id = file_id
    try:
        await col("ai_images").update_one({"_id": pic.key}, {"$set": {"file_id": file_id}})
    except Exception:
        log.exception("could not store file_id for %s", pic.key)


class CFError(Exception):
    def __init__(self, status: int, text: str):
        super().__init__(f"{status}: {text}")
        self.status, self.text = status, text


async def _cf_generate(prompt: str) -> bytes:
    import aiohttp
    model = settings.cf_image_model
    url = f"https://api.cloudflare.com/client/v4/accounts/{settings.cf_account_id}/ai/run/{model}"
    payload = {"prompt": f"{prompt}. {STYLE}"[:2000]}
    if "flux-1-schnell" in model:
        payload["steps"] = 4
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=50)) as s:
        async with s.post(url, json=payload, headers={"Authorization": f"Bearer {settings.cf_api_token}"}) as r:
            if r.status != 200:
                raise CFError(r.status, (await r.text())[:300])
            if (r.headers.get("content-type") or "").startswith("image/"):  # some models answer with raw bytes
                return await r.read()
            data = await r.json(content_type=None)
    img = (data.get("result") or {}).get("image") or data.get("image")
    if not img:
        raise CFError(200, "no image in the answer")
    return base64.b64decode(img)


def _shrink(raw: bytes) -> bytes:
    from PIL import Image
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.width > 1024:
        im = im.resize((1024, max(1, int(im.height * 1024 / im.width))))
    out = io.BytesIO()
    im.save(out, "JPEG", quality=84, optimize=True)
    return out.getvalue()


def _trip(seconds: float, why: str):
    global _off_until
    _off_until = max(_off_until, time.time() + seconds)
    log.warning("AI images paused for %s min: %s", int(seconds // 60), why)


async def _generate(key: str, prompt: str, ph: str) -> Optional[Pic]:
    global _fail_streak
    if time.time() < _off_until:
        return None
    meta = await col("ai_images_meta").find_one_and_update({"_id": "day:" + _day()}, {"$inc": {"n": 1}}, upsert=True, return_document=ReturnDocument.AFTER)
    if int((meta or {}).get("n", 1)) > int(settings.ai_img_daily_max):
        _trip(_next_utc_midnight() - time.time(), "daily cap reached")
        return None
    async with _sem:
        try:
            raw = await _cf_generate(prompt)
            jpg = await asyncio.to_thread(_shrink, raw)
        except CFError as e:
            low = e.text.lower()
            if e.status in (401, 403):
                _trip(6 * 3600, f"Cloudflare refused the token ({e})")
            elif e.status == 429 or "neuron" in low or "quota" in low or "allocation" in low or "limit" in low:
                _trip(max(900, _next_utc_midnight() - time.time()), f"Cloudflare quota ({e})")
            else:
                _fail_streak += 1
                log.warning("AI image failed for %s: %s", key, e)
                if _fail_streak >= 3:
                    _trip(600, "3 failures in a row")
            return None
        except Exception:
            _fail_streak += 1
            log.exception("AI image crashed for %s", key)
            if _fail_streak >= 3:
                _trip(600, "3 failures in a row")
            return None
    _fail_streak = 0
    pic = Pic(key, ph, None, jpg)
    await col("ai_images").replace_one({"_id": key}, {"_id": key, "ph": ph, "prompt": prompt[:500], "data": jpg, "at": int(time.time())}, upsert=True)
    return pic


async def ensure(key: str, prompt: str, wait: float = 0.0) -> Optional[Pic]:
    """The picture for `key`: from memory, from MongoDB, or generated now. wait>0 = give up (and let it finish in the
    background) after that many seconds. None = no picture (feature off, paused, or failed)."""
    ph = _ph(prompt)
    pic = _mem.get(key)
    if pic and pic.ph == ph:
        return pic
    try:
        pic = await _db_get(key, ph)
    except Exception:
        log.exception("ai_images read failed")
        return None
    if pic:
        _mem[key] = pic
        return pic
    if not enabled() or time.time() < _off_until:
        return None
    task = _inflight.get(key)
    if task is None:
        task = asyncio.ensure_future(_generate(key, prompt, ph))
        _inflight[key] = task

        def _done(t, _k=key):
            _inflight.pop(_k, None)
            try:
                p = t.result()
            except BaseException:
                return
            if p:
                _mem[_k] = p
        task.add_done_callback(_done)
    try:
        return await (asyncio.wait_for(asyncio.shield(task), wait) if wait > 0 else task)
    except asyncio.TimeoutError:
        return None
    except Exception:
        return None


async def forget(prefix: str) -> int:
    """Delete cached pictures whose key starts with `prefix` so they are drawn again (admin)."""
    for k in [k for k in _mem if k.startswith(prefix)]:
        _mem.pop(k, None)
    r = await col("ai_images").delete_many({"_id": {"$regex": "^" + re.escape(prefix)}})
    return r.deleted_count


# ---- Telegram delivery -----------------------------------------------------------------------------------------------------
_TAG = re.compile(r"<[^>]+>")


def caption_ok(text: str) -> bool:
    return len(html.unescape(_TAG.sub("", text or ""))) <= CAPTION_MAX


async def send_pic(bot, chat_id, pic: Pic, caption: str, kb=None):
    """Send the picture with the panel text as its caption; remembers the file_id after the first upload."""
    try:
        msg = await bot.send_photo(chat_id, pic.media(), caption=caption or None, reply_markup=kb)
    except TelegramBadRequest:
        if not pic.file_id:
            raise
        full = await _db_get(pic.key, pic.ph, with_data=True)  # a stale file_id: fall back to the stored bytes
        if not full or not full.data:
            raise
        pic.file_id, pic.data = None, full.data
        msg = await bot.send_photo(chat_id, pic.media(), caption=caption or None, reply_markup=kb)
    if not pic.file_id and msg.photo:
        await _remember(pic, msg.photo[-1].file_id)
    return msg


async def _ensure_with_action(bot, chat_id, key, prompt) -> Optional[Pic]:
    """ensure() with a 'sending photo…' indicator when the player has to wait for a first-time picture."""
    task = asyncio.ensure_future(ensure(key, prompt, wait=float(settings.ai_img_wait)))
    done, _ = await asyncio.wait({task}, timeout=0.8)
    if not done:
        try:
            await bot.send_chat_action(chat_id, "upload_photo")
        except Exception:
            pass
    return await task


async def _swap_to_text(cb, out, kb) -> bool:
    """The pressed message is a picture but the new panel has none: a photo cannot become plain text, so replace it."""
    try:
        await cb.bot.send_message(cb.message.chat.id, out.text, reply_markup=kb)
    except Exception:
        log.exception("photo -> text swap failed")
        return False
    try:
        await cb.message.delete()
    except Exception:
        pass
    return True


async def deliver(cb, ctx, out, kb, code: Optional[str], arg: str) -> bool:
    """Callback path. True = fully handled here; False = the caller edits the text as usual."""
    msg = cb.message
    if msg is None or not out.text:
        return False
    is_photo = bool(getattr(msg, "photo", None))
    spec = None
    if enabled() and caption_ok(out.text) and (ctx.private or out.new):
        spec = await pick(code, arg, ctx.uid)
    pic = await _ensure_with_action(cb.bot, msg.chat.id, spec[0], spec[1]) if spec else None
    if not pic:
        if is_photo and not out.new:
            return await _swap_to_text(cb, out, kb)
        return False
    try:
        if out.new:
            await send_pic(cb.bot, msg.chat.id, pic, out.text, kb)
        elif is_photo:
            try:
                await cb.bot.edit_message_media(InputMediaPhoto(media=pic.media(), caption=out.text), chat_id=msg.chat.id, message_id=msg.message_id, reply_markup=kb)
            except TelegramBadRequest as e:
                if "not modified" in str(e).lower():
                    return True
                raise
        else:
            await send_pic(cb.bot, msg.chat.id, pic, out.text, kb)
            try:
                await msg.delete()
            except Exception:
                pass
        return True
    except Exception:
        log.exception("picture delivery failed; falling back to text")
        if is_photo and not out.new:
            return await _swap_to_text(cb, out, kb)
        return False


async def send_new(message, ctx, out, kb, code: Optional[str], arg: str) -> bool:
    """Text-command path (a new message). True = sent as a picture."""
    if not enabled() or not out.text or message.chat.type != "private" or not caption_ok(out.text):
        return False
    spec = await pick(code, arg, ctx.uid)
    if not spec:
        return False
    pic = await _ensure_with_action(message.bot, message.chat.id, spec[0], spec[1])
    if not pic:
        return False
    try:
        await send_pic(message.bot, message.chat.id, pic, out.text, kb)
        return True
    except Exception:
        log.exception("picture send failed; falling back to text")
        return False


# ---- every old edit_text keeps working on a picture message -----------------------------------------------------------------
def install(bot):
    from aiogram.client.session.middlewares.base import BaseRequestMiddleware

    class PhotoEditMiddleware(BaseRequestMiddleware):
        async def __call__(self, make_request, bot, method):
            try:
                return await make_request(bot, method)
            except TelegramBadRequest as e:
                if isinstance(method, EditMessageText) and method.inline_message_id is None and "no text in the message to edit" in str(e).lower():
                    cap = EditMessageCaption(chat_id=method.chat_id, message_id=method.message_id, caption=method.text,
                                             parse_mode=method.parse_mode, reply_markup=method.reply_markup)
                    return await make_request(bot, cap)
                raise

    bot.session.middleware(PhotoEditMiddleware())
    log.info("AI images: %s (model %s)", "on" if enabled() else "off (set CF_ACCOUNT_ID and CF_API_TOKEN)", settings.cf_image_model)
