"""Tests for service_studio (profile, designs, gallery, upload, ownership, limits).
In-memory fake DB; run on its own: python -m unittest test_studio"""
import _testenv  # noqa: F401  (must be first; only fakes packages that are really missing)

import copy
import io
import re
import unittest

from pymongo.errors import DuplicateKeyError

import service_studio as S


# ---- minimal fake of the Motor API surface the service uses -------------------------------------------------------
def _get(d, path):
    cur = d
    for p in path.split("."):
        if not isinstance(cur, dict) or p not in cur:
            return None
        cur = cur[p]
    return cur


def _set(d, path, val):
    parts = path.split(".")
    for p in parts[:-1]:
        d = d.setdefault(p, {})
    d[parts[-1]] = val


def _match(doc, q):
    for k, v in q.items():
        if k == "$or":
            if not any(_match(doc, sub) for sub in v):
                return False
            continue
        have = _get(doc, k)
        if isinstance(v, dict) and any(x.startswith("$") for x in v):
            for op, arg in v.items():
                if op == "$lt" and not (have is not None and have < arg):
                    return False
                if op == "$gt" and not (have is not None and have > arg):
                    return False
                if op == "$exists" and (have is not None) != arg:
                    return False
                if op == "$in" and have not in arg:
                    return False
                if op == "$regex":
                    flags = re.I if "i" in v.get("$options", "") else 0
                    if have is None or not re.search(arg, have, flags):
                        return False
        elif have != v:
            return False
    return True


class Res:
    def __init__(self, matched=0, modified=0, upserted=None, deleted=0):
        self.matched_count, self.modified_count, self.upserted_id, self.deleted_count = matched, modified, upserted, deleted


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, key, direction=1):
        self.rows.sort(key=lambda d: d.get(key) or 0, reverse=direction < 0)
        return self

    def skip(self, n):
        self.rows = self.rows[n:]
        return self

    def limit(self, n):
        self.rows = self.rows[:n]
        return self

    def __aiter__(self):
        self._it = iter(copy.deepcopy(self.rows))
        return self

    async def __anext__(self):
        try:
            return next(self._it)
        except StopIteration:
            raise StopAsyncIteration


class FakeCol:
    def __init__(self):
        self.docs = []

    def _find(self, q):
        return next((d for d in self.docs if _match(d, q)), None)

    async def find_one(self, q, proj=None):
        d = self._find(q)
        return copy.deepcopy(d) if d else None

    def find(self, q=None, proj=None):
        return Cursor([d for d in self.docs if _match(d, q or {})])

    async def insert_one(self, doc):
        if any(d["_id"] == doc["_id"] for d in self.docs):
            raise DuplicateKeyError("dup")
        self.docs.append(copy.deepcopy(doc))

    def _apply(self, d, upd):
        for k, v in (upd.get("$set") or {}).items():
            _set(d, k, copy.deepcopy(v))
        for k, v in (upd.get("$inc") or {}).items():
            _set(d, k, (_get(d, k) or 0) + v)
        for k, v in (upd.get("$push") or {}).items():
            cur = _get(d, k) or []
            items = v["$each"] if isinstance(v, dict) and "$each" in v else [v]
            cur.extend(copy.deepcopy(items))
            if isinstance(v, dict) and "$slice" in v:
                cur = cur[v["$slice"]:] if v["$slice"] < 0 else cur[:v["$slice"]]
            _set(d, k, cur)

    async def update_one(self, q, upd, upsert=False):
        d = self._find(q)
        if d is not None:
            self._apply(d, upd)
            return Res(1, 1)
        if not upsert:
            return Res(0, 0)
        if "_id" in q and any(x["_id"] == q["_id"] for x in self.docs):
            raise DuplicateKeyError("upsert collided with existing _id")   # real Mongo does the same
        new = {k: v for k, v in q.items() if not k.startswith("$") and not isinstance(v, dict)}
        self._apply(new, upd)
        self.docs.append(new)
        return Res(0, 0, upserted=new.get("_id", "x"))

    async def delete_one(self, q):
        d = self._find(q)
        if d is None:
            return Res(deleted=0)
        self.docs.remove(d)
        return Res(deleted=1)

    async def delete_many(self, q):
        gone = [d for d in self.docs if _match(d, q)]
        for d in gone:
            self.docs.remove(d)
        return Res(deleted=len(gone))


DB = {}


def fake_col(name):
    return DB.setdefault(name, FakeCol())


