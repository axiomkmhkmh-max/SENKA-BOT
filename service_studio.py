"""Creation Studio backend: profile customization, outfit designs, katana designs, community gallery.

Everything here is COSMETIC and lives in NEW collections only (studio_profiles, studio_designs, studio_favorites,
studio_reports, studio_assets). It never reads-for-write or writes the `characters` / `inventories` collections, so it
cannot change stats, coins, items, IDs or any real weapon. Ownership is always decided by the Telegram-verified uid the
caller passes in; nothing the client sends is trusted for identity.

Errors are raised as StudioError(code, http_status) so the web layer can answer honestly.
"""
import io
import re
import time
import unicodedata
import uuid
from collections import defaultdict, deque

from pymongo.errors import DuplicateKeyError

from database import col

# ---- limits -----------------------------------------------------------------------------------------------------
MAX_DESIGNS_PER_KIND = 20
HISTORY_KEEP = 10
REPORTS_TO_HIDE = 5
PAGE_MAX = 24
ASSET_MAX_UPLOAD = 1_500_000      # bytes accepted from the client
ASSET_MAX_STORED = 300_000        # bytes kept after re-encoding
ASSET_MAX_SIDE = 4096             # reject absurd source dimensions (decompression-bomb guard)
ASSET_KINDS = {"avatar": (512, 512), "banner": (1200, 400)}


class StudioError(Exception):
    def __init__(self, msg: str, status: int = 400):
        super().__init__(msg)
        self.msg, self.status = msg, status


# ---- allowed values (server-side whitelist; the UI only offers these) ---------------------------------------------
# Palette follows the SENKA identity: no reds, no cyan/turquoise, no neon.
PALETTE = {
    "obsidian": "#171A20", "gunmetal": "#343B40", "palladium": "#B7B5A9",
    "moss": "#777A66", "champagne": "#C2B49A", "ash": "#D7D7D0",
}
FRAMES = ("obsidian", "palladium", "moss", "champagne")
BACKGROUNDS = ("seireitei", "hueco", "rukongai", "dangai", "none")
TITLES = ("none", "wanderer", "blade_apprentice", "night_walker", "bound_by_steel")
VISIBILITY = ("public", "private")

SKIN_LAYERS = {
    "outfit": ("shihakusho", "haori", "hakama_set", "coat", "kimono"),
    "upper": ("plain", "layered", "wrapped", "plated"),
    "lower": ("hakama", "tapered", "wrapped", "pleated"),
    "cloak": ("none", "short", "long", "hooded"),
    "mask": ("none", "half", "ritual", "veil"),
    "body_type": ("balanced", "slender", "athletic", "broad"),
    "face_shape": ("oval", "angular", "soft", "heart"),
    "eye_style": ("calm", "narrow", "sharp", "spirit"),
    "hair": ("tied", "long", "short", "flowing"),
    "makeup": ("natural", "liner", "seal", "scar"),
    "accessory": ("none", "cord", "talisman", "pendant"),
    "shoulder": ("none", "plate", "fringe", "spaulder"),
    "gloves": ("none", "wrap", "gauntlet"),
    "footwear": ("waraji", "tabi", "boots"),
    "material": ("silk", "linen", "leather", "brushed_metal"),
    "fx": ("none", "ember_dust", "ash_drift", "pale_glow"),
}
SKIN_COLOR_SLOTS = ("primary", "secondary", "trim")
SKIN_CREATOR_LAYERS = ("body_type", "face_shape", "eye_style", "hair", "makeup")

BLADE_PARTS = {
    "blade_shape": ("straight", "curved", "tapered", "wide"),
    "blade_material": ("steel", "folded_steel", "palladium", "obsidian"),
    "blade_finish": ("polished", "satin", "etched", "dark"),
    "handle_material": ("wood", "ray_skin", "leather", "bone"),
    "wrap": ("silk", "linen", "braid", "cord"),
    "handle_ornament": ("none", "menuki", "tassel", "ring"),
    "guard_shape": ("crescent", "six_point", "hollow_ring", "minimal"),
    "guard_material": ("iron", "brass", "palladium", "obsidian"),
    "guard_decoration": ("none", "engraved", "inlaid", "pierced"),
    "scabbard_material": ("lacquer", "wood", "leather", "metal"),
    "scabbard_ornament": ("none", "band", "tassel", "inlay"),
}
BLADE_COLOR_SLOTS = ("blade_color", "handle_color", "scabbard_color")
BLADE_LENGTH = (1, 5)             # discrete visual steps, purely cosmetic

