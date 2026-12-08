"""Translations with English fallback, number formatting and HTML escaping."""
import html

import locale_drops
import locale_en
import locale_bleachfx
import locale_extras
import locale_fa
import locale_gotei_pack
import locale_rework
import locale_expansion
import locale_infinite
import locale_senka4

LOCALES = {"fa": {**locale_fa.TEXT, **locale_extras.FA, **locale_drops.FA, **locale_bleachfx.FA, **locale_rework.FA, **locale_gotei_pack.FA, **locale_expansion.FA, **locale_infinite.FA, **locale_senka4.FA},
           "en": {**locale_en.TEXT, **locale_extras.EN, **locale_drops.EN, **locale_bleachfx.EN, **locale_rework.EN, **locale_gotei_pack.EN, **locale_expansion.EN, **locale_infinite.EN, **locale_senka4.EN}}
_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_RLM = "\u200f"


def esc(value) -> str:
    return html.escape(str(value), quote=False)


def fnum(n, lang: str = "en") -> str:
    try:
        s = f"{int(n):,}"
    except (TypeError, ValueError):
        s = str(n)
    return s.translate(_FA).replace(",", "٬") if lang == "fa" else s


def t(lang: str, key: str, **kw) -> str:
    table = LOCALES.get(lang) or LOCALES["en"]
    text = table.get(key)
    if text is None:
        text = LOCALES["en"].get(key, key)
    if kw:
        try:
            return text.format(**kw)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def bar(cur, mx, n=10) -> str:
    k = 0 if mx <= 0 else max(0, min(n, int(round(n * cur / mx))))
    return "▰" * k + "▱" * (n - k)
