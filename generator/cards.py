"""作品のカード。題名と 1 行の説明、おもな技術だけ。"""
from .svg import MUTED, NARROW, TEXT, WIDE_LIGHT, clean, document, draw, fit, measure, slab, wrap

GAP = 4  # 上下に足す透明な余白。README ではカードどうしの間を直接は決められない


def name_of(project):
    """「名前 — 説明」の形の題名は、名前だけにする。説明は tagline にある。"""
    return clean(project["title"].split(" — ")[0])


def _card(project, width, pad, size, most, density, rows=None):
    name, tech = name_of(project), clean(project["tech"][0])
    lines = wrap(project["tagline"], width - 2 * pad, size, most)
    height = 52 + 19 * (rows or len(lines))
    room = width - 2 * pad - measure(tech, 12.5) - 16
    body = (
        f'<g transform="translate(0 {GAP})">' + slab(width, height, density)
        + draw(fit(name, room, 17, "700"), pad, 32, 17, TEXT, "700")
        + draw(tech, width - pad - measure(tech, 12.5), 32, 12.5, MUTED)
        + "".join(draw(line, pad, 56 + 19 * i, size, MUTED) for i, line in enumerate(lines)) + "</g>"
    )
    return document(width, height + 2 * GAP, body, f'{name}: {clean(project["tagline"])}')


def wide(project, density=WIDE_LIGHT):
    return _card(project, 416, 22, 13, 2, density, rows=2)  # 左右の高さをそろえる


def narrow(project):
    return _card(project, 390, 22, 14, 3, NARROW)
