"""リポジトリのカード。説明は About をそのまま使う。選び方と star・fork の出し方は org-stats と同じ。"""
from .svg import MUTED, NARROW, TEXT, WIDE_LIGHT, clean, document, draw, fit, measure, slab, wrap

GAP = 4  # 上下に足す透明な余白。README ではカードどうしの間を直接は決められない
WIDE, PHONE = (416, 22, 13, 3), (390, 22, 14, 4)  # 幅、余白、文字の大きさ、説明の行数の上限

# 16×16 の図形（org-stats から）
STAR = "M8 1.2l2.05 4.33 4.75.6-3.48 3.28.88 4.71L8 11.83l-4.2 2.29.88-4.71L1.2 6.13l4.75-.6z"
FORK = (
    "M4 1.2a2.1 2.1 0 0 1 .75 4.06V6.5c0 .55.45 1 1 1h4.5c.55 0 1-.45 1-1V5.26a2.1 2.1 0 1 1 1.5 0V6.5a2.5 2.5 0 0 1-2.5 2.5H8.75v1.74"
    "a2.1 2.1 0 1 1-1.5 0V9h-1.5a2.5 2.5 0 0 1-2.5-2.5V5.26A2.1 2.1 0 0 1 4 1.2z"
)


def _short(count):
    return str(count) if count < 1000 else f"{count / 1000:.1f}".removesuffix(".0") + "k"


def _lines(repo, width, pad, size, most):
    return wrap(repo["about"], width - 2 * pad, size, most)


def rows(repo):
    """PC 用のカードで、説明が何行になるか。"""
    return len(_lines(repo, *WIDE))


def key(repo):
    """画像の名前。"""
    return "card-" + repo["name"].lower().replace("/", "-")


def label(repo):
    return f"{repo['name']}: {repo['about']}" if repo["about"] else repo["name"]


def _facts(repo, right, base):
    """右端に、0 でない star と fork、言語を並べる。(図形, 左端) を返す。"""
    size, out, x = 12.5, [], right
    if repo["language"]:
        x -= measure(clean(repo["language"]), size)
        out.append(draw(clean(repo["language"]), x, base, size, MUTED))
        x -= 14
    for shape, count in ((FORK, repo["forks"]), (STAR, repo["stars"])):
        if count:
            x -= measure(_short(count), size, "700")
            out.append(draw(_short(count), x, base, size, TEXT, "700"))
            x -= size + 4
            out.append(f'<path fill="{MUTED}" transform="translate({x:.1f} {base - size * 0.86:.1f}) scale({size / 16:.4f})" d="{shape}"/>')
            x -= 14
    return "".join(out), x


def _card(repo, shape, density, tall):
    width, pad, size, _ = shape
    lines, name = _lines(repo, *shape), clean(repo["name"])
    height = 52 + 19 * tall if tall else 54
    base = 32 if lines else height / 2 + 6  # About が空なら名前だけを上下の中央に置く
    facts, end = _facts(repo, width - pad, base)
    letters = max(13, min(17, 16.99 * (end - pad) / measure(name, 17, "700")))
    body = (
        f'<g transform="translate(0 {GAP})">' + slab(width, height, density)
        + draw(fit(name, end - pad, letters, "700"), pad, base, letters, TEXT, "700") + facts
        + "".join(draw(line, pad, 56 + 19 * i, size, MUTED) for i, line in enumerate(lines)) + "</g>"
    )
    return document(width, height + 2 * GAP, body, label(repo))


def wide(repo, tall, density=WIDE_LIGHT):
    return _card(repo, WIDE, density, tall)


def narrow(repo):
    return _card(repo, PHONE, NARROW, len(_lines(repo, *PHONE)))
