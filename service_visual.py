"""SENKA visual layer: panel registry, provider abstraction, manifest and generation pipeline.
service_aiimage keeps the cache, Telegram delivery and the daily cap; this module only decides WHAT a panel looks like
and WHICH provider draws it. Env: IMAGE_PROVIDER (cloudflare|openai|none), IMAGE_API_KEY, IMAGE_MODEL, IMAGE_GENERATION_ENABLED.
Without credentials every panel keeps working from stored assets or plain text; nothing is faked."""
from __future__ import annotations
import base64, os, time
from typing import Optional

STYLE = ("premium dark anime key art, Bleach-inspired spiritual world, obsidian black, ash white, metallic silver, dark crimson, "
         "deep shadow, restrained spiritual light, cinematic lighting, detailed environment, strong composition, no text, no watermark, "
         "no turquoise, no cyan, no purple, no neon")

# key -> (scene, action codes). Every entry is a distinct piece of art; codes map panels to it.
PANELS = [
    ("inf_home", "a vast living spirit world seen from a cliff, drifting reishi, distant storms over dark regions", ["inf"]),
    ("expedition", "explorers in black robes crossing a ruined spirit bridge into fog, lanterns, hidden danger", ["ixp"]),
    ("nemesis", "a masked rival warrior mirroring the hero's stance in a cracked moonlit arena", ["inm"]),
    ("domain", "a secluded training estate with a dojo, research hall and spirit garden at night", ["idm"]),
    ("specialize", "a warrior choosing between three floating spiritual sigils in a silent shrine", ["isp"]),
    ("raid", "a colossal multi-phase raid boss towering over a coordinated squad, telegraphed crimson attack", ["ird"]),
    ("profile", "a lone Soul Reaper portrait in silver moonlight, black shihakusho, calm menace", ["prof"]),
    ("status", "a warrior surrounded by subtle spiritual pressure readings, dark hall", ["upg"]),
    ("equipment", "a stone armory with silver blades, rings and armor under crimson lanterns", ["eq"]),
    ("shikai", "a released zanpakuto erupting with controlled spiritual energy, dramatic silhouette", ["znpa"]),
    ("bankai", "a cataclysmic Bankai release tearing the sky, black and crimson spiritual pressure", ["znpb"]),
    ("resurreccion", "an Arrancar mid-Resurreccion, bone white armor and a crimson aura in a pale desert", ["hlf"]),
    ("achievements", "a hall of silver monuments engraved with victories, soft light", ["ach"]),
    ("world_boss", "an enormous world boss rising above a shattered city under a blood moon", ["bossinfo"]),
]
REGISTRY: dict = {}
for _k, _scene, _codes in PANELS:
    for _c in _codes:
        REGISTRY[_c] = (_k, _scene)


def lookup(code: Optional[str]) -> Optional[tuple]:
    return REGISTRY.get(code or "")


def specs() -> dict:
    return {k: s for k, s, _ in PANELS}


# ---- provider abstraction ----------------------------------------------------------------------------------------------
def provider_name() -> str:
    name = (os.getenv("IMAGE_PROVIDER") or "").strip().lower()
    if name:
        return name
    return "cloudflare" if os.getenv("CF_ACCOUNT_ID") and os.getenv("CF_API_TOKEN") else "none"


def generation_enabled() -> bool:
    if (os.getenv("IMAGE_GENERATION_ENABLED") or "1").strip().lower() in ("0", "false", "off"):
        return False
    p = provider_name()
    if p == "cloudflare":
        return bool(os.getenv("CF_ACCOUNT_ID") and os.getenv("CF_API_TOKEN"))
    if p == "openai":
        return bool(os.getenv("IMAGE_API_KEY"))
    return False


class ProviderError(Exception):
    def __init__(self, status: int, text: str):
        super().__init__(f"{status}: {text}")
        self.status, self.text = status, text


async def _openai(prompt: str) -> bytes:
    import aiohttp
    model = os.getenv("IMAGE_MODEL", "gpt-image-1")
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90)) as s:
        async with s.post("https://api.openai.com/v1/images/generations",
                          json={"model": model, "prompt": f"{prompt}. {STYLE}"[:3000], "size": "1024x1024"},
                          headers={"Authorization": f"Bearer {os.getenv('IMAGE_API_KEY', '')}"}) as r:
            if r.status != 200:
                raise ProviderError(r.status, (await r.text())[:300])
            data = await r.json(content_type=None)
    b64 = ((data.get("data") or [{}])[0]).get("b64_json")
    if not b64:
        raise ProviderError(200, "no image in the answer")
    return base64.b64decode(b64)


async def generate(prompt: str, cloudflare_fn) -> bytes:
    """Dispatch to the configured provider. `cloudflare_fn` is service_aiimage's existing Workers AI call."""
    if not generation_enabled():
        raise ProviderError(0, "image generation disabled or not configured")
    p = provider_name()
    if p == "cloudflare":
        return await cloudflare_fn(prompt)
    if p == "openai":
        return await _openai(prompt)
    raise ProviderError(0, f"unknown provider {p}")


# ---- manifest / pipeline ----------------------------------------------------------------------------------------------
async def manifest(all_specs: dict, cached_keys: set) -> dict:
    rows = [{"key": k, "status": "cached" if k in cached_keys else "missing"} for k in all_specs]
    return {"total": len(rows), "cached": sum(1 for r in rows if r["status"] == "cached"),
            "missing": sum(1 for r in rows if r["status"] == "missing"), "provider": provider_name(),
            "enabled": generation_enabled(), "at": int(time.time()), "rows": rows}