KINDS = ("skin", "blade")
_NAME_RE = re.compile(r"^[\w][\w \-'’.]{1,23}$", re.UNICODE)
_BAD_CHARS = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")


# ---- tiny per-user rate limiter (process local) -----------------------------------------------------------------
_HITS: dict = defaultdict(deque)


def rate_limit(uid: int, bucket: str, max_hits: int, window: float, now=None):
    t = time.monotonic() if now is None else now
    q = _HITS[(uid, bucket)]
    while q and t - q[0] > window:
        q.popleft()
    if len(q) >= max_hits:
        raise StudioError("Too many requests. Slow down.", 429)
    q.append(t)
    if len(_HITS) > 20000:
        _HITS.clear()


# ---- validation -------------------------------------------------------------------------------------------------
def clean_text(value, *, max_len: int, min_len: int = 0, field: str = "text") -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise StudioError(f"{field} must be text.")
    v = unicodedata.normalize("NFC", _BAD_CHARS.sub("", value)).strip()
    if any(unicodedata.category(c).startswith("C") and c not in "\n" for c in v):
        raise StudioError(f"{field} contains invalid characters.")
    if len(v) > max_len or len(v) < min_len:
        raise StudioError(f"{field} must be {min_len}-{max_len} characters.")
    return v


def clean_name(value, field="Name") -> str:
    v = clean_text(value, max_len=24, min_len=2, field=field)
    if not _NAME_RE.match(v):
        raise StudioError(f"{field} may only use letters, numbers, spaces and - ' . _")
    return v


def _pick(value, allowed, field):
    if value not in allowed:
        raise StudioError(f"Invalid {field}.")
    return value


def _color(value, field):
    if value not in PALETTE:
        raise StudioError(f"Invalid colour for {field}.")
    return value


def validate_design_data(kind: str, data) -> dict:
    """Return a normalised copy of `data` or raise. Unknown keys are rejected, never silently stored."""
    if kind not in KINDS:
        raise StudioError("Unknown design kind.")
    if not isinstance(data, dict):
        raise StudioError("Design data must be an object.")
    if kind == "skin":
        layers = data.get("layers")
        colors = data.get("colors")
        if not isinstance(layers, dict) or not isinstance(colors, dict):
            raise StudioError("Skin needs layers and colors.")
        if set(data) != {"layers", "colors"}:
            raise StudioError("Skin data contains unknown entries.")
        if set(colors) != set(SKIN_COLOR_SLOTS):
            raise StudioError("Skin layers or colors are incomplete or contain unknown entries.")
        normalized_layers = dict(layers)
        legacy_keys = set(SKIN_LAYERS) - set(SKIN_CREATOR_LAYERS)
        if set(normalized_layers) == legacy_keys:
            normalized_layers.update({k: SKIN_LAYERS[k][0] for k in SKIN_CREATOR_LAYERS})
        if set(normalized_layers) != set(SKIN_LAYERS):
            raise StudioError("Skin layers or colors are incomplete or contain unknown entries.")
        return {"layers": {k: _pick(normalized_layers[k], SKIN_LAYERS[k], k) for k in SKIN_LAYERS},
                "colors": {k: _color(colors[k], k) for k in SKIN_COLOR_SLOTS}}
    parts, colors = data.get("parts"), data.get("colors")
    if not isinstance(parts, dict) or not isinstance(colors, dict):
        raise StudioError("Blade needs parts and colors.")
    if not set(data) <= {"parts", "colors", "description", "signature"}:
        raise StudioError("Blade data contains unknown entries.")
    if set(parts) != set(BLADE_PARTS) | {"blade_length"} or set(colors) != set(BLADE_COLOR_SLOTS):
        raise StudioError("Blade parts or colors are incomplete or contain unknown entries.")
    length = parts["blade_length"]
    if isinstance(length, bool) or not isinstance(length, int) or not BLADE_LENGTH[0] <= length <= BLADE_LENGTH[1]:
        raise StudioError("Invalid blade length.")
    out_parts = {k: _pick(parts[k], BLADE_PARTS[k], k) for k in BLADE_PARTS}
    out_parts["blade_length"] = length
    out = {"parts": out_parts, "colors": {k: _color(colors[k], k) for k in BLADE_COLOR_SLOTS}}
    out["description"] = clean_text(data.get("description", ""), max_len=140, field="Description")
    out["signature"] = clean_text(data.get("signature", ""), max_len=24, field="Signature")
    return out


