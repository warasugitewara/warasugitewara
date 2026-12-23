"""いちばん下の 1 行。後ろ半分は鏡文字。

文字のままだと環境によって字形が欠けるので、図形で描いて左右を裏返す。
"""
from .svg import document, draw, measure

PLAIN, MIRRORED = "close the world,", "open the next"
SIZE = 16


def line(portfolio, theme):
    color = portfolio.colors[theme]["text-secondary"]
    left, right = measure(PLAIN, SIZE, "pixel") + SIZE / 2, measure(MIRRORED, SIZE, "pixel")
    body = draw(PLAIN, 0, 17, SIZE, color, "pixel") + (
        f'<g transform="translate({left + right:g} 0) scale(-1 1)">{draw(MIRRORED, 0, 17, SIZE, color, "pixel")}</g>'
    )
    return document(left + right, 24, body, f"{PLAIN} {MIRRORED}")
