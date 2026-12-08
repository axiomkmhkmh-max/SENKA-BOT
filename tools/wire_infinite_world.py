"""Surgical wiring of SENKA 3.0 into the live game.

Every edit is anchor- or AST-based and idempotent: the script may run many times and
never rewrites a large file from memory, so no function can be lost. Any missing anchor
is a hard failure, never a silent skip.
"""
from __future__ import annotations

import ast
import io
import re
import sys

CHANGED: list[str] = []
NOTES: list[str] = []


def read(path: str) -> str:
    with io.open(path, encoding="utf8") as fh:
        return fh.read()


def write(path: str, text: str) -> None:
    with io.open(path, "w", encoding="utf8", newline="\n") as fh:
        fh.write(text)
    CHANGED.append(path)


def fail(msg: str) -> None:
    print("FAIL: " + msg)
    sys.exit(1)


def skip(msg: str) -> None:
    NOTES.append("already wired: " + msg)


# ---- 1. menu button -------------------------------------------------------------------------
def patch_menu() -> None:
    path = "handlers_panels.py"
    src = read(path)
    if '("m_inf", "inf")' in src:
        return skip("menu button")
    anchor = '[("m_mnr", "mnr"), ("m_xms", "xms")]]'
    if anchor not in src:
        fail("handlers_panels.py: adventure menu anchor not found")
    src = src.replace(anchor, '[("m_mnr", "mnr"), ("m_xms", "xms")],\n            [("m_inf", "inf")]]', 1)
    write(path, src)


# ---- 2. menu label: ONE home, locale_infinite.py (merged last in i18n) -----------------------
_M_INF_LINE = re.compile(r'^\s*"m_inf"\s*:\s*"[^"\n]*",?\s*\n', re.M)


def patch_locale(path: str, label: str) -> None:
    """locale_infinite.py owns m_inf. If an older run put a copy in locale_fa/en, remove it."""
    inf = read("locale_infinite.py")
    src = read(path)
    if '"m_inf"' in inf:
        if _M_INF_LINE.search(src):
            write(path, _M_INF_LINE.sub("", src, count=1))
            NOTES.append("removed duplicate m_inf from " + path)
        return skip(path + " m_inf (owned by locale_infinite.py)")
    # locale_infinite has no label at all: add it there, to both tables
    for table, text in (("FA = {", "🌌 جهان بیکران"), ("EN = {", "🌌 Infinite World")):
        if table not in inf:
            fail("locale_infinite.py: table %s not found" % table)
        inf = inf.replace(table, table + '\n    "m_inf": "%s",' % text, 1)
    write("locale_infinite.py", inf)


# ---- 3. panel art for the Infinite World codes ----------------------------------------------
def patch_panel_art() -> None:
    path = "service_aiimage.py"
    src = read(path)
    if '"infinite"' in src:
        return skip("panel art")
    anchor = '    ("dungeonshop",'
    if anchor not in src:
        fail("service_aiimage.py: _STATIC_GROUPS tail anchor not found")
    block = (
        '    ("infinite", "a vast fractured spirit realm seen from a cliff, drifting islands and a blood-red sky, '
        'obsidian and ash tones", ["inf"]),\n'
        '    ("expedition", "a lone explorer walking into a corrupted spirit wasteland, a narrow path forking into the fog", '
        '["ixp"]),\n'
        '    ("nemesis", "a hooded rival duellist of pure shadow mirroring the viewer across a ruined courtyard, crimson eyes", '
        '["inm"]),\n'
        '    ("domain", "a private fortress estate of dark stone and silver, training grounds and a forge under a night sky", '
        '["idm"]),\n'
        '    ("specialization", "a warrior at a crossroads of four glowing paths carved into black stone, silver light", '
        '["isp"]),\n'
        '    ("iwraid", "an enormous multi-phase raid boss towering over a squad of tiny warriors, crimson spirit storm", '
        '["ird"]),\n'
    )
    src = src.replace(anchor, block + anchor, 1)
    write(path, src)


# ---- 4. SENKA 3.0 passives inside the real fighter build -------------------------------------
INJECT = '''    try:  # SENKA 3.0: Personal Domain facilities + permanent specialization (bounded, see data_infinite_world.COMBAT_MOD_CAP)
        from service_infinite_integration import player_combat_mods
        _iw = await player_combat_mods(int(ch.get("user_id") or 0))
        if _iw:
            _m = f.setdefault("mods", {})
            if _iw.get("damage"):
                _m["dmg"] = float(_m.get("dmg", 1.0)) * (1.0 + float(_iw["damage"]))
            if _iw.get("kido"):
                f["stats"]["kido"] = float(f["stats"].get("kido", 0)) * (1.0 + float(_iw["kido"]))
            if _iw.get("reiatsu"):
                f["max_re"] = int(f["max_re"] * (1.0 + float(_iw["reiatsu"])))
                f["re"] = min(f["re"], f["max_re"])
            if _iw.get("regen"):
                _m["regen"] = float(_m.get("regen", 0.0)) + float(_iw["regen"])
    except Exception:  # a broken expansion must never stop a fight from starting
        logging.getLogger("senka.combat").exception("infinite-world combat mods failed")
'''


def _last_return_line(path: str, func: str) -> tuple[ast.FunctionDef, ast.Return]:
    tree = ast.parse(read(path))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == func:
            returns = [n for n in node.body if isinstance(n, ast.Return)]
            if not returns:
                fail("%s: %s has no top-level return" % (path, func))
            return node, returns[-1]
    fail("%s: function %s not found" % (path, func))


def patch_build_player() -> None:
    path = "service_combat.py"
    src = read(path)
    if "player_combat_mods" in src:
        return skip("build_player injection")
    _node, ret = _last_return_line(path, "build_player")
    expr = ret.value
    if not isinstance(expr, ast.Name):
        fail("build_player returns an expression, not a plain name; refusing to patch blindly")
    if expr.id != "f":
        fail("build_player returns %r, expected 'f'" % expr.id)
    lines = src.splitlines(keepends=True)
    lines.insert(ret.lineno - 1, INJECT)
    src = "".join(lines)
    if not re.search(r"^import logging", src, re.M):
        hit = re.search(r"^(import |from )", src, re.M)
        src = src[:hit.start()] + "import logging\n" + src[hit.start():]
    write(path, src)


# ---- 5. scheduler: pay won raids ------------------------------------------------------------
SCHED = '''    try:  # SENKA 3.0: pay out raids that are already won (idempotent, claim-marker guarded)
        from service_infinite_integration import settle_won_raids
        await settle_won_raids()
    except Exception:
        log.exception("infinite raid settlement failed")
'''


def patch_scheduler() -> None:
    path = "scheduler.py"
    src = read(path)
    if "settle_won_raids" in src:
        return skip("scheduler")
    anchor = "    await settle_listings()\n"
    if anchor not in src:
        fail("scheduler.py: settle_listings anchor not found")
    src = src.replace(anchor, anchor + SCHED, 1)
    write(path, src)


def main() -> None:
    patch_menu()
    patch_locale("locale_fa.py", "")
    patch_locale("locale_en.py", "")
    patch_panel_art()
    patch_build_player()
    patch_scheduler()
    print("changed: " + (", ".join(sorted(set(CHANGED))) if CHANGED else "nothing"))
    for note in NOTES:
        print("  " + note)


if __name__ == "__main__":
    main()