def defaults() -> dict:
    return {"bio": "", "title": "none", "frame": "obsidian", "background": "seireitei", "avatar": False,
            "banner": False, "visibility": "public", "equipped_skin": None, "equipped_blade": None}


# ---- profile ----------------------------------------------------------------------------------------------------
async def get_profile(uid: int) -> dict:
    doc = await col("studio_profiles").find_one({"_id": uid}) or {}
    out = defaults()
    for k in out:
        if k in doc:
            out[k] = doc[k]
    return out


async def save_profile(uid: int, patch: dict) -> dict:
    if not isinstance(patch, dict):
        raise StudioError("Invalid request.")
    unknown = set(patch) - {"bio", "title", "frame", "background", "visibility"}
    if unknown:
        raise StudioError("Unknown profile field.")
    upd = {}
    if "bio" in patch:
        upd["bio"] = clean_text(patch["bio"], max_len=160, field="Biography")
    if "title" in patch:
        upd["title"] = _pick(patch["title"], TITLES, "title")
    if "frame" in patch:
        upd["frame"] = _pick(patch["frame"], FRAMES, "frame")
    if "background" in patch:
        upd["background"] = _pick(patch["background"], BACKGROUNDS, "background")
    if "visibility" in patch:
        upd["visibility"] = _pick(patch["visibility"], VISIBILITY, "visibility")
    if not upd:
        raise StudioError("Nothing to save.")
    upd["updated_at"] = time.time()
    await col("studio_profiles").update_one({"_id": uid}, {"$set": upd}, upsert=True)
    return await get_profile(uid)


async def reset_profile(uid: int) -> dict:
    """Back to defaults. Keeps designs and their counters (they are separate, owned creations)."""
    await col("studio_profiles").update_one(
        {"_id": uid}, {"$set": {**defaults(), "updated_at": time.time()}}, upsert=True)
    await col("studio_assets").delete_many({"owner": uid})
    return await get_profile(uid)


# ---- image upload -----------------------------------------------------------------------------------------------
def process_image(raw: bytes, kind: str) -> bytes:
    """Validate by decoding (not by file name or client MIME), then re-encode to WebP. Strips metadata and any
    appended payload; only PNG/JPEG/WebP are accepted."""
    if kind not in ASSET_KINDS:
        raise StudioError("Unknown asset kind.")
    if not raw or len(raw) > ASSET_MAX_UPLOAD:
        raise StudioError("Image must be between 1 byte and 1.5 MB.", 413)
    try:
        from PIL import Image, ImageOps
        Image.MAX_IMAGE_PIXELS = ASSET_MAX_SIDE * ASSET_MAX_SIDE
        probe = Image.open(io.BytesIO(raw))
        if probe.format not in ("PNG", "JPEG", "WEBP"):
            raise StudioError("Only PNG, JPEG or WebP images are allowed.", 415)
        if max(probe.size) > ASSET_MAX_SIDE:
            raise StudioError("Image dimensions are too large.", 413)
        img = Image.open(io.BytesIO(raw))
        img.load()
        img = ImageOps.exif_transpose(img).convert("RGB")
        img = ImageOps.fit(img, ASSET_KINDS[kind], method=Image.LANCZOS)
        out = io.BytesIO()
        quality = 85
        while True:
            out.seek(0)
            out.truncate()
            img.save(out, "WEBP", quality=quality)
            if out.tell() <= ASSET_MAX_STORED or quality <= 40:
                break
            quality -= 15
        if out.tell() > ASSET_MAX_STORED:
            raise StudioError("Image is too detailed to store; use a smaller one.", 413)
        return out.getvalue()
    except StudioError:
        raise
    except Exception:
        raise StudioError("That file is not a valid image.", 415)


async def save_asset(uid: int, kind: str, raw: bytes) -> dict:
    data = process_image(raw, kind)
    await col("studio_assets").update_one(
        {"_id": f"{uid}:{kind}"},
        {"$set": {"owner": uid, "kind": kind, "mime": "image/webp", "data": data, "size": len(data), "at": time.time()}},
        upsert=True)
    await col("studio_profiles").update_one({"_id": uid}, {"$set": {kind: True, "updated_at": time.time()}}, upsert=True)
    return await get_profile(uid)