def skin_data(**over):
    layers = {k: v[0] for k, v in S.SKIN_LAYERS.items()}
    layers.update(over)
    return {"layers": layers, "colors": {"primary": "obsidian", "secondary": "gunmetal", "trim": "champagne"}}


def blade_data(**over):
    parts = {k: v[0] for k, v in S.BLADE_PARTS.items()}
    parts["blade_length"] = 3
    parts.update(over)
    return {"parts": parts, "colors": {"blade_color": "palladium", "handle_color": "obsidian", "scabbard_color": "gunmetal"},
            "description": "Quiet steel.", "signature": "K"}


def png_bytes(size=(64, 64), fmt="PNG"):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", size, (120, 122, 102)).save(b, fmt)
    return b.getvalue()


class StudioTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        DB.clear()
        S.col = fake_col
        S._HITS.clear()
        DB["characters"] = FakeCol()
        DB["characters"].docs.append({"user_id": 1, "name": "Ichi", "race": "shinigami", "level": 40, "coins": 999, "stats": {"str": 5}})
        DB["characters"].docs.append({"user_id": 2, "name": "Rukia", "race": "shinigami", "level": 30})

    # ---- profile ----
    async def test_profile_defaults_save_reload_reset(self):
        self.assertEqual((await S.get_profile(1))["frame"], "obsidian")
        out = await S.save_profile(1, {"bio": "  Hello  ", "frame": "moss", "visibility": "private"})
        self.assertEqual((out["bio"], out["frame"], out["visibility"]), ("Hello", "moss", "private"))
        self.assertEqual((await S.get_profile(1))["frame"], "moss")          # "reopen the app" = a fresh read
        out = await S.reset_profile(1)
        self.assertEqual((out["bio"], out["frame"], out["visibility"]), ("", "obsidian", "public"))

    async def test_profile_never_touches_gameplay_data(self):
        before = copy.deepcopy(DB["characters"].docs)
        await S.save_profile(1, {"bio": "x" * 10})
        await S.create_design(1, "skin", "Look", skin_data())
        await S.reset_profile(1)
        self.assertEqual(before, DB["characters"].docs)

    async def test_profile_rejects_bad_input(self):
        for patch in ({"frame": "crimson"}, {"title": "god"}, {"bio": "x" * 161}, {"coins": 10**9}, {"level": 999},
                      {"bio": "bad\x00char"}, {"bio": 5}, {}, "nope"):
            with self.assertRaises(S.StudioError, msg=str(patch)):
                await S.save_profile(1, patch)
        self.assertEqual((await S.get_profile(1))["bio"], "")

    async def test_bidi_and_zero_width_stripped(self):
        out = await S.save_profile(1, {"bio": "a\u202eb\u200bc"})
        self.assertEqual(out["bio"], "abc")

    # ---- designs ----
    async def test_create_list_rename_update_history_restore(self):
        d = await S.create_design(1, "blade", "Moon Fang", blade_data())
        self.assertEqual(d["rev"], 1)
        r = await S.update_design(1, d["id"], name="Moon Fang II", data=blade_data(blade_length=5))
        self.assertEqual((r["name"], r["rev"], r["data"]["parts"]["blade_length"]), ("Moon Fang II", 2, 5))
        back = await S.restore_version(1, d["id"], 1)
        self.assertEqual((back["name"], back["data"]["parts"]["blade_length"], back["rev"]), ("Moon Fang", 3, 3))
        self.assertEqual(len(await S.list_mine(1)), 1)

    async def test_history_listed_for_owner_only(self):
        d = await S.create_design(1, "skin", "Hist", skin_data())
        await S.update_design(1, d["id"], name="Hist 2")
        await S.set_public(1, d["id"], True)
        self.assertEqual([h["rev"] for h in (await S.list_mine(1))[0]["history"]], [1])
        self.assertNotIn("data", (await S.list_mine(1))[0]["history"][0])
        self.assertEqual((await S.gallery(2, "skin"))["items"][0]["history"], [])

    async def test_history_is_capped(self):
        d = await S.create_design(1, "blade", "Cap Test", blade_data())
        for i in range(15):
            await S.update_design(1, d["id"], name=f"Cap {i}")
        doc = await DB["studio_designs"].find_one({"_id": d["id"]})
        self.assertEqual(len(doc["history"]), S.HISTORY_KEEP)

    async def test_stale_revision_rejected(self):
        d = await S.create_design(1, "skin", "Stale", skin_data())
        await S.update_design(1, d["id"], name="Fresh")
        with self.assertRaises(S.StudioError) as c:
            await S.update_design(1, d["id"], name="Old", expected_rev=1)
        self.assertEqual(c.exception.status, 409)

    async def test_invalid_design_data_rejected(self):
        bad = [skin_data(cloak="cape_of_doom"),
               {"layers": skin_data()["layers"], "colors": {"primary": "red", "secondary": "gunmetal", "trim": "champagne"}},
               {"layers": skin_data()["layers"], "colors": {"primary": "#FF0000", "secondary": "gunmetal", "trim": "champagne"}},
               {"layers": {"outfit": "haori"}, "colors": skin_data()["colors"]},
               {**skin_data(), "extra": 1}]
        for b in bad:
            with self.assertRaises(S.StudioError, msg=str(b)):
                await S.create_design(1, "skin", "Bad", b)
        for kw in ({"blade_length": 0}, {"blade_length": 6}, {"blade_length": True}, {"blade_length": "3"}, {"blade_shape": "scythe"}):
            with self.assertRaises(S.StudioError, msg=str(kw)):
                await S.create_design(1, "blade", "Bad", blade_data(**kw))
        with self.assertRaises(S.StudioError):
            await S.create_design(1, "weapon", "Bad", blade_data())
        self.assertEqual(await S.list_mine(1), [])

    async def test_legacy_skin_design_gets_character_creator_defaults(self):
        data = skin_data()
        for key in S.SKIN_CREATOR_LAYERS:
            data["layers"].pop(key)
        created = await S.create_design(1, "skin", "Legacy look", data)
        for key in S.SKIN_CREATOR_LAYERS:
            self.assertEqual(created["data"]["layers"][key], S.SKIN_LAYERS[key][0])

    async def test_names_validated(self):
        for n in ("", "a", "x" * 25, "<script>", "ab\ncd", None, 5):
            with self.assertRaises(S.StudioError, msg=repr(n)):
                await S.create_design(1, "skin", n, skin_data())

    async def test_slot_cap_is_enforced_and_released(self):
        ids = []
        for i in range(S.MAX_DESIGNS_PER_KIND):
            ids.append((await S.create_design(1, "skin", f"Look {i}", skin_data()))["id"])
        with self.assertRaises(S.StudioError) as c:
            await S.create_design(1, "skin", "One too many", skin_data())
        self.assertEqual(c.exception.status, 409)
        with self.assertRaises(S.StudioError):
            await S.duplicate_design(1, ids[0])                      # duplicating also needs a slot
        await S.create_design(1, "blade", "Other kind ok", blade_data())  # cap is per kind
        await S.delete_design(1, ids[0])
        await S.create_design(1, "skin", "Fits again", skin_data())
        self.assertEqual(len([d for d in await S.list_mine(1) if d["kind"] == "skin"]), S.MAX_DESIGNS_PER_KIND)

    async def test_duplicate_and_delete(self):
        d = await S.create_design(1, "blade", "Original", blade_data())
        c = await S.duplicate_design(1, d["id"])
        self.assertNotEqual(c["id"], d["id"])
        self.assertEqual(c["name"], "Original copy")
        self.assertFalse(c["public"])
        await S.delete_design(1, d["id"])
        self.assertEqual([x["id"] for x in await S.list_mine(1)], [c["id"]])
        with self.assertRaises(S.StudioError):
            await S.delete_design(1, d["id"])                         # second delete: no double slot release
        prof = await DB["studio_profiles"].find_one({"_id": 1})
        self.assertEqual(prof["cnt_blade"], 1)

    async def test_equip_unequip_and_delete_clears_equip(self):
        d = await S.create_design(1, "skin", "Worn", skin_data())
        self.assertEqual((await S.equip(1, d["id"]))["equipped_skin"], d["id"])
        self.assertIsNone((await S.unequip(1, "skin"))["equipped_skin"])
        await S.equip(1, d["id"])
        await S.delete_design(1, d["id"])
        self.assertIsNone((await S.get_profile(1))["equipped_skin"])

    # ---- ownership / unauthorized ----
    async def test_cannot_touch_someone_elses_design(self):
        d = await S.create_design(1, "skin", "Mine", skin_data())
        for call in (S.update_design(2, d["id"], name="Stolen"), S.delete_design(2, d["id"]), S.equip(2, d["id"]),
                     S.duplicate_design(2, d["id"]), S.set_public(2, d["id"], True), S.restore_version(2, d["id"], 1)):
            with self.assertRaises(S.StudioError) as c:
                await call
            self.assertEqual(c.exception.status, 404)
        self.assertEqual((await S.list_mine(1))[0]["name"], "Mine")
        self.assertEqual(await S.list_mine(2), [])

    async def test_equipped_design_must_be_own(self):
        d = await S.create_design(1, "skin", "Mine", skin_data())
        await S.set_public(1, d["id"], True)
        with self.assertRaises(S.StudioError):
            await S.equip(2, d["id"])                                 # public is not the same as owned

    # ---- gallery ----
    async def test_gallery_only_shows_public_and_visible(self):
        a = await S.create_design(1, "blade", "Public Blade", blade_data())
        b = await S.create_design(1, "blade", "Private Blade", blade_data())
        await S.set_public(1, a["id"], True)
        g = await S.gallery(2, "blade")
        self.assertEqual([x["id"] for x in g["items"]], [a["id"]])
        self.assertEqual(g["items"][0]["creator"], "Ichi")
        self.assertFalse(g["items"][0]["mine"])
        self.assertEqual((await S.gallery(2, "skin"))["items"], [])
        self.assertNotIn(b["id"], [x["id"] for x in g["items"]])

    async def test_gallery_search_sort_pagination(self):
        for i, n in enumerate(("Alpha Fang", "Beta Fang", "Gamma Edge")):
            d = await S.create_design(1, "blade", n, blade_data())
            await S.set_public(1, d["id"], True)
        self.assertEqual({x["name"] for x in (await S.gallery(2, "blade", q="fang"))["items"]}, {"Alpha Fang", "Beta Fang"})
        self.assertEqual((await S.gallery(2, "blade", q=".*"))["items"], [])          # regex chars are escaped
        p0 = await S.gallery(2, "blade", limit=2)
        p1 = await S.gallery(2, "blade", limit=2, page=1)
        self.assertTrue(p0["more"])
        self.assertFalse(p1["more"])
        self.assertEqual(len(p0["items"]) + len(p1["items"]), 3)
        self.assertEqual(len((await S.gallery(2, "blade", limit=9999))["items"]), 3)   # limit is clamped
        with self.assertRaises(S.StudioError):
            await S.gallery(2, "blade", sort="random")

    async def test_favorite_is_idempotent(self):
        d = await S.create_design(1, "blade", "Fave", blade_data())
        await S.set_public(1, d["id"], True)
        await S.favorite(2, d["id"], True)
        await S.favorite(2, d["id"], True)                            # double tap
        self.assertEqual((await S.gallery(2, "blade"))["items"][0]["likes"], 1)
        self.assertTrue((await S.gallery(2, "blade"))["items"][0]["favorited"])
        await S.favorite(2, d["id"], False)
        await S.favorite(2, d["id"], False)
        self.assertEqual((await S.gallery(2, "blade"))["items"][0]["likes"], 0)
        with self.assertRaises(S.StudioError):
            await S.favorite(2, "nope", True)

    async def test_cannot_favorite_private_design(self):
        d = await S.create_design(1, "blade", "Hidden", blade_data())
        with self.assertRaises(S.StudioError):
            await S.favorite(2, d["id"], True)

    async def test_report_dedupes_and_auto_hides(self):
        d = await S.create_design(1, "skin", "Reported", skin_data())
        await S.set_public(1, d["id"], True)
        await S.report(2, d["id"], "stolen art")
        await S.report(2, d["id"], "stolen art")                      # same reporter again: counted once
        self.assertEqual((await DB["studio_designs"].find_one({"_id": d["id"]}))["reports"], 1)
        with self.assertRaises(S.StudioError):
            await S.report(1, d["id"], "my own")
        for uid in range(10, 10 + S.REPORTS_TO_HIDE):
            await S.report(uid, d["id"], "offensive")
        self.assertEqual((await S.gallery(3, "skin"))["items"], [])
        with self.assertRaises(S.StudioError):
            await S.set_public(1, d["id"], True)                      # owner cannot just republish a hidden design
        await S.moderate(d["id"], False)
        await S.set_public(1, d["id"], True)
        self.assertEqual(len((await S.gallery(3, "skin"))["items"]), 1)

    async def test_moderate_hide_and_missing(self):
        d = await S.create_design(1, "skin", "Mod", skin_data())
        await S.set_public(1, d["id"], True)
        await S.moderate(d["id"], True)
        self.assertEqual((await S.gallery(2, "skin"))["items"], [])
        with self.assertRaises(S.StudioError):
            await S.moderate("missing", True)

    # ---- uploads ----
    async def test_avatar_upload_valid_and_reencoded(self):
        out = await S.save_asset(1, "avatar", png_bytes((300, 200)))
        self.assertTrue(out["avatar"])
        mime, data = await S.get_asset(1, 1, "avatar")
        self.assertEqual(mime, "image/webp")
        self.assertEqual(data[:4], b"RIFF")
        from PIL import Image
        self.assertEqual(Image.open(io.BytesIO(data)).size, (512, 512))
        self.assertLessEqual(len(data), S.ASSET_MAX_STORED)

    async def test_upload_rejects_non_images_and_wrong_types(self):
        for raw in (b"", b"GIF89a....", b"<svg onload=alert(1)>", b"MZ\x90\x00exe", b"%PDF-1.4", b"x" * 100,
                    png_bytes(fmt="GIF"), png_bytes(fmt="BMP")):
            with self.assertRaises(S.StudioError, msg=raw[:12]):
                await S.save_asset(1, "avatar", raw)
        self.assertFalse((await S.get_profile(1))["avatar"])
        with self.assertRaises(S.StudioError):
            await S.save_asset(1, "wallpaper", png_bytes())

    async def test_upload_size_limit_and_payload_stripped(self):
        with self.assertRaises(S.StudioError) as c:
            await S.save_asset(1, "banner", b"\x89PNG" + b"0" * (S.ASSET_MAX_UPLOAD + 1))
        self.assertEqual(c.exception.status, 413)
        await S.save_asset(1, "banner", png_bytes((900, 300)) + b"<?php system($_GET[0]); ?>")  # appended payload
        _, data = await S.get_asset(1, 1, "banner")
        self.assertNotIn(b"<?php", data)

    async def test_asset_visibility(self):
        await S.save_asset(1, "avatar", png_bytes())
        await S.get_asset(2, 1, "avatar")                             # public profile: visible
        await S.save_profile(1, {"visibility": "private"})
        with self.assertRaises(S.StudioError):
            await S.get_asset(2, 1, "avatar")                         # private: hidden from others
        await S.get_asset(1, 1, "avatar")                             # owner still sees it

    async def test_reset_removes_assets(self):
        await S.save_asset(1, "avatar", png_bytes())
        await S.reset_profile(1)
        with self.assertRaises(S.StudioError):
            await S.get_asset(1, 1, "avatar")

    # ---- public card ----
    async def test_public_card_uses_real_data_and_respects_privacy(self):
        d = await S.create_design(1, "blade", "Signature", blade_data())
        await S.equip(1, d["id"])
        card = await S.public_card(2, 1)
        self.assertEqual((card["name"], card["level"], card["race"]), ("Ichi", 40, "shinigami"))
        self.assertEqual(card["blade_design"]["name"], "Signature")
        self.assertIsNone(card["skin_design"])
        await S.save_profile(1, {"visibility": "private"})
        with self.assertRaises(S.StudioError) as c:
            await S.public_card(2, 1)
        self.assertEqual(c.exception.status, 403)
        self.assertEqual((await S.public_card(1, 1))["name"], "Ichi")
        with self.assertRaises(S.StudioError):
            await S.public_card(1, 999)

    # ---- misc ----
    async def test_rate_limit(self):
        for _ in range(3):
            S.rate_limit(1, "x", 3, 10, now=100.0)
        with self.assertRaises(S.StudioError) as c:
            S.rate_limit(1, "x", 3, 10, now=101.0)
        self.assertEqual(c.exception.status, 429)
        S.rate_limit(1, "x", 3, 10, now=200.0)                        # window passed
        S.rate_limit(2, "x", 3, 10, now=101.0)                        # other user unaffected

    async def test_palette_has_no_red_or_cyan(self):
        import colorsys
        for name, hx in S.PALETTE.items():
            r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5))
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            hue = h * 360
            sat_ok = s < 0.25
            self.assertTrue(sat_ok or not (hue < 20 or hue > 340 or 160 < hue < 200), name)

    async def test_state_payload_shape(self):
        st = await S.studio_state(1)
        self.assertEqual(set(st), {"profile", "designs", "limits", "catalog"})
        self.assertIn("skin_layers", st["catalog"])


if __name__ == "__main__":
    unittest.main()
