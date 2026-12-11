"""Level 300 / 400 / 500: three new elite wheels, race armour and relics. Imported by handlers_skins."""
import logging
import random

import data_items as DI
import data_wheels as W
import handlers_wheel as HW
import service_wheels as SW
from data_racegear import GARMENTS

# level: (fa, en, spin cost, defence, hp, dmg, relic dmg, price)
TIERS = {300: ("شاه ارواح", "Soul King", 60, 70, 0.14, 0.09, 0.11, 60000),
         400: ("فراتر از مرز", "Transcendent", 80, 85, 0.17, 0.11, 0.13, 90000),
         500: ("مطلق", "Absolute", 100, 100, 0.20, 0.13, 0.15, 130000)}


def _item(iid, cat, fa, en, d_fa, d_en, price, **kw):
    x = {"_id": iid, "item_id": iid, "category": cat, "subtype": cat, "name_fa": fa, "name_en": en,
         "desc_fa": d_fa, "desc_en": d_en, "rarity": W_RARITY, "stats": {}, "effect": None, "slot": None,
         "level_req": 1, "base_price": price, "sell_price": int(price * 0.4), "tradeable": False,
         "stack_max": 1, "special": True, **kw}
    if iid not in DI.ALL:
        DI.ITEMS.append(x)
        DI.ALL[iid] = x


W_RARITY = "Mythic"
for lv, (fa, en, cost, d, hp, dmg, rv, price) in TIERS.items():
    for race, garments in GARMENTS.items():
        g_fa, g_en = garments[0][0]
        _item(f"xa_{race}_{lv}", "armor", f"{g_fa} {fa}", f"{en} {g_en}",
              f"+{d} دفاع · +{round(hp * 100)}٪ جان · +{round(dmg * 100)}٪ آسیب · سطح {lv}",
              f"+{d} defence · +{round(hp * 100)}% hp · +{round(dmg * 100)}% dmg · level {lv}", price,
              subtype="rarmor", race=race, ra_n=0, ra_c=5, stats={"def": d}, perk={"hp": hp, "dmg": dmg},
              slot="armor", level_req=lv)
    _item(f"xr_{lv}", "relic", f"یادگار {fa}", f"{en} Relic", f"افزایش آسیب · سطح {lv}",
          f"Damage boost · level {lv}", price, level_req=lv,
          effect={"type": "relic", "kind": "dmg", "loc": None, "v": rv})
    wid = f"w_elite{lv}"
    row = (wid, "💠", f"گردونه‌ی {fa} ({lv})", f"{en} Wheel ({lv})")
    if wid not in W.WHEELS:
        W._WHEEL_LIST["elite"].append(row)
        c_fa, c_en, _ = W.CATEGORIES["elite"]
        W.WHEELS[wid] = {"id": wid, "cat": "elite", "icon": row[1], "fa": row[2], "en": row[3],
                         "cat_fa": c_fa, "cat_en": c_en, "base_cost": cost, "owner_only": False}
        W.WHEEL_IDS.append(wid)
        W.ELITE_WHEELS.add(wid)
        W.ELITE_MIN_LEVEL[wid] = lv

_spin = SW.spin
# chance of an extra tier prize by spin rarity
CHANCE = {"Legendary": 0.35, "Mythic": 0.75, "Legacy": 1.0}


async def spin(uid, wid, owner_id):
    status, res = await _spin(uid, wid, owner_id)
    lv = W.ELITE_MIN_LEVEL.get(wid, 0)
    if status != "ok" or lv not in TIERS or random.random() >= CHANCE.get(res["rarity"], 0):
        return status, res
    try:  # the spin is already paid: a failed extra must never hide the result
        ch = await SW.get_char(uid) or {}
        iid = f"xr_{lv}" if random.random() < 0.3 else f"xa_{ch.get('race')}_{lv}"
        if iid in DI.ALL and await SW.inv_add(uid, iid, 1, force=True):
            res["fa"] += f" + 🛡 {DI.ALL[iid]['name_fa']}"
            res["en"] += f" + 🛡 {DI.ALL[iid]['name_en']}"
    except Exception:
        logging.getLogger("senka.wheel").exception("tier prize failed for %s", uid)
    return status, res


SW.spin = HW.spin = spin
