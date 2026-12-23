"""いちばん上の絵。Portfolio の部屋に、名前と今の数字を重ねる。"""
from . import png
from .lamps import CSS as LAMP_CSS, lamps
from .svg import clean, document, draw, fit, measure, picture, rect, wrap

ROOM_X, ROOM_Y, ROOM_W, ROOM_H = 163, 10, 317, 240  # 窓とカーテンの右から、机と猫まで
PLAIN_X = 5       # 壁と床だけが写っている列。左側の余白はこれを引き伸ばして作る
SCREEN = (342, 96, 79, 40)  # モニターの中の、草を出す場所
GRASS = ["#1c3a52", "#2b6e5b", "#3f9f75", "#5acb92", "#7dffb0"]

CSS = LAMP_CSS + (
    "@media (prefers-reduced-motion:no-preference){.g{animation:g .4s ease-out both}}@keyframes g{from{opacity:0}}"
)


def _grass(days):
    """直近 15 週の草。1 日 1 マスで、いちばん右が今週。"""
    x, y, w, h = SCREEN
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)][-15:]
    most = max((count for week in weeks for count in week), default=0)
    out = [rect(x, y, w, h, "#10243a")]
    for column, week in enumerate(weeks):
        for row, count in enumerate(week):
            level = min(4, 1 + 4 * (count - 1) // max(most, 4)) if count else 0
            wait = f' class="g" style="animation-delay:{0.3 + column * 0.06:.2f}s"' if level else ""
            out.append(rect(x + 2.5 + column * 5, y + 3 + row * 5, 4, 4, GRASS[level], wait))
    return "".join(out)


def _room(portfolio, theme, days, x, y, scale, top=ROOM_Y):
    """部屋を (x, y) に置く。中の座標は room.json と同じ。"""
    height = ROOM_Y + ROOM_H - top
    art = png.data_uri(png.crop(portfolio.scenes[theme], (ROOM_X, top, ROOM_W, height), 3))
    return (
        f'<g transform="translate({x - ROOM_X * scale:.3f} {y - top * scale:.3f}) scale({scale:.5f})">'
        + picture(art, ROOM_X, top, ROOM_W, height, smooth=True)
        + lamps(portfolio) + (_grass(days) if days else "") + "</g>"
    )


def _stats(portfolio, x, y, column, span, line, colors, size=13):
    """2 列に並べる。column は右の列が始まる位置、span は全体の幅。"""
    out = []
    for i, (value, label) in enumerate(portfolio.stats()[:4]):
        left, base = x + i % 2 * column, y + i // 2 * line
        room = measure(value, 24, "pixel") + 7
        out.append(draw(value, left, base, 24, colors["accent"], "pixel"))
        out.append(draw(fit(clean(label), (span - column if i % 2 else column - 8) - room, size), left + room, base, size, colors["text"]))
    return "".join(out)


def _bio(portfolio):
    return [clean(part) for part in portfolio.profile["bio"].split("|")][:3]


def label(portfolio):
    facts = ", ".join(f"{value} {name}" for value, name in portfolio.stats())
    return f'{portfolio.profile["name"]}: {" / ".join(_bio(portfolio))}. {facts}'


def wide(portfolio, theme, days, fortune, note=""):
    colors, width, height = portfolio.colors[theme], 846, 320
    scale = height / ROOM_H
    left = width - ROOM_W * scale
    wall = png.data_uri(png.crop(portfolio.scenes[theme], (PLAIN_X, ROOM_Y, 1, ROOM_H), 3))
    out = [
        picture(wall, 0, 0, left + 1, height, smooth=True, stretch=True),
        _room(portfolio, theme, days, left, 0, scale),
        draw(portfolio.profile["name"], 34, 76, 60, colors["text"], "pixel"),
    ]
    out += [draw(line, 38, 108 + 23 * i, 15, colors["text-secondary"]) for i, line in enumerate(_bio(portfolio))]
    out.append(_stats(portfolio, 38, 194, 196, 384, 29, colors))
    out.append(draw(note, width - 24 - measure(note, 14, "pixel"), 32, 14, colors["text-secondary"], "pixel"))
    # 猫のせりふ。Portfolio で猫を押したときと同じ話が、日替わりで出る
    lines = wrap(fortune, 446, 13, 2)
    top, tall = 276 - 9 * len(lines), 16 + 18 * len(lines)
    out.append(rect(34, top, 474, tall, colors["surface"]))
    out.append(rect(508, top + tall / 2 - 4, 6, 8, colors["surface"]) + rect(514, top + tall / 2 - 1, 6, 5, colors["surface"]))
    out += [draw(line, 48, top + 21 + 18 * i, 13, colors["text"]) for i, line in enumerate(lines)]
    return document(width, height, "".join(out), label(portfolio), CSS)


def narrow(portfolio, theme, days, fortune, note=""):
    colors, width = portfolio.colors[theme], 390
    scale, top = width / ROOM_W, 18
    floor = (ROOM_Y + ROOM_H - top) * scale
    lines = wrap(fortune, 326, 14.5, 4)
    height = round(floor + 218 + 21 * len(lines))
    out = [
        rect(0, 0, width, height, colors["surface"]),
        _room(portfolio, theme, days, 0, 0, scale, top),
        draw(portfolio.profile["name"], 20, floor + 52, 46, colors["text"], "pixel"),
    ]
    out.append(draw(note, width - 20 - measure(note, 14, "pixel"), floor + 30, 14, colors["text-secondary"], "pixel"))
    out += [draw(line, 22, floor + 82 + 23 * i, 15.5, colors["text-secondary"]) for i, line in enumerate(_bio(portfolio))]
    out.append(_stats(portfolio, 22, floor + 162, 168, 352, 29, colors))
    out.append(rect(22, floor + 208, 4, 21 * len(lines) - 5, colors["accent"]))
    out += [draw(line, 38, floor + 220 + 21 * i, 14.5, colors["text"]) for i, line in enumerate(lines)]
    return document(width, height, "".join(out), label(portfolio), CSS)