async def get_asset(viewer: int, owner: int, kind: str):
    """Owner always; anyone else only while the owner's profile is public."""
    if kind not in ASSET_KINDS:
        raise StudioError("Unknown asset kind.", 404)
    if viewer != owner and (await get_profile(owner))["visibility"] != "public":
        raise StudioError("Not found.", 404)
    doc = await col("studio_assets").find_one({"_id": f"{owner}:{kind}"})
    if not doc:
        raise StudioError("Not found.", 404)
    return doc["mime"], bytes(doc["data"])


# ---- designs ----------------------------------------------------------------------------------------------------
def _public_design(d: dict, viewer: int, faved=False, creator=None) -> dict:
    return {"id": d["_id"], "kind": d["kind"], "name": d["name"], "data": d["data"], "public": bool(d.get("public")),
            "likes": int(d.get("likes", 0)), "rev": int(d.get("rev", 1)), "mine": d["owner"] == viewer,
            "favorited": bool(faved), "creator": creator, "creator_id": str(d["owner"]),
            "created_at": d.get("created_at"), "updated_at": d.get("updated_at"),
            # version list is owner-only; the stored snapshots themselves never leave the server
            "history": [{"rev": h["rev"], "name": h["name"], "at": h.get("at")} for h in d.get("history", [])]
            if d["owner"] == viewer else []}


async def _own(uid: int, design_id: str) -> dict:
    d = await col("studio_designs").find_one({"_id": str(design_id), "owner": uid})
    if not d:
        raise StudioError("Design not found.", 404)       # same answer for "missing" and "not yours"
    return d


async def _claim_slot(uid: int, kind: str):
    """Atomically take one of the user's design slots. The filter fails once the cap is reached; on a missing
    profile the upsert creates it, on a full one the upsert collides with the existing _id -> DuplicateKeyError."""
    try:
        f = f"cnt_{kind}"
        # a missing counter must count as 0 ("$lt" never matches a missing field, which would wrongly report "full")
        r = await col("studio_profiles").update_one(
            {"_id": uid, "$or": [{f: {"$exists": False}}, {f: {"$lt": MAX_DESIGNS_PER_KIND}}]},
            {"$inc": {f: 1}}, upsert=True)
    except DuplicateKeyError:
        raise StudioError(f"You can keep up to {MAX_DESIGNS_PER_KIND} {kind} designs.", 409)
    if getattr(r, "matched_count", 1) == 0 and getattr(r, "upserted_id", None) is None:
        raise StudioError(f"You can keep up to {MAX_DESIGNS_PER_KIND} {kind} designs.", 409)


async def _release_slot(uid: int, kind: str):
    await col("studio_profiles").update_one({"_id": uid, f"cnt_{kind}": {"$gt": 0}}, {"$inc": {f"cnt_{kind}": -1}})


async def create_design(uid: int, kind: str, name, data) -> dict:
    if kind not in KINDS:
        raise StudioError("Unknown design kind.")
    nm = clean_name(name)
    clean = validate_design_data(kind, data)
    await _claim_slot(uid, kind)
    now = time.time()
    doc = {"_id": uuid.uuid4().hex, "owner": uid, "kind": kind, "name": nm, "data": clean, "public": False,
           "likes": 0, "reports": 0, "hidden": False, "rev": 1, "history": [], "created_at": now, "updated_at": now}
    try:
        await col("studio_designs").insert_one(doc)
    except Exception:
        await _release_slot(uid, kind)
        raise
    return _public_design(doc, uid)


async def list_mine(uid: int) -> list:
    rows = []
    async for d in col("studio_designs").find({"owner": uid}).sort("updated_at", -1).limit(MAX_DESIGNS_PER_KIND * 2):
        rows.append(_public_design(d, uid))
    return rows


