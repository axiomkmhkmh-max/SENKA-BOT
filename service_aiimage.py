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

ART_REVISION = "senka-bleach-anime-game-art-v5"
STYLE = ("Render every output as a clean, finished frame from a high-budget 2D Japanese anime MMORPG, with the visual clarity of an actual anime episode or polished in-game anime cutscene. "
         "This is NOT a painting, NOT concept-art brushwork, and NOT western fantasy illustration. "
         "Use crisp deliberate anime line art, clean contour lines, controlled line-weight variation, flat-to-two-step cel shading, hard-edged shadow shapes, precise highlights, "
         "sharp facial features, expressive anime eyes, stylized but anatomically consistent proportions, and clearly separated color regions. "
         "Surfaces must look drawn and animated, never brushed, canvas-textured, airbrushed, photorealistic or rendered as plastic 3D. "
         "Combine authentic Bleach visual language with premium MMORPG world-building: Soul Reaper uniforms and haori, distinctive Zanpakuto, Hollow masks and bone armor, "
         "Quincy spirit weapons, Kidō spell geometry, reishi particles, Seireitei architecture, Karakura streets, Hueco Mundo emptiness, and dimensional Garganta effects. "
         "Show the MMORPG identity through recognizable playable factions, class silhouettes, equipment progression, raid-boss scale, dungeon landmarks, exploration routes and collectible designs. "
         "Use strong readable silhouettes and purposeful camera framing, with foreground, midground and background clearly separated. "
         "Keep details crisp and intentional rather than adding random ornaments. Use a restrained mature palette of ink black, bone white, ash, steel and a few controlled scene-specific accents. "
         "Avoid painterly strokes, oil painting, watercolor, canvas grain, soft blended illustration, western fantasy concept art, medieval castles, random flags, generic monsters, "
         "over-rendered textures, excessive bloom, muddy gradients, noisy detail, text, letters, numbers, watermark, logo, border or user interface")
CAPTION_MAX = 1000  # Telegram's limit is 1024 characters after entity parsing


def _accounts() -> list:
    """Numbered/multi-account settings first, with legacy single-account compatibility."""
    accounts = list(getattr(settings, "cf_accounts", None) or [])
    if not accounts:
        account_id = str(getattr(settings, "cf_account_id", "") or "").strip()
        api_token = str(getattr(settings, "cf_api_token", "") or "").strip()
        if account_id and api_token:
            accounts = [{"account_id": account_id, "api_token": api_token}]
    return accounts


