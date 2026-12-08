"""Creation Studio HTTP routes (/bot-api/studio/*), served by the bot's own web server next to webapi.py.

Identity ONLY comes from Telegram's signed initData (webapi._user); no user id from the client is ever trusted.
All persistence and validation lives in service_studio."""
import json

from aiohttp import web

import service_studio as S
from config import settings
from database import col
from webapi import _user

P = "/bot-api/studio"


def _ok(**kw):
    return web.json_response({"ok": True, **kw})


def _err(e: "S.StudioError"):
    return web.json_response({"ok": False, "error": e.msg}, status=e.status)


async def _body(request) -> dict:
    try:
        data = await request.json()
    except Exception:
        raise S.StudioError("Invalid JSON.")
    if not isinstance(data, dict):
        raise S.StudioError("Invalid request.")
    return data


async def _player(request, bucket: str = "studio", hits: int = 40, window: float = 60.0):
    """Verified uid of a registered, non-banned player, with a per-user rate limit."""
    uid, _user_doc = await _user(request)
    if not await col("characters").find_one({"user_id": uid}, {"_id": 1}):
        raise web.HTTPNotFound()
    S.rate_limit(uid, bucket, hits, window)
    return uid


def guarded(fn):
    async def run(request):
        try:
            return await fn(request)
        except S.StudioError as e:
            return _err(e)
    return run


async def state(request):
    uid = await _player(request, "read", 120)
    return _ok(**await S.studio_state(uid))


async def profile_save(request):
    uid = await _player(request, "profile", 20)
    return _ok(profile=await S.save_profile(uid, await _body(request)))


async def profile_reset(request):
    uid = await _player(request, "profile", 20)
    return _ok(profile=await S.reset_profile(uid))


async def asset_upload(request):
    uid = await _player(request, "upload", 6, 300.0)
    kind = request.match_info["kind"]
    if request.content_length is None or request.content_length > S.ASSET_MAX_UPLOAD:
        raise S.StudioError("Image must be between 1 byte and 1.5 MB.", 413)
    raw = await request.content.read(S.ASSET_MAX_UPLOAD + 1)
    return _ok(profile=await S.save_asset(uid, kind, raw))


async def asset_get(request):
    uid = await _player(request, "read", 120)
    try:
        owner = int(request.match_info["owner"])
    except ValueError:
        raise S.StudioError("Not found.", 404)
    mime, data = await S.get_asset(uid, owner, request.match_info["kind"])
    return web.Response(body=data, content_type=mime, headers={"Cache-Control": "private, max-age=300",
                                                              "X-Content-Type-Options": "nosniff"})


async def design_create(request):
    uid = await _player(request, "design", 30)
    b = await _body(request)
    return _ok(design=await S.create_design(uid, b.get("kind"), b.get("name"), b.get("data")))


async def design_update(request):
    uid = await _player(request, "design", 30)
    b = await _body(request)
    return _ok(design=await S.update_design(uid, request.match_info["id"], b.get("name"), b.get("data"), b.get("rev")))


async def design_duplicate(request):
    uid = await _player(request, "design", 30)
    return _ok(design=await S.duplicate_design(uid, request.match_info["id"]))


async def design_delete(request):
    uid = await _player(request, "design", 30)
    await S.delete_design(uid, request.match_info["id"])
    return _ok()


async def design_equip(request):
    uid = await _player(request, "design", 30)
    return _ok(profile=await S.equip(uid, request.match_info["id"]))


async def design_publish(request):
    uid = await _player(request, "publish", 20)
    b = await _body(request)
    if not isinstance(b.get("public"), bool):
        raise S.StudioError("public must be true or false.")
    return _ok(design=await S.set_public(uid, request.match_info["id"], b["public"]))


async def design_restore(request):
    uid = await _player(request, "design", 30)
    b = await _body(request)
    if isinstance(b.get("rev"), bool) or not isinstance(b.get("rev"), int):
        raise S.StudioError("rev must be a number.")
    return _ok(design=await S.restore_version(uid, request.match_info["id"], b["rev"]))


async def unequip(request):
    uid = await _player(request, "design", 30)
    return _ok(profile=await S.unequip(uid, (await _body(request)).get("kind")))


async def gallery(request):
    uid = await _player(request, "gallery", 90)
    q = request.query
    try:
        page = int(q.get("page", 0))
    except ValueError:
        raise S.StudioError("Invalid page.")
    return _ok(**await S.gallery(uid, q.get("kind", "skin"), q.get("sort", "latest"), q.get("q", ""), page, 12))


async def favorite(request):
    uid = await _player(request, "social", 60)
    b = await _body(request)
    if not isinstance(b.get("on"), bool):
        raise S.StudioError("on must be true or false.")
    return _ok(**await S.favorite(uid, str(b.get("id", "")), b["on"]))


async def report(request):
    uid = await _player(request, "report", 10, 300.0)
    b = await _body(request)
    return _ok(**await S.report(uid, str(b.get("id", "")), b.get("reason")))


async def card(request):
    uid = await _player(request, "read", 120)
    try:
        owner = int(request.match_info["owner"])
    except ValueError:
        raise S.StudioError("Not found.", 404)
    return _ok(card=await S.public_card(uid, owner))


async def moderate(request):
    uid = await _player(request, "mod", 30)
    if settings.owner_id <= 0 or uid != settings.owner_id:
        raise web.HTTPForbidden()
    b = await _body(request)
    if not isinstance(b.get("hidden"), bool):
        raise S.StudioError("hidden must be true or false.")
    return _ok(**await S.moderate(str(b.get("id", "")), b["hidden"]))


def add_routes(app: web.Application):
    r = app.router
    r.add_get(P, guarded(state))
    r.add_post(P + "/profile", guarded(profile_save))
    r.add_post(P + "/profile/reset", guarded(profile_reset))
    r.add_post(P + "/asset/{kind}", guarded(asset_upload))
    r.add_get(P + "/asset/{owner}/{kind}", guarded(asset_get))
    r.add_post(P + "/designs", guarded(design_create))
    r.add_post(P + "/designs/{id}", guarded(design_update))
    r.add_post(P + "/designs/{id}/duplicate", guarded(design_duplicate))
    r.add_post(P + "/designs/{id}/delete", guarded(design_delete))
    r.add_post(P + "/designs/{id}/equip", guarded(design_equip))
    r.add_post(P + "/designs/{id}/publish", guarded(design_publish))
    r.add_post(P + "/designs/{id}/restore", guarded(design_restore))
    r.add_post(P + "/unequip", guarded(unequip))
    r.add_get(P + "/gallery", guarded(gallery))
    r.add_post(P + "/favorite", guarded(favorite))
    r.add_post(P + "/report", guarded(report))
    r.add_get(P + "/card/{owner}", guarded(card))
    r.add_post(P + "/moderate", guarded(moderate))
