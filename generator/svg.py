"""SVG の部品。README の画像からは外部フォントを読めないので、文字はすべて図形で描く。"""
import json
from functools import lru_cache
from html import escape
from pathlib import Path


@lru_cache(maxsize=None)
def _glyphs():
    return json.loads((Path(__file__).parent / "glyphs.json").read_text(encoding="utf-8"))


def clean(text):
    """輪郭を持っていない文字を落とし、空白をそろえる。"""
    known = _glyphs()["body"]
    return " ".join("".join(c if c in known else " " for c in text).split())


def measure(text, size, face="body"):
    return sum(_glyphs()[face][c][0] for c in text) * size / 1000


def draw(text, x, y, size, fill, face="body"):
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


def fit(text, room, size, face="body"):
    if measure(text, size, face) <= room:
        return text
    while text and measure(text + "…", size, face) > room:
        text = text[:-1]
    return text.rstrip() + "…"


def wrap(text, room, size, most):
    """単語の切れ目で折り返す。most 行に入らない分は … にする。"""
    lines = [""]
    for word in clean(text).split():
        trial = f"{lines[-1]} {word}".strip()
        if lines[-1] and measure(trial, size) > room:
            lines.append(word)
        else:
            lines[-1] = trial
    if len(lines) > most:
        lines = lines[:most - 1] + [" ".join(lines[most - 1:])]
    return [fit(line, room, size) for line in lines if line]


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"{extra}/>'


def picture(uri, x, y, w, h, smooth=False, stretch=False):
    style = "" if smooth else ' style="image-rendering:pixelated"'
    ratio = ' preserveAspectRatio="none"' if stretch else ""
    return f'<image href="{uri}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"{ratio}{style}/>'


def document(width, height, body, label, css=""):
    label = escape(label)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}" '
        f'height="{height:g}" role="img" aria-label="{label}"><title>{label}</title>'
        + (f"<style>{css}</style>" if css else "") + body + "</svg>\n"
    )
