"""Artifact grades: every artifact exists as Rare / Epic / Legendary / Mythic and each grade unlocks one more combat ability.
Imported by handlers_skins. Mythic-tier relics (tier 5+) keep their own hand-made powers."""
import hashlib
import sys

import data_artifacts as DA
import service_combat as SC

GRADES = ("Rare", "Epic", "Legendary", "Mythic")
FA = ("ریر", "اپیک", "لجند", "میتیک")
ICON = ("🟦", "🟪", "🟧", "🟥")
CUT = (55, 83, 96, 100)  # share of owners: 55% Rare, 28% Epic, 13% Legendary, 4% Mythic
LAD = {  # ability -> value at Rare, Epic, Legendary, Mythic
    "dodge": (.03, .05, .07, .10), "lifesteal": (.03, .05, .07, .10), "echo": (.04, .07, .10, .14),
    "pierce": (.04, .07, .10, .14), "thorns": (.05, .08, .12, .16), "mitigate": (.02, .04, .06, .08),
    "stun_p": (.05, .08, .11, .15), "open_shield": (.03, .05, .08, .12), "turn_heal": (.005, .01, .015, .02),
    "opener": (.10, .18, .26, .35),
}
LOW_HP = ((.4, .10), (.4, .16), (.4, .22), (.45, .30))
THEME = {"dmg": ("opener", "echo", "pierce", "low_hp"), "crit": ("pierce", "dodge", "echo", "stun_p"),
         "def": ("mitigate", "thorns", "open_shield", "lifesteal"), "regen": ("turn_heal", "open_shield", "lifesteal", "mitigate"),
         "xp": ("dodge", "turn_heal", "mitigate", "echo"), "drop": ("dodge", "stun_p", "pierce", "turn_heal"),
         "coin": ("open_shield", "dodge", "thorns", "turn_heal"), "hunt": ("pierce", "opener", "dodge", "echo")}


def ladder(aid):
    a = DA.ART_BY_ID[aid]
    key = max(a["bonus"], key=a["bonus"].get)
    t = THEME.get(key, THEME["dmg"])
    r = int(hashlib.sha1(aid.encode()).hexdigest()[:4], 16) % 4  # artifacts of one theme differ in order
    return t[r:] + t[:r]


def graded(aid):
    a = DA.ART_BY_ID.get(aid)
    return bool(a) and int(a.get("tier", 1)) < 5


def grade_of(uid, aid):
    n = int(hashlib.sha1(f"{uid}:{aid}".encode()).hexdigest()[:8], 16) % 100
    return next(i for i, c in enumerate(CUT) if n < c)


def _val(ab, g):
    return list(LOW_HP[g]) if ab == "low_hp" else LAD[ab][g]


def abilities(aid, g):
    return {ab: _val(ab, g) for ab in ladder(aid)[:g + 1]}


def apply(f, ex):
    m = f["mods"]
    for k, v in ex.items():
        if k == "dodge":
            m["dodge"] = m.get("dodge", 0.0) + v
        elif k == "lifesteal":
            m["artifact_lifesteal"] = max(m.get("artifact_lifesteal", 0.0), v)
        elif k == "echo":
            m["artifact_shadow_echo"] = max(m.get("artifact_shadow_echo", 0.0), v)
        elif k == "pierce":
            m["pierce"] = m.get("pierce", 0.0) + v
        elif k == "turn_heal":
            m["regen"] = m.get("regen", 0.0) + v
        elif k == "low_hp":
            m["art_low_hp"] = max(m.get("art_low_hp") or [0, 0], v, key=lambda x: x[1])
        else:  # stun_p, thorns, opener, mitigate, open_shield
            m["art_" + k] = m.get("art_" + k, 0.0) + v


_build = SC.build_player


async def build_player(ch, name=None):
    f = await _build(ch, name)
    aid = (ch or {}).get("artifact") or ""
    if graded(aid) and ch.get("user_id") is not None:
        g = grade_of(ch["user_id"], aid)
        apply(f, abilities(aid, g))
        f["art_grade"] = GRADES[g]
    return f


SC.build_player = build_player
for _m in list(sys.modules.values()):  # modules that did `from service_combat import build_player`
    if getattr(_m, "build_player", None) is _build:
        _m.build_player = build_player

_text = DA.art_bonus_text


def art_bonus_text(aid, k=1.0, lang="en"):
    out = _text(aid, k, lang)
    if graded(aid):
        i = 0 if lang == "fa" else 1
        for g in range(4):
            ab = ladder(aid)[g]
            out += f"\n{ICON[g]} {FA[g] if lang == 'fa' else GRADES[g]}: " + DA._extra_text({ab: _val(ab, g)})[i]
    return out


DA.art_bonus_text = art_bonus_text
for _m in list(sys.modules.values()):
    if getattr(_m, "art_bonus_text", None) is _text:
        _m.art_bonus_text = art_bonus_text
