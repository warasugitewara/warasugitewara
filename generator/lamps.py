"""サーバー前面のランプ。1 つが CT / VM 1 台で、止めてあるものは灰色。"""
from .svg import rect

# 点滅の間隔は Portfolio の room.css と同じ。
# 動きを減らす設定の人と、動かない環境では、点いたまま止まって見える
CSS = (
    "@media (prefers-reduced-motion:no-preference){"
    ".b0{animation:k 2.1s steps(1) infinite}.b1{animation:k 3.7s steps(1) -1s infinite}"
    ".b2{animation:k 5.3s steps(1) -2s infinite}}"
    "@keyframes k{0%,100%{opacity:1}46%{opacity:.35}54%{opacity:1}}"
)


def lamps(portfolio, box=(0, 0, 480, 256)):
    """box の中に全体が入っているランプだけを、部屋の座標のまま描く。"""
    x, y, w, h = box
    return "".join(
        rect(lx, ly, 3, 3, "#7dffb0" if on else "#5a5872", f' class="b{i % 4}"' if on and i % 4 < 3 else "")
        for lx, ly, on, i in portfolio.lights()
        if x <= lx <= x + w - 3 and y <= ly <= y + h - 3
    )