def enabled() -> bool:
    return bool(settings.ai_images and _accounts())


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
    # Main navigation and identity
    ("home", "A polished 2D anime MMORPG home-screen scene set in the Bleach spirit world: one customizable player Soul Reaper avatar in a black shihakusho and short haori stands prominently on a Seireitei rooftop in a confident relaxed pose, their Zanpakuto clearly visible at the waist, with the immense white Seireitei towers and layered Japanese rooftops behind them. Frame the avatar as the clear central subject, readable from head to toe, with a dramatic but clean anime camera angle, crisp silhouette and strong sense of player identity and adventure. The environment should feel like a real explorable MMORPG hub, not a painted landscape. Clean sharp anime line art, flat two-step cel shading, hard-edged shadows, precise highlights, saturated-but-controlled anime colors, detailed hand-drawn costume folds and sword fittings, no text, no symbols, no interface", ["home"]),
    ("minigame", "A lively spirit festival game street in the Rukongai district, several traditional wooden game stalls, hanging lanterns and small crowds beneath evening skies, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, natural colors, no readable signs or numbers", ["mg", "mga", "mgm"]),
    ("menu", "A monumental Japanese spirit-world gateway with open timber doors, stone steps and distant architecture visible beyond, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, balanced natural light, no text, no numbers, no interface", ["menu2", "cmd", "worn"]),
    ("settings", "An elegant secluded Japanese room with a low wooden desk, folded scrolls, a small lantern and a view over a quiet spirit-world garden, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no writing, no interface", ["set"]),
    ("help", "A vast ancient archive hall with tall shelves, suspended scroll cases and shafts of daylight cutting through dust, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no readable writing, no interface", ["hlp"]),
    ("map", "A panoramic atlas of Bleach realms: Seireitei and Rukongai, the white desert of Hueco Mundo, Karakura Town at twilight, and a dark Garganta between them; four distinct regions, cinematic anime key art, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no labels, no writing, no interface", ["map"]),
    ("world", "A Bleach world panorama with Seireitei towers, Gotei 13 fortress, Rukongai rooftops and a distant Garganta opening toward Hueco Mundo, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no labels or writing", ["wrd"]),
    ("character", "A lone black-robed Soul Reaper standing on a high balcony above the spirit capital, full environment visible and face not emphasized, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text, no interface", ["chr"]),
    ("profile", "A refined Bleach-inspired Soul Society character profile setting: a solitary Soul Reaper in a black shihakusho standing in a quiet Seireitei courtyard, full figure placed to the right with open architectural space on the left, white stone walls, dark timber, drifting spiritual mist, restrained silver-gray lighting, crisp manga ink linework and polished anime cel shading, elegant premium composition, no text, no letters, no numbers, no interface, no watermark", ["prof"]),
    ("season_calendar", "A quiet Japanese courtyard with four monumental seasonal trees surrounding a stone path, petals and leaves drifting through the air, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no writing or numbers", ["ssn"]),

    # Exploration and world activities
    ("battle", "A dramatic wide battlefield in the spirit world, a lone Soul Reaper and distant enemy silhouettes facing off across broken stone ground, towering Japanese fortress architecture and drifting spiritual mist, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text, no numbers, no interface", ["bt", "bsk", "bsa"]),
    ("world_boss_arena", "A colossal world-boss arena beyond the gates of Soul Society, shattered stone causeways, immense ancient pillars and a vast circular battlefield under a storm-lit sky, tiny distant warrior silhouettes for scale, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text, no numbers, no player details, no interface", ["wb_arena"]),
    ("moon_raid", "A gigantic fractured moon hanging above an ancient Japanese shrine and a wide ruined raid battlefield, monumental celestial creature silhouette emerging through clouds, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text, no numbers, no interface", ["mra", "mri", "mrb", "mnr"]),
    ("hollow_raid", "A ruined fortress courtyard swallowed by a dimensional storm, several towering Hollow silhouettes looming beyond the broken gates, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text, no numbers, no interface", ["hra", "hrb", "hrp"]),
    ("pvp", "A vast Japanese dueling arena with two distant swordsmen facing each other across a polished stone circle, quiet spectators and tall neutral banners, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text, no numbers, no interface", ["duel", "dua", "dud", "pa", "gdu"]),
    ("expedition", "A long expedition road crossing a vast spirit-world valley toward a distant ruined shrine, a small travelling party seen from behind, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text, no numbers, no interface", ["expd", "expc"]),
    ("event", "A colossal dimensional rift opening above a fortified spirit-world city as distant silhouettes gather on the ramparts, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, dramatic natural storm light, no text or interface", ["evt", "evk"]),
    ("war", "Two rival spirit-world armies facing each other across a vast mountain valley, banners moving in the wind, monumental fortress walls in the distance, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text or symbols", ["war", "wj", "wf", "wt"]),
    ("territory", "A captured Japanese mountain fortress overlooking contested valleys, a single plain banner moving above its stone gate, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no insignia, no writing", ["ter"]),
    ("hunt", "A lone Soul Reaper following a trail of pale spirit particles through a ruined Japanese street while a distant masked Hollow silhouette emerges from the fog, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["exp", "hnt", "kns"]),
    ("dungeon", "The entrance to a colossal underground dungeon beneath a ruined shrine, ancient stone stairs descending into blue-gray mist, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no runic writing, no interface", ["dgn"]),
    ("quest", "An imposing mission chamber inside a Soul Reaper barracks, a large wooden assignment board, maps and sealed scrolls arranged under lantern light, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no readable writing", ["qst", "qc", "avl", "avs", "rsh", "rr1"]),
    ("achievements", "A ceremonial hall lined with stone monuments and empty honor plaques, shafts of daylight illuminating a central display platform, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text or numbers", ["lbs", "lbg"]),
    ("bounty", "A shadowy bounty office with a large pinned silhouette sketch board, sealed papers and a single lantern, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no readable text or numbers", ["bty", "btn", "btp", "wnt"]),
    ("daily", "A graceful hell butterfly carrying a small sealed gift over quiet tiled rooftops at dawn, distant spirit-world towers, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["dly", "prs"]),
    ("rank", "A monumental tournament arena with a central victory platform, empty spectator tiers and tall neutral banners, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, natural daylight, no writing or numbers", ["rnk", "brk", "brl"]),
    ("soulrush", "Several Soul Reapers flash-stepping across layered rooftops above a sprawling spirit city, motion suggested through wind and trailing cloth, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["rce"]),

    # Guild, team and social systems
    ("guild", "A grand guild headquarters built around a Japanese courtyard, warriors gathered beneath tall neutral banners, warm interior light spilling through wooden doors, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no emblems or writing", ["gld", "gj", "gll", "gdp", "glc", "xgn", "xgj", "xgl"]),
    ("party", "A small party of distinct Soul Reaper warriors preparing together at a stone bridge before an expedition, full environment visible, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text or interface", ["pty", "pt"]),
    ("group_goal", "A large guild gathering on a fortified Japanese bridge overlooking a vast spirit city, coordinated banners and distant pagodas, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, natural cold blue-gray atmosphere with subtle warm light, no writing or numbers", ["s6g"]),
    ("mentor", "An experienced sword master teaching a young apprentice in a grand Japanese temple courtyard, both seen at a natural distance, detailed architecture, stone lanterns and drifting leaves, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no writing or numbers", ["mnt", "mntfind", "mntask", "mntreq", "mntcr", "mntrq", "mntok", "mntno", "mntap", "mntgf", "mntgi", "mntrl", "mntrx", "mntlv", "mntlx"]),

    # Inventory and economy
    ("bag", "An open travel satchel on a wooden table with neatly arranged field supplies, sealed pouches and utility tools, richly detailed spirit-world room, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no labels or writing", ["bag", "iv"]),
    ("equipment", "A ceremonial armory displaying a katana, armor pieces and accessories on separate stands, refined Japanese architecture, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no labels or text", ["eq", "ueq", "us", "sl", "bagup"]),
    ("market", "A lively spirit-world bazaar along a lantern-lit Japanese street, merchants beneath wooden awnings and richly varied stalls, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no signs or readable writing", ["mkt", "mkb", "mka", "mkv", "mkby", "mkav", "mkm", "mkc", "abd", "ml", "mlp"]),
    ("shop", "The interior of a quiet specialist shop with shelves of rare tools, sealed jars and carefully displayed wares, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no labels or writing", ["shp", "sv", "sb"]),
    ("gacha", "A mysterious summoning chamber with a luminous circular altar and several spirit-card silhouettes rising in the air, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no letters, no numbers, no interface", ["gch", "gsl", "gsc", "gsy"]),
    ("bank", "A grand spirit-world treasury with stone vault doors, orderly coin stacks and a finely crafted wooden counter, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no numbers or writing", ["bnk", "bnk_dep", "bnk_wdr", "bnk_loan", "bnk_repay", "bnk_bond", "bnk_upg", "bnk_sec", "bnk_ins", "bnk_stmt", "bnk_send", "xfc"]),
    ("casino", "An elegant underground spirit-world game hall with carved wooden tables, dice and decorative lanterns, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no neon, no readable text, no numbers", ["cas", "cas_dice", "cas_dice_bet", "cas_slots", "cas_roul", "cas_roul_bet", "cas_crash", "cas_crash_bet", "cas_hilo", "cas_21"]),

    # Weapons, crafting and collection
    ("forge", "A master swordsmith's forge deep inside a stone workshop, a katana resting on an anvil as sparks rise, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, natural firelight, no writing", ["frg", "wsh", "wshl", "wshi", "wshs", "wshc", "wshx"]),
    ("craft", "A detailed artisan workshop with reishi crystals, precision tools and half-finished equipment arranged across a broad workbench, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text or labels", ["crf", "crp", "crk", "crw", "crd", "crv", "crt", "crl", "crx"]),
    ("relic", "A quiet underground relic chamber with several ancient objects displayed on separate stone pedestals, shafts of pale light and drifting dust, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no writing", ["eqp", "rlc", "rla", "rlu", "rlr"]),
    ("cosmetic", "An elegant spirit-world wardrobe gallery with ornate haori and ceremonial outfits displayed on wooden mannequins, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no labels or writing", ["cos", "cow", "cor", "ucos"]),
    ("skins", "A refined armory gallery displaying several distinct armor silhouettes and robes beneath soft skylight, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text or interface", ["skn", "sks", "ske", "sku"]),
    ("pet", "A small otherworldly spirit companion resting in a moonlit Japanese garden beside a stone lantern, detailed natural environment, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["pet", "pdel", "pea", "prl", "pta", "rel", "urel"]),
    ("zanpakuto", "A legendary katana planted in the shallow water of an endless inner world, its spirit silhouette reflected in a distant horizon, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text or symbols", ["znp", "znpb", "znpbuy", "znpc", "ztrn", "zrel", "znpa"]),
    ("raceweapon", "A legendary signature weapon of the spirit world resting upright in an ancient stone shrine, wind moving through banners and a restrained aura around the blade, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["rwp", "rwc", "rwk", "rwa", "rws", "rwsi", "rwsk"]),
    ("artifact", "A singular mysterious soul artifact floating above a carved pedestal inside a vast sealed vault, fine particles suspended in the air, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no writing or interface", ["art", "arr", "axs", "axsw", "axsa", "axsd", "axm", "axv", "axy", "axc", "axl", "axp", "axi", "axr", "axk"]),

    # Character powers and progression
    ("kido", "A Soul Reaper performing a complex spiritual incantation in an ancient courtyard, geometric energy seals forming in the air, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no letters or symbols resembling text", ["blhub", "kidoq", "kidot", "kidob", "kidou", "kidol", "kidox", "fctp", "fctj"]),
    ("hado", "A Bleach-style destructive Kidō spell erupting from a Soul Reaper's outstretched hand, concentrated crimson and white spiritual force cutting through a ruined stone courtyard, dynamic manga composition, precise ink linework, dramatic cel shading, no text, no numbers, no interface", ["kidop"]),
    ("kidocards", "An ancient Soul Society Kidō archive: rows of sealed spell scrolls and luminous paper talismans arranged on dark lacquer shelves, restrained silver light, close cinematic composition, Bleach anime visual language, no readable writing, no letters, no numbers, no interface", ["kidoc"]),
    ("awaken", "A lone warrior awakening a powerful spiritual form as a wave of energy lifts dust and fragments from the ground, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["awk", "awkgo"]),
    ("soul", "Two warriors facing each other across an endless mirror-like lake inside a surreal inner world, distant mountains suspended beneath a vast sky, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["soul", "sinr", "suh", "suhc", "shw", "shwc", "sgk", "sgkc", "sdg", "sdgm", "scl"]),
    ("inner", "A vast inner soul landscape of floating islands, a mirror lake and distant mountains beneath a layered sky, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no writing or interface", ["inr", "inc", "in2", "in2c", "els", "elb", "pup"]),
    ("abilities", "A warrior standing within a circular training ground as several distinct spiritual forces gather around them, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, natural restrained light, no icons or text", ["abl", "abp", "abq", "abu", "abc"]),
    ("allegiance", "Three rival spirit-world factions represented by separate distant fortresses across a broad valley, banners moving in the wind, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no insignia or writing", ["div", "dvi", "dvy"]),
    ("hollowfy", "A Soul Reaper standing in a ruined shrine as a pale Hollow mask forms beside their face, spiritual mist curling around the scene, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["hlf", "hlg"]),
    ("respec", "A lone warrior at a forked stone path inside a spirit-world forest, two contrasting trails disappearing into mist, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text or symbols", ["resp", "rspst", "rspr", "rspc", "rspx"]),

    # Endgame challenges and special panels
    ("tower", "A colossal spiral tower rising through layered clouds, ancient bridges and stairways winding toward its distant summit, tiny warriors visible for scale, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["twr", "twz", "twx", "twg", "twl"]),
    ("tower_trials", "A vast ceremonial trial chamber high inside a spirit tower, a lone challenger facing a distant captain silhouette beneath monumental pillars, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["dsp", "dsm", "dss", "dsc", "sat", "sac"]),
    ("abyss", "A seemingly bottomless abyss split by a narrow stone bridge, enormous indistinct shapes barely visible in the distant darkness, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["abr"]),
    ("judgment", "A monumental final-judgment arena with a towering open gate, suspended stone platforms and immense balanced scales, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no writing or symbols", ["fjd", "fjs", "fjq", "fjl"]),
    ("senkaimon", "A monumental Senkaimon gate opening between towering white stone pillars, bright otherworldly light spilling onto a quiet path, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text", ["skm"]),
    ("dungeonshop", "A travelling merchant's compact stall beside a dangerous dungeon entrance, rare relics displayed beneath a weathered canopy, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no writing", ["dps", "dpb"]),

    # Seasonal progression
    ("season_goals", "A vast Soul Society tournament arena at twilight, a lone black-robed swordsman standing before a monumental stone scoreboard carved with blank panels, distant pagodas and drifting mist, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, natural cold blue-gray light with restrained warm lantern highlights, no writing or numbers", ["s6l"]),
    ("renown", "A majestic Japanese spirit-world hall of honor, monumental stone steps leading to an elevated throne and a radiant silver laurel crest, tall banners and drifting clouds, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, natural colors, no writing, no numbers, no interface", ["s6p"]),
    ("catalog", "A vast Soul Society archive gallery displaying sealed scrolls, illustrated weapon records and carefully arranged artifact specimens in glass cases, refined Japanese architecture, crisp Bleach manga-inspired anime key art, no readable writing, no text, no interface", ["cat"]),
    ("espada_board", "The grand throne chamber of Las Noches, ten imposing Espada silhouettes arranged along a long white stone hall beneath immense arches, stark moonlight and restrained spiritual pressure, Bleach anime and manga visual language, no text, no numbers, no interface", ["esp"]),
    ("trade_hub", "A discreet exchange hall in the Rukongai district, two Soul Reapers meeting across a low wooden counter with sealed parcels and a katana case, atmospheric Japanese architecture, Bleach anime visual language, no readable writing, no text, no interface", ["trdhub"]),
    ("wheel", "A mysterious Urahara-style underground chamber with a large ornate wooden fortune wheel on a raised platform, paper charms and lantern-lit shelves, Bleach anime and manga visual language, no text, no numbers, no interface", ["whl"]),
    ("winter_event", "A snow-covered Seireitei courtyard at winter night, white rooftops and pine trees under falling snow, a quiet festival lantern path and distant Soul Reaper silhouettes, Bleach anime and manga visual language, no text, no numbers, no interface", ["xms"]),
    ("spirit_status", "A Soul Reaper standing in a quiet spiritual assessment chamber as layered reiatsu currents shimmer around the figure, elegant white stone and black timber architecture, Bleach anime and manga visual language, no symbols, no text, no interface", ["bst"]),
    ("admin", "A secure command office inside the Seireitei headquarters, a long dark wooden desk, sealed scrolls, a large blank planning board and orderly shelves, cinematic Bleach anime and manga visual language, no readable writing, no text, no interface", ["adm", "adw", "adu", "ads", "adc", "adl", "ada"]),


    # Newly added systems and every remaining player-facing panel family
    ("divine_forge", "A sacred swordsmith sanctuary deep beneath Seireitei, a legendary katana and rare relics suspended above an ancient forge, restrained silver spiritual light, Bleach anime game key art, no writing or interface", ["dvn", "dvc"]),
    ("catalog_detail", "A refined Soul Society archive gallery with sealed weapon records and artifact exhibits displayed in separate glass cases, Bleach anime visual language, no readable writing, no interface", ["cati", "catk", "catc", "catd", "catpost"]),
    ("rank_extra", "A monumental tournament arena with a central victory platform, empty spectator tiers and tall neutral banners, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, natural daylight, no writing or numbers", ["bf", "bfx"]),
    ("battle_extra", "A dramatic Soul Society combat arena with distant Soul Reapers preparing distinct sword and Kidō techniques across a broad stone courtyard, cinematic Bleach anime game art, no text or interface", ["bs", "bn", "ba", "bsp", "gsp", "bh", "bsty"]),
    ("dungeon_extra", "A colossal underground dungeon interior beneath a ruined shrine, ancient stone stairs descending into blue-gray mist, distant enemy silhouettes, cinematic Bleach-inspired game art, no text or interface", ["dgs"]),
    ("bag_extra", "An open Soul Society field pack with carefully arranged sealed supplies, quest tokens, tools and rare materials on a wooden table, cinematic anime game art, no labels or writing", ["bqm", "bqv", "bqt", "bqa", "bqr", "bqc", "bqx", "bqy"]),
    ("gacha_extra", "A mysterious Soul Society summoning chamber with a luminous circular altar and spirit-card silhouettes rising in the air, cinematic Bleach anime game art, no letters or numbers", ["gml", "gmv", "gmt", "gma", "gmr", "gmc", "gmx", "gmy", "gp"]),
    ("trade_hub_extra", "A discreet Rukongai exchange hall with two Soul Reapers meeting across a wooden counter, sealed parcels and a katana case, cinematic Bleach anime visual language, no text", ["trdask", "trdnew", "trdacc", "trdv", "trdgrp", "trdjoin", "trdlog", "trdadd", "trdi", "trdrm", "trdr", "trdc", "trdca", "trdok", "trdx"]),
    ("wheel_extra", "A mysterious Kisuke-style underground chamber with a large ornate wooden fortune wheel on a raised platform, paper charms and lantern-lit shelves, Bleach anime key art, no text or numbers", ["whc", "whw", "whx", "whs", "wsx"]),
    ("espada_board_extra", "The grand throne chamber of Las Noches, imposing Espada silhouettes arranged along a long white stone hall beneath immense arches, stark moonlight and restrained spiritual pressure, Bleach anime key art, no text", ["vrq", "vrh", "vrf", "vre", "bkw", "mkw"]),
    ("academy", "A traditional Soul Reaper academy courtyard, wooden training dummies, practice swords and a distant instructor beneath white stone walls and dark timber, cinematic Bleach anime game art, no text", ["acd", "acdt", "cpt"]),
    ("territory_extra", "A captured Japanese mountain fortress overlooking contested valleys, a plain banner above its stone gate and a scouting party on the distant ridge, cinematic Bleach-inspired game art, no writing", ["aid", "trc"]),
    ("craft_extra", "A detailed artisan workshop with reishi crystals, precision tools and half-finished equipment arranged across a broad workbench, polished 2D Bleach-inspired anime MMORPG environment key art, crisp manga ink contours, clean cel shading, iconic Japanese spirit-world design, no text or labels", ["crn", "crg"]),
    ("winter_event_extra", "A snow-covered Seireitei courtyard at winter night, white rooftops and pine trees under falling snow, a quiet festival lantern path and distant Soul Reaper silhouettes, Bleach anime key art, no text", ["xmq"]),
    ("character_extra", "A lone black-robed Soul Reaper standing on a high balcony above the spirit capital, a ceremonial registration desk and a quiet training courtyard in the distance, cinematic Bleach anime game art, no text", ["rgi", "zpi", "rgl"]),
    ("admin_extra", "A secure command office inside Seireitei headquarters, a long dark wooden desk, sealed scrolls, a large blank planning board and orderly shelves, cinematic Bleach anime visual language, no readable writing", ["adg", "adn", "adp", "admo", "adq", "adx", "ade", "adw_do", "adcs", "adk", "adt", "adh", "adbs", "adbc", "adbe", "adbg", "adev", "adec", "adeg", "adee", "adi", "adir", "adil", "adip", "adz", "adzl", "adzp", "apa", "apr", "aph", "apq", "apk", "apd", "apx", "apl", "bd"]),

]

STATIC: dict = {}
# Retired callback aliases are intentionally not registered panel actions. Keeping them
# here creates dead image routes that can never be invoked by the current handler registry.
_RETIRED_PANEL_CODES = {
    "bsa", "bsk", "duel", "expc", "expd", "gdu", "hra", "hrb",
    "hrp", "mra", "mrb", "mri", "s6g", "s6l", "s6p", "wb_arena",
}
for _key, _scene, _codes in _STATIC_GROUPS:
    for _c in _codes:
        if _c in _RETIRED_PANEL_CODES:
            continue
        # Each callback gets its own artwork/cache entry. Related panels share an art direction,
        # never the same generated image or Telegram file_id.
        STATIC[_c] = (f"panel:{_c}", f"{_scene}; bespoke composition for the SENKA {_c} panel, distinct focal arrangement and camera framing")

RACE_CODES = {"prof", "upg"}  # portrait of the player's own race
EVO_CODES = {"evo", "evs", "revo", "rpath"}  # that race's ascended form

# Ability detail panels resolve artwork from the actual family/type argument.
ABILITY_ART = {
    "shunpo": "a Soul Reaper using Shunpo across Seireitei rooftops, several precise afterimages trailing behind",
    "getsuga": "a black-robed Soul Reaper releasing a broad crescent Getsuga Tenshō wave from a katana",
    "cero": "an Arrancar gathering a dense crimson Cero sphere before releasing a focused beam in Hueco Mundo",
    "mask": "a Visored with a bone-white Hollow mask forming over the face, spiritual pressure curling around the shoulders",
    "hiren": "a Quincy executing Hirenkyaku over pale stone rooftops, reishi currents flowing beneath the feet",
    "arrow": "a Quincy archer drawing a luminous reishi bow, a precise spirit arrow forming at the string",
    "lblade": "a Quincy holding the Seele Schneider light blade, fine reishi particles spiralling around its edge",
    "ginto": "a Quincy arranging silver Gintō capsules as a measured spiritual technique activates",
    "devour": "a Hollow absorbing drifting spirit particles in the white desert of Hueco Mundo",
    "regen": "an Arrancar surrounded by a restrained pale regeneration aura, damaged armor reforming",
    "pesq": "an Arrancar sensing distant spiritual signatures across the white dunes of Hueco Mundo",
    "hierro": "an Arrancar bracing behind hardened spiritual skin as a sword strike meets the guard",
    "bring": "a Fullbringer awakening the soul of an ordinary keepsake, the object transforming with subtle spirit light",
    "fullbring": "a Fullbringer drawing power from a personal object in a Karakura street at twilight",
    "soul": "a warrior confronting the manifestation of their inner soul across a mirror-like inner-world lake",
    "shield": "a Quincy forming a layered reishi barrier, precise geometric light planes catching the ambient glow",
    "heal": "a restrained spiritual recovery technique in a quiet Soul Society training chamber",
    "sk_shikai": "a Shinigami releasing Shikai, a katana changing form as a controlled wave of reiatsu spreads",
    "sk_mask": "a Visored Shinigami with a Hollow mask and Shikai active, balanced sword stance",
    "blade": "a signature Zanpakutō spirit and its wielder standing in a surreal inner world",
    "rel": "an Arrancar beginning Resurrección, the released form emerging through a controlled spiritual aura",
    "gen": "a Shinigami using a precise general combat technique in a stone Seireitei courtyard",
    "bala": "an Arrancar firing a compact Bala projectile from one finger",
    "ironfist": "an Arrancar striking with a hardened Hierro fist in a ruined Las Noches courtyard",
    "vene": "a Quincy forming Blut Vene beneath the skin as a translucent defensive reishi pattern",
    "arterie": "a Quincy activating Blut Arterie, concentrated reishi flowing through the arm before a strike",
    "neg": "a towering Negación light column descending around a distant figure in Hueco Mundo",
    "garg": "a dark Garganta portal opening between the white desert and a distant spirit realm",
    "blight": "a distinct Hollow spiritual technique forming in the dark atmosphere of Hueco Mundo",
}
ABILITY_FAMILY_NAMES = {
    "shunpo": "Shunpo", "getsuga": "Getsuga", "cero": "Cero", "mask": "Hollow Mask",
    "hiren": "Hirenkyaku", "arrow": "Quincy Arrows", "lblade": "Seele Schneider", "ginto": "Gintō",
    "devour": "Hollow Devouring", "regen": "Regeneration", "pesq": "Pesquisa", "hierro": "Hierro",
    "bring": "Fullbring", "fullbring": "Fullbring", "soul": "Inner Soul", "shield": "Reishi Shield",
    "heal": "Spiritual Recovery", "sk_shikai": "Shikai", "sk_mask": "Visored Mask",
    "blade": "Zanpakutō", "rel": "Resurrección", "gen": "General Technique", "bala": "Bala",
    "ironfist": "Hierro Fist", "vene": "Blut Vene", "arterie": "Blut Arterie",
    "neg": "Negación", "garg": "Garganta", "blight": "Hollow Technique",
}

def ability_panel_spec(code: str, arg: str):
    """Return family-specific key art for ability detail and Kidō spell pages."""
    family = (arg or "").split(".", 1)[0] if code == "abt" else (arg or "")
    if code == "abk":
        branch = (arg or "").split(".", 1)[0]
        scene = ("a destructive Hadō spell exploding from a Soul Reaper's hand, a focused blast and shattered stone"
                 if branch == "had" else
                 "a Bakudō binding spell forming luminous restraints around a distant silhouette in a Soul Society courtyard")
        return f"ability:kido:{branch}", f"{scene}, Bleach anime visual language, crisp ink linework, restrained cinematic cel shading, no text, no letters, no numbers, no interface"
    if code not in {"abf", "abt"} or family not in ABILITY_ART:
        return None
    kind = ABILITY_FAMILY_NAMES.get(family, family)
    scene = ABILITY_ART[family]
    return f"ability:{family}", f"{scene}, clear visual identity for {kind}, Bleach anime and manga visual language, precise ink linework, polished cel shading, mature cinematic composition, restrained silver-gray atmosphere, no text, no letters, no numbers, no interface"


def static_specs() -> dict:
    """key -> prompt for every static panel picture."""
    return {f"panel:{code}": f"{scene}; bespoke composition for the SENKA {code} panel, distinct focal arrangement and camera framing"
            for _key, scene, codes in _STATIC_GROUPS for code in codes if code not in _RETIRED_PANEL_CODES}


def race_specs() -> dict:
    out = {f"race:{k}": v for k, v in RACE_ART.items()}
    out.update({f"evo:{k}": v for k, v in EVO_ART.items()})
    return out


def _detail_prompt(key: str, prompt: str) -> str:
    """Add category-specific art direction while preserving each catalogue entry's identity."""
    family = (key or "").split(":", 1)[0]
    detail = {
        "panel": "make this look like a finished frame from a high-budget 2D Bleach-inspired anime MMORPG cutscene, not a painting or concept-art illustration; crisp clean anime line art, flat two-step cel shading, hard-edged shadows, sharp silhouette, readable focal point and game-world identity at small Telegram size",
        "race": "full-body playable-race identity artwork for a Bleach-inspired MMORPG, distinctive faction clothing and equipment silhouette, race-specific spiritual effects, recognizable world setting",
        "evo": "full-body high-tier MMORPG progression-form artwork, evolved costume and weapon construction, unmistakable Bleach-inspired silhouette, controlled reiatsu transformation effects",
        "loc": "wide explorable MMORPG realm establishing shot, iconic Bleach-inspired architecture and terrain, readable routes and landmarks, no foreground hero, layered distant skyline",
        "dgn": "premium raid/dungeon environment art for a Bleach-inspired MMORPG, readable entrance and route depth, environmental storytelling, distinct hazards, spiritual phenomena and architecture",
        "boss": "memorable MMORPG raid-boss key art in a Bleach-inspired anime style, full body visible, unique instantly readable silhouette, detailed mask/face and armor or anatomy, intimidating scale with environmental scale cues",
        "item": "single collectible MMORPG equipment or loot illustration, centered and fully visible, accurate Bleach-inspired weapon or artifact construction, premium game inventory icon-art composition, clean silhouette",
        "art": "single unique high-rarity MMORPG divine relic, centered and fully visible, intricate Bleach-world material craftsmanship, distinct rarity identity and restrained supernatural aura",
        "ability": "one clearly readable signature combat-skill moment from a Bleach-inspired MMORPG, dynamic anime pose, recognizable technique silhouette, accurate spiritual effect shape, environment supports the gameplay fantasy",
    }.get(family, "distinctive Bleach-inspired scene with one clear focal subject and intentional cinematic composition")
    return f"{prompt}; {detail}; hand-inked anime contours, clean cel-shaded forms, crisp equipment detailing, strong silhouette readability, coherent anatomy and perspective, premium 2D anime MMORPG key art"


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
    realm_scenes = {
        'soul_society': 'Soul Society, layered Rukongai rooftops and distant white walls of Seireitei',
        'seireitei': 'Seireitei, monumental white fortress walls, tiled rooftops, watchtowers and Gotei 13 barracks',
        'rukongai': 'the outer districts of Rukongai, traditional Japanese homes and narrow dirt lanes',
        'karakura': 'Karakura Town in the World of the Living, Japanese suburban streets and school buildings at twilight',
        'hueco_mundo': 'Hueco Mundo, endless white sand dunes beneath a black sky and cold moon',
        'las_noches': 'Las Noches, immense white palace rising from the Hueco Mundo desert',
        'dangai': 'the Dangai, surreal dimensional passage between worlds, dark walls and luminous reishi current',
        'garganta_tunnel': 'inside the Garganta, torn black dimensional space with fractured white openings',
        'wandenreich': 'the hidden Wandenreich, austere white Quincy architecture beneath a dark spiritual sky',
        'silbern_palace': 'Silbern, monumental white Quincy palace and severe gothic geometry',
        'royal_palace': 'the Royal Palace above clouds, floating sacred platforms and celestial architecture',
        'soul_king': 'the Soul King Realm, sacred palace suspended above clouds and pale spiritual light',
        'valley_screams': 'the Valley of Screams, fractured dimension of floating rock and drifting spirit lights',
        'muken': 'Muken, lowest underground prison, endless black stone corridors',
        'shinigami_academy': 'the Shin’o Academy in Seireitei, traditional training halls and quiet courtyards',
        'sokyoku_hill': 'Sōkyoku Hill, towering execution ground inside Seireitei, immense stone steps',
        'forest_menos': 'the Forest of Menos beneath Hueco Mundo, colossal pale trees and distant Gillian silhouettes',
        'fake_karakura': 'Fake Karakura Town, deserted mirrored Japanese city under a storm-lit sky',
    }
    scene = realm_scenes.get(loc_id, f"{loc['en']} in the Bleach spirit realms, {desc}")
    return f"{scene}, wide establishing shot, no foreground character, cinematic Bleach anime environment key art, monumental architecture with individually readable roof tiles, gates, bridges and stone details, deep atmospheric perspective, bold manga ink linework, polished cel shading, restrained silver-gray colors, no text, no labels, no numbers, no interface"


def loc_specs() -> dict:
    from data_races import LOCATIONS
    return {f"loc:{k}": loc_prompt(k) for k in LOCATIONS}


def dungeon_prompt(dungeon_id: str) -> Optional[str]:
    from data_races import DUNGEONS
    d = DUNGEONS.get(dungeon_id)
    return (f"{d['en']}; a distinct explorable Bleach-world dungeon with a recognizable entrance, layered interior spaces, "
            "weathered stone, spiritual residue, environmental clues and a strong cinematic focal point; no generic cave scenery") if d else None


def dungeon_specs() -> dict:
    from data_races import DUNGEONS
    return {f"dgn:{k}": dungeon_prompt(k) for k in DUNGEONS}


def boss_prompt(boss_id: str) -> Optional[str]:
    from data_bosses import BOSS_BY_ID, EPITHET
    b = BOSS_BY_ID.get(boss_id)
    if not b:
        return None
    ep = EPITHET.get(b["name_en"])
    return (f"{b['name_en']}, a distinct original Bleach-world boss, {ep[1] if ep else ''}; "
            "full-body character design with unmistakable silhouette, memorable face and head shape, detailed armor, robes or creature anatomy, "
            "unique weapon or appendages where appropriate, dramatic scale against a boss-specific environment, "
            "cinematic hand-drawn anime key art, no text, no numbers, no health bars, no player characters, no interface")


def boss_specs() -> dict:
    from data_bosses import BOSSES
    return {f"boss:{b['_id']}": boss_prompt(b["_id"]) for b in BOSSES}


def item_spec(item_id: str, kind: str = "item"):
    """Stable per-catalogue-item artwork; no player-specific data is rendered."""
    if kind == "art":
        from service_drops import ART_BY_ID
        item = ART_BY_ID.get(item_id)
        if not item:
            return None
        name = item.get("name_en") or item_id
        detail = item.get("desc_en") or "rare soul artifact"
        category, rarity = "soul artifact", item.get("rarity", "legendary")
    else:
        from data_items import ALL
        item = ALL.get(item_id)
        if not item:
            return None
        name = item.get("name_en") or item_id
        detail = item.get("desc_en") or item.get("category") or "rare equipment"
        category, rarity = item.get("category", "item"), item.get("rarity", "common")
    prompt = (f"Isolated visual design of {name}, a {rarity} {category} from the Bleach-inspired Soul Society; {detail}; "
              "one object only, centered three-quarter view, complete silhouette fully inside frame, exact functional construction, "
              "fine forged metal grain, layered lacquer, leather wrapping, carved fittings, subtle wear and rarity-appropriate craftsmanship; "
              "clean controlled background with soft atmospheric depth, dramatic studio-moonlight, no text, labels, numbers or interface")
    return f"{kind}:{item_id}", prompt


def item_specs() -> dict:
    from data_items import ALL
    out = {}
    for item_id, item in ALL.items():
        spec = item_spec(item_id)
        if spec and not item.get("retired"):
            out[spec[0]] = spec[1]
    return out


def artifact_specs() -> dict:
    from service_drops import ART_BY_ID
    out = {}
    for item_id in ART_BY_ID:
        spec = item_spec(item_id, "art")
        if spec:
            out[spec[0]] = spec[1]
    return out


def ability_specs() -> dict:
    out = {f"ability:{family}": scene for family, scene in ABILITY_ART.items()}
    out["ability:kido:had"] = "A destructive Hadō spell released by a Soul Reaper, precise focused spiritual blast"
    out["ability:kido:bak"] = "A Bakudō binding spell forming intricate spiritual restraints around a distant target"
    return out


async def send_item_message(bot, chat_id: int, item_id: str, caption: str, kb=None, kind: str = "item"):
    spec = item_spec(item_id, kind)
    if not spec:
        return None
    pic = await _ensure_with_action(bot, chat_id, spec[0], spec[1])
    return await send_pic(bot, chat_id, pic, caption, kb) if pic else None


def all_specs(kind: str = "all") -> dict:
    parts = {"panel": static_specs, "race": race_specs, "loc": loc_specs, "dungeon": dungeon_specs, "boss": boss_specs, "item": item_specs, "art": artifact_specs, "ability": ability_specs}
    out = {}
    for name, fn in parts.items():
        if kind in ("all", name):
            out.update(fn())
    return out



def _fallback_panel(code: str) -> tuple:
    """Give any newly registered text panel its own stable, cached image instead of silently dropping to text."""
    if not re.fullmatch(r"[a-z0-9_]{1,24}", str(code or "")) or code in {"noop", "lang", "jchk"}:
        return None
    if code.startswith("trd"):
        scene = "a discreet Japanese spirit-world exchange hall with sealed parcels and two distant traders"
    elif code.startswith(("wh", "ws")):
        scene = "an ornate underground fortune-wheel chamber with paper charms and lantern-lit shelves"
    elif code.startswith("cat"):
        scene = "a refined Soul Society archive gallery displaying sealed weapon and artifact records"
    elif code.startswith(("ad", "ap", "bd")):
        scene = "a secure Seireitei command office with a dark wooden desk and blank planning boards"
    elif code.startswith(("bt", "bs", "bn", "ba", "du", "pa", "bf")):
        scene = "a broad Soul Society combat arena with distant Soul Reapers preparing for a duel"
    elif code.startswith(("cr", "fr", "ws")):
        scene = "a master swordsmith workshop with reishi crystals and a katana on an anvil"
    elif code.startswith(("gch", "gm", "gp")):
        scene = "a mysterious spirit summoning chamber with a luminous circular altar"
    elif code.startswith(("tr", "ter", "aid")):
        scene = "a fortified Japanese spirit-world trading post and mountain stronghold"
    else:
        scene = "a distinct atmospheric chamber in the Bleach-inspired Soul Society, with a clear visual focal point"
    prompt = f"{scene}, cinematic polished Bleach anime MMORPG key art, refined ink linework, restrained silver-gray lighting, no text, no letters, no numbers, no interface"
    return f"panel:{code}", prompt


async def pick(code: Optional[str], arg: str, uid: int) -> Optional[tuple]:
    """(key, prompt) for the panel an action code shows, or None when that panel has no picture."""
    if not code:
        return None
    try:
        dynamic_ability = ability_panel_spec(code, arg)
        if dynamic_ability:
            return dynamic_ability
        if code in STATIC:
            key, scene = STATIC[code]
            return key, scene
        if code in {"itm", "item", "dropitem"}:
            return item_spec(arg)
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
        return _fallback_panel(code)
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
    # Bump ART_REVISION whenever art direction changes; old Mongo/Telegram cache entries
    # then become stale automatically and are replaced on the next panel visit.
    return hashlib.sha1((ART_REVISION + "|" + STYLE + "|" + prompt).encode("utf8")).hexdigest()[:16]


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


async def _cf_generate(prompt: str, account: dict) -> bytes:
    import aiohttp
    model = settings.cf_image_model
    url = f"https://api.cloudflare.com/client/v4/accounts/{account['account_id']}/ai/run/{model}"
    payload = {"prompt": f"{prompt}. {STYLE}"[:2000]}
    if "flux-1-schnell" in model:
        payload["steps"] = 4
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=50)) as s:
        async with s.post(url, json=payload, headers={"Authorization": f"Bearer {account['api_token']}"}) as r:
            if r.status != 200:
                raise CFError(r.status, (await r.text())[:300])
            if (r.headers.get("content-type") or "").startswith("image/"):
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


_account_cooldowns: dict = {}
_account_cursor = 0


async def _invoke_cf_generate(prompt: str, account: dict) -> bytes:
    """Keep compatibility with legacy one-argument generators used by extensions/tests."""
    import inspect
    try:
        inspect.signature(_cf_generate).bind(prompt, account)
    except (TypeError, ValueError):
        return await _cf_generate(prompt)
    return await _cf_generate(prompt, account)


async def _generate(key: str, prompt: str, ph: str) -> Optional[Pic]:
    global _fail_streak, _account_cursor
    if time.time() < _off_until:
        return None
    meta = await col("ai_images_meta").find_one_and_update({"_id": "day:" + _day()}, {"$inc": {"n": 1}}, upsert=True, return_document=ReturnDocument.AFTER)
    if int((meta or {}).get("n", 1)) > int(settings.ai_img_daily_max):
        _trip(_next_utc_midnight() - time.time(), "daily cap reached")
        return None

    accounts = _accounts()
    if not accounts:
        return None
    now = time.time()
    available = [a for a in accounts if _account_cooldowns.get(a["account_id"], 0) <= now]
    if not available:
        retry_at = min(_account_cooldowns.get(a["account_id"], now + 60) for a in accounts)
        _trip(max(60, retry_at - now), "all Cloudflare accounts are cooling down")
        return None
    offset = _account_cursor % len(available)
    available = available[offset:] + available[:offset]
    _account_cursor = (_account_cursor + 1) % len(available)

    async with _sem:
        last_error = None
        for account in available:
            try:
                raw = await _invoke_cf_generate(_detail_prompt(key, prompt), account)
                jpg = await asyncio.to_thread(_shrink, raw)
                _fail_streak = 0
                pic = Pic(key, ph, None, jpg)
                await col("ai_images").replace_one(
                    {"_id": key},
                    {"_id": key, "ph": ph, "prompt": prompt[:500], "data": jpg, "at": int(time.time())},
                    upsert=True,
                )
                return pic
            except CFError as e:
                last_error = e
                low = e.text.lower()
                if e.status in (401, 403):
                    _account_cooldowns[account["account_id"]] = time.time() + 6 * 3600
                    log.warning("Cloudflare auth rejected; skipping account %s", account["account_id"][:8])
                elif e.status == 429 or any(word in low for word in ("neuron", "quota", "allocation", "limit")):
                    _account_cooldowns[account["account_id"]] = _next_utc_midnight()
                    log.warning("Cloudflare quota reached; trying next configured account")
                else:
                    _account_cooldowns[account["account_id"]] = time.time() + 300
                    log.warning("Cloudflare image failed for account %s: %s", account["account_id"][:8], e)
            except Exception:
                _account_cooldowns[account["account_id"]] = time.time() + 300
                _fail_streak += 1
                log.exception("AI image crashed for account %s", account["account_id"][:8])

        _fail_streak += 1
        quota_exhausted = isinstance(last_error, CFError) and (
            last_error.status == 429 or any(word in last_error.text.lower() for word in ("neuron", "quota", "allocation", "limit"))
        )
        if quota_exhausted:
            _trip(_next_utc_midnight() - time.time(), "all configured Cloudflare image accounts exhausted their quota")
        elif _fail_streak >= 3:
            _trip(600, f"all Cloudflare accounts failed ({last_error})")
        return None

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



async def _edit_panel_photo(bot, msg, pic: Pic, caption: Optional[str], kb=None):
    """Retry a photo-panel edit with MongoDB bytes when Telegram rejects a stale cached file_id."""
    kwargs = {"chat_id": msg.chat.id, "message_id": msg.message_id, "reply_markup": kb}
    try:
        return await bot.edit_message_media(InputMediaPhoto(media=pic.media(), caption=caption), **kwargs)
    except TelegramBadRequest as first_error:
        if "not modified" in str(first_error).lower() or not pic.file_id:
            raise
        full = await _db_get(pic.key, pic.ph, with_data=True)
        if not full or not full.data:
            raise
        pic.file_id, pic.data = None, full.data
        edited = await bot.edit_message_media(InputMediaPhoto(media=pic.media(), caption=caption), **kwargs)
        if edited and getattr(edited, "photo", None):
            await _remember(pic, edited.photo[-1].file_id)
        return edited


async def _ensure_with_action(bot, chat_id, key, prompt) -> Optional[Pic]:
    """Wait for the shared generation task; timeout never cancels the underlying cache fill."""
    task = asyncio.ensure_future(ensure(key, prompt, wait=max(45.0, float(settings.ai_img_wait))))
    done, _ = await asyncio.wait({task}, timeout=0.8)
    if not done:
        try:
            await bot.send_chat_action(chat_id, "upload_photo")
        except Exception:
            pass
    try:
        return await task
    except Exception:
        log.exception("panel image ensure failed for %s", key)
        return None


async def send_panel_pic(bot, chat_id, pic: Pic, text: str, kb=None):
    """Send art for every mapped panel, including panels whose text exceeds Telegram's caption limit."""
    if caption_ok(text):
        return await send_pic(bot, chat_id, pic, text, kb)
    await send_pic(bot, chat_id, pic, None, None)
    return await bot.send_message(chat_id, text, reply_markup=kb)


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
    if enabled():
        spec = await pick(code, arg, ctx.uid)
    pic = await _ensure_with_action(cb.bot, msg.chat.id, spec[0], spec[1]) if spec else None
    if not pic:
        if is_photo and not out.new:
            return await _swap_to_text(cb, out, kb)
        return False
    try:
        if out.new:
            await send_panel_pic(cb.bot, msg.chat.id, pic, out.text, kb)
        elif is_photo:
            caption = out.text if caption_ok(out.text) else None
            try:
                await _edit_panel_photo(cb.bot, msg, pic, caption, kb if caption else None)
                if caption is None:
                    await cb.bot.send_message(msg.chat.id, out.text, reply_markup=kb)
            except TelegramBadRequest as e:
                if "not modified" in str(e).lower():
                    if caption is None:
                        await cb.bot.send_message(msg.chat.id, out.text, reply_markup=kb)
                    return True
                raise
        else:
            await send_panel_pic(cb.bot, msg.chat.id, pic, out.text, kb)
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
    if not enabled() or not out.text:
        return False
    spec = await pick(code, arg, ctx.uid)
    if not spec:
        return False
    pic = await _ensure_with_action(message.bot, message.chat.id, spec[0], spec[1])
    if not pic:
        return False
    try:
        await send_panel_pic(message.bot, message.chat.id, pic, out.text, kb)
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