async def update_design(uid: int, design_id: str, name=None, data=None, expected_rev=None) -> dict:
    d = await _own(uid, design_id)
    if expected_rev is not None and int(expected_rev) != int(d.get("rev", 1)):
        raise StudioError("This design changed elsewhere. Reload and try again.", 409)
    upd = {"updated_at": time.time()}
    if name is not None:
        upd["name"] = clean_name(name)
    if data is not None:
        upd["data"] = validate_design_data(d["kind"], data)
    if len(upd) == 1:
        raise StudioError("Nothing to save.")
    snap = {"rev": int(d.get("rev", 1)), "name": d["name"], "data": d["data"], "at": d.get("updated_at")}
    r = await col("studio_designs").update_one(
        {"_id": d["_id"], "owner": uid, "rev": d.get("rev", 1)},
        {"$set": upd, "$inc": {"rev": 1}, "$push": {"history": {"$each": [snap], "$slice": -HISTORY_KEEP}}})
    if getattr(r, "modified_count", 1) == 0:
        raise StudioError("This design changed elsewhere. Reload and try again.", 409)
    return _public_design(await _own(uid, design_id), uid)


async def restore_version(uid: int, design_id: str, rev: int) -> dict:
    d = await _own(uid, design_id)
    snap = next((h for h in d.get("history", []) if h.get("rev") == rev), None)
    if not snap:
        raise StudioError("That version is no longer stored.", 404)
    return await update_design(uid, design_id, name=snap["name"], data=snap["data"], expected_rev=d.get("rev", 1))


async def duplicate_design(uid: int, design_id: str) -> dict:
    d = await _own(uid, design_id)
    base = d["name"][:19]
    return await create_design(uid, d["kind"], f"{base} copy", d["data"])


async def delete_design(uid: int, design_id: str):
    d = await _own(uid, design_id)
    r = await col("studio_designs").delete_one({"_id": d["_id"], "owner": uid})
    if getattr(r, "deleted_count", 1) == 0:
        raise StudioError("Design not found.", 404)       # lost a race with another delete: no double slot release
    await _release_slot(uid, d["kind"])
    field = f"equipped_{d['kind']}"
    await col("studio_profiles").update_one({"_id": uid, field: d["_id"]}, {"$set": {field: None}})
    await col("studio_favorites").delete_many({"design_id": d["_id"]})


async def equip(uid: int, design_id: str) -> dict:
    d = await _own(uid, design_id)
    await col("studio_profiles").update_one({"_id": uid}, {"$set": {f"equipped_{d['kind']}": d["_id"]}}, upsert=True)
    return await get_profile(uid)


async def unequip(uid: int, kind: str) -> dict:
    if kind not in KINDS:
        raise StudioError("Unknown design kind.")
    await col("studio_profiles").update_one({"_id": uid}, {"$set": {f"equipped_{kind}": None}}, upsert=True)
    return await get_profile(uid)


async def set_public(uid: int, design_id: str, public: bool) -> dict:
    d = await _own(uid, design_id)
    if d.get("hidden") and public:
        raise StudioError("This design was hidden by moderation.", 403)
    await col("studio_designs").update_one({"_id": d["_id"], "owner": uid}, {"$set": {"public": bool(public)}})
    return _public_design(await _own(uid, design_id), uid)


# ---- community gallery ------------------------------------------------------------------------------------------
async def gallery(viewer: int, kind: str, sort: str = "latest", q: str = "", page: int = 0, limit: int = 12) -> dict:
    if kind not in KINDS:
        raise StudioError("Unknown design kind.")
    if sort not in ("latest", "popular"):
        raise StudioError("Unknown sort.")
    limit = max(1, min(int(limit), PAGE_MAX))
    page = max(0, min(int(page), 500))
    query = {"kind": kind, "public": True, "hidden": False}
    q = clean_text(q or "", max_len=24, field="Search")
    if q:
        query["name"] = {"$regex": re.escape(q), "$options": "i"}
    key = "likes" if sort == "popular" else "updated_at"
    cur = col("studio_designs").find(query).sort(key, -1).skip(page * limit).limit(limit + 1)
    rows = [d async for d in cur]
    more = len(rows) > limit
    rows = rows[:limit]
    ids = [d["_id"] for d in rows]
    faved = set()
    if ids:
        async for f in col("studio_favorites").find({"uid": viewer, "design_id": {"$in": ids}}):
            faved.add(f["design_id"])
    names = {}
    for o in {d["owner"] for d in rows}:
        ch = await col("characters").find_one({"user_id": o}, {"name": 1})
        names[o] = (ch or {}).get("name")
    return {"items": [_public_design(d, viewer, d["_id"] in faved, names.get(d["owner"])) for d in rows],
            "page": page, "more": more}


