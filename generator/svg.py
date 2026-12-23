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


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"{extra}/>'


def document(width, height, body, label, css=""):
    label = escape(label)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}" '
        f'height="{height:g}" role="img" aria-label="{label}"><title>{label}</title>'
        + (f"<style>{css}</style>" if css else "") + body + "</svg>\n"
    )
