"""いちばん下の 1 行。後ろ半分は鏡文字。

文字のままだと環境によって字形が欠けるので、図形で描いて左右を裏返す。
板が無いので、色は GitHub の薄い文字に合わせる。
"""
from .svg import document, draw, measure

PLAIN, MIRRORED = "close the world,", "open the next"
COLORS = {"dark": "#9198a1", "light": "#59636e"}
SIZE = 13


def line(theme):
    left, right = measure(PLAIN, SIZE) + SIZE / 2, measure(MIRRORED, SIZE)
    body = draw(PLAIN, 0, 14, SIZE, COLORS[theme]) + (
        f'<g transform="translate({left + right:g} 0) scale(-1 1)">{draw(MIRRORED, 0, 14, SIZE, COLORS[theme])}</g>'
    )
    return document(left + right, 20, body, f"{PLAIN} {MIRRORED}")