async def favorite(uid: int, design_id: str, on: bool) -> dict:
    d = await col("studio_designs").find_one({"_id": str(design_id), "public": True, "hidden": False})
    if not d and not (on is False):
        raise StudioError("Design not found.", 404)
    fid = f"{uid}:{design_id}"
    if on:
        try:
            await col("studio_favorites").insert_one({"_id": fid, "uid": uid, "design_id": d["_id"], "at": time.time()})
        except DuplicateKeyError:
            return {"favorited": True}                    # idempotent: a second tap changes nothing
        await col("studio_designs").update_one({"_id": d["_id"]}, {"$inc": {"likes": 1}})
        return {"favorited": True}
    r = await col("studio_favorites").delete_one({"_id": fid})
    if getattr(r, "deleted_count", 0):
        await col("studio_designs").update_one({"_id": str(design_id), "likes": {"$gt": 0}}, {"$inc": {"likes": -1}})
    return {"favorited": False}


async def report(uid: int, design_id: str, reason) -> dict:
    reason = clean_text(reason, max_len=140, min_len=3, field="Reason")
    d = await col("studio_designs").find_one({"_id": str(design_id), "public": True})
    if not d:
        raise StudioError("Design not found.", 404)
    if d["owner"] == uid:
        raise StudioError("You cannot report your own design.")
    try:
        await col("studio_reports").insert_one(
            {"_id": f"{uid}:{d['_id']}", "uid": uid, "design_id": d["_id"], "reason": reason, "at": time.time()})
    except DuplicateKeyError:
        return {"reported": True}
    await col("studio_designs").update_one({"_id": d["_id"]}, {"$inc": {"reports": 1}})
    fresh = await col("studio_designs").find_one({"_id": d["_id"]})
    if fresh and fresh.get("reports", 0) >= REPORTS_TO_HIDE and not fresh.get("hidden"):
        await col("studio_designs").update_one({"_id": d["_id"]}, {"$set": {"hidden": True, "hidden_by": "reports"}})
    return {"reported": True}


async def moderate(design_id: str, hidden: bool) -> dict:
    """Owner/admin only (the web layer checks). Hides or restores a design; also clears the report count on restore."""
    upd = {"hidden": bool(hidden), "hidden_by": "admin" if hidden else None}
    if not hidden:
        upd["reports"] = 0
        await col("studio_reports").delete_many({"design_id": str(design_id)})
    r = await col("studio_designs").update_one({"_id": str(design_id)}, {"$set": upd})
    if getattr(r, "matched_count", 1) == 0:
        raise StudioError("Design not found.", 404)
    return {"hidden": bool(hidden)}


# ---- aggregate for the Mini App ---------------------------------------------------------------------------------
async def studio_state(uid: int) -> dict:
    return {"profile": await get_profile(uid), "designs": await list_mine(uid),
            "limits": {"max_per_kind": MAX_DESIGNS_PER_KIND, "history": HISTORY_KEEP},
            "catalog": {"palette": PALETTE, "frames": FRAMES, "backgrounds": BACKGROUNDS, "titles": TITLES,
                        "skin_layers": SKIN_LAYERS, "skin_colors": SKIN_COLOR_SLOTS, "blade_parts": BLADE_PARTS,
                        "blade_colors": BLADE_COLOR_SLOTS, "blade_length": BLADE_LENGTH}}


async def public_card(viewer: int, owner: int) -> dict:
    """Public profile card built from REAL character data + the owner's cosmetic profile."""
    prof = await get_profile(owner)
    if viewer != owner and prof["visibility"] != "public":
        raise StudioError("This profile is private.", 403)
    ch = await col("characters").find_one({"user_id": owner})
    if not ch:
        raise StudioError("Player not found.", 404)
    card = {"id": str(owner), "name": ch.get("name"), "race": ch.get("race"), "level": ch.get("level", 1),
            "rating": ch.get("rating", 0), "profile": {k: prof[k] for k in ("bio", "title", "frame", "background", "avatar", "banner")}}
    for slot in ("skin", "blade"):
        did = prof.get(f"equipped_{slot}")
        d = await col("studio_designs").find_one({"_id": did, "owner": owner}) if did else None
        card[f"{slot}_design"] = _public_design(d, viewer) if d else None
    return card
