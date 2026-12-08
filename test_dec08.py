import data_items as I, data_races as R, data_crafting as C, data_bosses as B, data_world as W, data_war as WR, locale_extras  # noqa
from data_dec08 import BOSSES8, DUNGEONS8, EVENTS8

assert I.DUNGEON_IDS == C.DUNGEON_IDS and set(I.DUNGEON_IDS) == set(R.DUNGEONS)
assert all(k in R.DUNGEON_ENEMIES for k in DUNGEONS8)
assert len(B.BOSS_BY_ID) == len(B.BOSSES) and B.BOSSES[-1]["name_en"] == BOSSES8[-1][0]
assert all(k in W.EVENT_KINDS and k in WR.WAR_STORY for k in EVENTS8)
print("ok", len(R.DUNGEONS), "dungeons", len(B.BOSSES), "bosses", len(W.EVENT_KINDS), "events", len(I.ALL), "items")
hp = [b["hp"] for b in B.BOSSES]
assert min(hp) == 3_000_000 and max(hp) == 550_000_000
print("hp ok")
