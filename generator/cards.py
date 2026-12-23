"""作品のカード。左は、その作品にあたる物を部屋の絵から切り抜いたもの。"""
from . import png
from .lamps import CSS, lamps
from .svg import clean, document, draw, fit, measure, picture, rect, wrap

GAP = 4  # 上下に足す透明な余白。README ではカードどうしの間を直接は決められない
SIZES = (20, 30, 40, 60, 120)  # 切り抜く一辺。120 をドットの整数倍で埋められる大きさだけ


def name_of(project):
    """「名前 — 説明」の形の題名は、名前だけにする。説明は tagline にある。"""
    return clean(project["title"].split(" — ")[0])


def crop_box(box, limits=(480, 256)):
    """物の全体が入る、いちばん小さい正方形。絵からはみ出すときは内側に寄せる。"""
    x, y, w, h = box
    side = next((size for size in SIZES if size >= max(w, h)), SIZES[-1])
    return tuple(
        max(0, min(round(start + length / 2 - side / 2), limit - side))
        for start, length, limit in ((x, w, limits[0]), (y, h, limits[1]))
    ) + (side, side)


def _tech(names, room, size):
    """入る分だけを並べる。途中で切れた技術名は出さない。"""
    text = ""
    for name in map(clean, names):
        longer = f"{text}, {name}" if text else name
        if measure(longer, size) > room:
            break
        text = longer
    return text


def _card(portfolio, theme, project, crops, width, title_y, first, step, size, lines, tech):
    colors, tile = portfolio.colors[theme], SIZES[-1]
    height = tile
    box = crops.get(project["id"]) or crop_box(portfolio.box_for(project))
    art = png.data_uri(png.crop(portfolio.scenes[theme], box))
    left, room = tile + 16, width - tile - 30
    name, zoom = name_of(project), tile / box[2]
    title = max(14, min(18, 17.99 * room / measure(name, 18, "pixel")))
    lit = lamps(portfolio, box)
    if lit:
        lit = f'<g transform="scale({zoom:g}) translate({-box[0]} {-box[1]})">{lit}</g>'
    out = [
        rect(0, 0, width, height, colors["surface"]),
        picture(art, 0, 0, tile, tile), lit,
        draw(fit(name, room, title, "pixel"), left, title_y, title, colors["text"], "pixel"),
    ]
    out += [draw(line, left, first + step * i, size, colors["text-secondary"]) for i, line in enumerate(lines(room))]
    if tech:
        out.append(draw(_tech(project["tech"], room, 12), left, height - 13, 12, colors["accent"]))
    edge = colors["border"]
    out.append(f'<path fill="none" stroke="{edge}" stroke-width="2" d="M1 1h{width - 2}v{height - 2}H1z"/>')
    body = f'<g transform="translate(0 {GAP})">{"".join(out)}</g>'
    return document(width, height + 2 * GAP, body, f'{name}: {clean(project["tagline"])}', CSS if lit else "")


def wide(portfolio, theme, project, crops):
    lines = lambda room: wrap(project["tagline"], room, 13, 3)
    return _card(portfolio, theme, project, crops, 416, 29, 51, 17, 13, lines, True)


def narrow(portfolio, theme, project, crops):
    lines = lambda room: wrap(project["tagline"], room, 14, 4)
    return _card(portfolio, theme, project, crops, 370, 28, 51, 18, 14, lines, False)
