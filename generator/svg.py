"""SVG の部品。README の画像からは外部フォントを読めないので、文字はすべて図形で描く。"""
import gzip
import json
import re
from functools import lru_cache
from html import escape
from pathlib import Path

TEXT, MUTED = "#f1f3f7", "#a9b0bd"

# 板の濃さ。文字はどれも明るい色なので、ライトの上では濃くする
WIDE_DARK, WIDE_LIGHT, NARROW = 0.42, 0.9, 0.88


@lru_cache(maxsize=None)
def _glyphs():
    return json.loads(gzip.decompress((Path(__file__).parent / "glyphs.json.gz").read_bytes()))


def glyph(char, face="400"):
    """(送り幅, 輪郭)。1000 を文字の大きさとした座標で、上が正。"""
    return _glyphs()[face][char]


def clean(text):
    """輪郭を持っていない文字を落とし、空白をそろえる。"""
    known = _glyphs()["400"]
    return " ".join("".join(c if c in known else " " for c in text).split())


def measure(text, size, face="400"):
    return sum(_glyphs()[face][c][0] for c in text) * size / 1000


def draw(text, x, y, size, fill, face="400"):
    """(x, y) はベースラインの左端。"""
    scale, pen, parts = size / 1000, 0, []
    for char in text:
        advance, path = _glyphs()[face][char]
        if path:
            parts.append(f'<path transform="translate({pen} 0)" d="{path}"/>')
        pen += advance
    return (
        f'<g fill="{fill}" transform="translate({x:.2f} {y:.2f}) scale({scale:.5f} {-scale:.5f})">'
        + "".join(parts) + "</g>"
    )


def fit(text, room, size, face="400"):
    if measure(text, size, face) <= room:
        return text
    while text and measure(text + "…", size, face) > room:
        text = text[:-1]
    return text.rstrip() + "…"


def wrap(text, room, size, most):
    """幅で折り返す。英単語の途中と、句読点の前では切らない。most 行に入らない分は … にする。"""
    lines, line = [], ""
    for piece in re.findall(r"[!-~]+|\s+|[^\s!-~][、。，．」』）・ー]*", clean(text)):
        if line and measure((line + piece).rstrip(), size) > room:
            lines.append(line.rstrip())
            line = ""
        line += piece if line else piece.lstrip()
    if line.strip():
        lines.append(line.rstrip())
    if len(lines) > most:
        lines = lines[:most - 1] + ["".join(lines[most - 1:])]
    return [fit(line, room, size) for line in lines]


def slab(width, height, density):
    """板。黒を薄く敷いて、GitHub の地の色を透かす。"""
    return (
        f'<rect width="{width:g}" height="{height:g}" rx="8" fill="#000" fill-opacity="{density}"/>'
        f'<rect x=".5" y=".5" width="{width - 1:g}" height="{height - 1:g}" rx="7.5" fill="none" stroke="#fff" stroke-opacity=".1"/>'
    )


@lru_cache(maxsize=None)
def _icons():
    return json.loads((Path(__file__).parent / "icons.json").read_text(encoding="utf-8"))


def _sinks(color):
    """板の黒に沈んで見えない色か（コントラスト比 3 未満）。"""
    parts = [int(color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue < 0.1


STEAM = (
    "@media (prefers-reduced-motion:no-preference){.s{animation:s 3.2s ease-in-out infinite}}"
    "@keyframes s{0%{opacity:0;transform:translateY(1.6px)}45%{opacity:1}100%{opacity:0;transform:translateY(-1.6px)}}"
)


def icon(language, x, y, size):
    """言語のアイコン。icons.json に無い言語は頭文字にする。"""
    if language not in _icons():
        mark = clean(language)[:1].upper()
        letter = size * 0.9
        return draw(mark, x + (size - measure(mark, letter, "700")) / 2, y + size * 0.82, letter, MUTED, "700")
    color, path, *steam = _icons()[language]
    puffs = "".join(f'<path class="s" style="animation-delay:{-1.3 * i:.1f}s" d="{puff}"/>' for i, puff in enumerate(steam))
    return (
        f'<g fill="{TEXT if _sinks(color) else "#" + color}" transform="translate({x:.2f} {y:.2f}) scale({size / 24:.4f})">'
        f'<path d="{path}"/>{puffs}</g>'
    )


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"{extra}/>'


def document(width, height, body, label, css=""):
    label = escape(label)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}" '
        f'height="{height:g}" role="img" aria-label="{label}"><title>{label}</title>'
        + (f"<style>{css}</style>" if css else "") + body + "</svg>\n"
    )
