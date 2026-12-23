"""いちばん下の 2 行。下の行は、普通の文字を行ごと左右に裏返したもの。

板が無いので、色は GitHub の薄い文字に合わせる。
"""
from .svg import document, draw, measure, rect

PLAIN, MIRRORED = "close the world,", "open the nExt."
COLORS = {"dark": "#9198a1", "light": "#59636e"}
SIZE = 13


def line(theme):
    color, width, turned = COLORS[theme], measure(PLAIN, SIZE), measure(MIRRORED, SIZE)
    cursor = measure(" ", SIZE)
    body = (
        draw(PLAIN, 0, 14, SIZE, color)
        + f'<g transform="translate({turned:g} 0) scale(-1 1)">{draw(MIRRORED, 0, 36, SIZE, color)}</g>'
        + rect(round(width - cursor, 2), 29, round(cursor, 2), 7, color)
    )
    return document(width, 42, body, f"{PLAIN} {MIRRORED.rstrip('.')}")
