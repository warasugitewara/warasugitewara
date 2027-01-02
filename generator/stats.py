"""1 年の動きと、言語の比率を 1 枚に描く。

草そのものはプロフィールのすぐ下に GitHub が出すので、ここでは直近 7 日の合計を線にして波を見せる。
"""
from datetime import date, datetime

from .svg import MUTED, NARROW, STEAM, TEXT, WIDE_LIGHT, clean, document, draw, fit, glyph, icon, measure, rect, slab

CYCLE = 15  # 数字が回る間隔と、線に光が流れる間隔（秒）。画面の外でも動きは進むので、後から見た人のために繰り返す
PITCH = 1.2  # 回る数字の縦の間隔（文字の大きさに対する比）
CSS = (
    "@media (prefers-reduced-motion:no-preference){"
    ".l{stroke-dasharray:1;animation:l 1.6s ease-out both}.f{animation:f .8s 1s ease-out both}"
    ".r{transform-box:fill-box;transform-origin:0 50%;animation:r .9s cubic-bezier(.2,.8,.2,1) both}"
    f".n{{animation:n {CYCLE}s infinite both}}.g{{stroke-dasharray:.05 1;animation:g {CYCLE}s linear 5s infinite both}}"
    ".h{animation:h 4s ease-in-out 2s infinite both}.d{animation:f .2s ease-out both}}"
    "@keyframes l{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}@keyframes f{from{opacity:0}}@keyframes r{from{transform:scaleX(0)}}"
    "@keyframes g{0%{stroke-dashoffset:.05;opacity:.65}20%,100%{stroke-dashoffset:-1;opacity:.65}}@keyframes h{0%,100%{opacity:0}50%{opacity:.4}}"
) + STEAM
LAP = 30  # 連続日数のます目の数。埋まったら 1 個目に戻り、次の色で塗り重ねる
LAPS = (  # 2〜12 周目の色。1 周目は accent で、12 色を使い切ったら accent に戻る。隣の周と見分けやすい順
    "#9d7ce2", "#fea082", "#159fd3", "#b6b62e", "#db6689", "#b5ccff",
    "#25ac69", "#ef93e5", "#88fbae", "#d07a00", "#00d3cd",
)
PHRASE = ("contributions", "in the last year")


def weekly(days):
    """[(日付, その日までの 7 日の合計)]。"""
    counts = [count for _, count in days]
    return [(date.fromisoformat(days[i][0]), sum(counts[i - 6:i + 1])) for i in range(6, len(days))]


def _notes(stats):
    kept = stats["languages"]
    day = date.fromisoformat(kept["date"])
    scope = "Languages: private and org repos included" if kept["scope"] == "all" else "Languages: public repos only"
    if kept["date"] != stats["today"]:  # 新しくできなかった日は、いつの数字かを書く
        scope = f"Languages as of {day:%b} {day.day}, " + ("private and org included" if kept["scope"] == "all" else "public only")
    updated = datetime.fromisoformat(stats["updated"])
    return [
        f"{scope}.",
        f"Last updated {updated:%b} {updated.day}, {updated:%H:%M} JST.",
        f"Updates daily around {stats['update_times']} JST",
    ]


def _trend(stats, accent, x, y, w, h, every):
    """y は底の線の位置。目盛りの代わりに、いちばん高いところの値だけを書く。"""
    points = weekly(stats["days"])
    top = max(value for _, value in points) or 1
    at = lambda i: (x + i * w / (len(points) - 1), y - points[i][1] * h / top)
    line = "L".join("%.1f %.1f" % at(i) for i in range(len(points)))
    peak = max(range(len(points)), key=lambda i: points[i][1])
    px, py = at(peak)
    note = f"{top} in 7 days"
    span = measure(note, 12)
    side = px + 9 if px + 9 + span <= x + w else px - 9 - span
    out = [
        rect(x, y, w, 1, "#fff", ' fill-opacity=".16"'),
        f'<path class="f" fill="{accent}" fill-opacity=".14" d="M{x:g} {y:g}L{line}L{x + w:g} {y:g}Z"/>',
        f'<path class="l" pathLength="1" fill="none" stroke="{accent}" stroke-width="2" stroke-linejoin="round" d="M{line}"/>',
        # 動かさない環境では、光もにじみも見えない（opacity 0 のまま）
        f'<path class="g" opacity="0" pathLength="1" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round" d="M{line}"/>',
        f'<circle class="h" opacity="0" cx="{px:.1f}" cy="{py:.1f}" r="7" fill="{accent}"/>',
        f'<circle class="f" cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{accent}"/>',
        draw(note, side, py + 4, 12, TEXT),
    ]
    months = [i for i, (day, _) in enumerate(points) if day.day == 1]
    for i in months[::every]:
        left = at(i)[0]
        text = points[i][0].strftime("%b")
        if left + measure(text, 12) <= x + w:
            out.append(draw(text, left, y + 18, 12, MUTED))
    return "".join(out)


def _rows(stats):
    """[(名前, 比率, 言語か)]。6 番目からは Other にまとめて、最後に置く。"""
    kept = stats["languages"]
    other = [("Other", kept["other"], False)] if kept.get("other") else []
    return [(name, share, True) for name, share in kept["rows"]] + other


def _languages(stats, accent, x, y, w, pitch):
    """Other のバーも同じ縮尺。言語ではないので、アイコンは付けず灰色にする。"""
    rows, mark = _rows(stats), 22
    most = max((share for _, share, _ in rows), default=1)
    out, left, room = [], x + mark + 12, w - mark - 12
    for i, (name, share, known) in enumerate(rows):
        base, value = y + i * pitch, f"{share:.1f}%"
        if known:
            out.append(icon(name, x, base - 11.5, mark))
        out.append(draw(fit(clean(name), room - 56, 14), left, base, 14, TEXT if known else MUTED))
        out.append(draw(value, x + w - measure(value, 14), base, 14, MUTED))
        out.append(rect(left, base + 7, room, 4, "#fff", ' rx="2" fill-opacity=".12"'))
        delay = f' rx="2" class="r" style="animation-delay:{0.2 + 0.08 * i:.2f}s"'
        out.append(rect(left, base + 7, max(4, room * share / most), 4, accent if known else MUTED, delay))
    return "".join(out)


def _digits(total, x, y, size, fill):
    """桁ごとに 0〜9 をひと回りさせて、同じ数字に戻す。動かないときは、はじめから正しい数が見えている。"""
    drop, out, at = size * PITCH, [], x
    used = "".join(f'<path id="n{c}" d="{glyph(c, "700")[1]}"/>' for c in "0123456789")
    for char in total:
        if char.isdigit():
            delay = 0.12 * sum(done.isdigit() for done in total[:len(out)])
            strip = "".join(
                f'<use href="#n{(int(char) + k) % 10}" transform="translate(0 {-k * drop:.1f}) scale({size / 1000:g} {-size / 1000:g})"/>'
                for k in range(11)
            )
            out.append(f'<g transform="translate({at:.2f} {y:g})"><g class="n" style="animation-delay:{delay:.2f}s">{strip}</g></g>')
        else:
            out.append(draw(char, at, y, size, fill, "700"))
        at += measure(char, size, "700")
    turn = f"@keyframes n{{0%{{transform:none;animation-timing-function:cubic-bezier(.3,.1,.1,1)}}{160 / CYCLE:.2f}%,100%{{transform:translateY({10 * drop:.1f}px)}}}}"
    band = rect(x, y - size * 0.85, at - x, size * 1.1, "#fff")
    return (
        f'<defs>{used}<clipPath id="c">{band}</clipPath></defs><style>{turn}</style>'
        f'<g clip-path="url(#c)" fill="{fill}">{"".join(out)}</g>'
    )


def _total(stats, accent, x, y, size, stacked):
    total = f'{stats["total"]:,}'
    at = x + measure(total, size, "700") + 11
    if stacked:
        phrase = draw(PHRASE[0], at, y - 17, 14, TEXT) + draw(PHRASE[1], at, y, 14, TEXT)
    else:
        phrase = draw(" ".join(PHRASE), at, y, 14, TEXT)
    return _digits(total, x - 1, y, size, accent) + phrase


def _streak(stats, accent, x, y, w, size):
    """左に今の連続日数、右に最長。下のます目は 1 つが 1 日で、30 日ごとに色を変えて 1 個目から塗り重ねる。"""
    now, most = stats["streak"]["current"], stats["streak"]["longest"]
    at = x + measure(str(now), size, "700") + 9
    side = x + w - measure(str(most), 14, "700")
    out = [
        draw(str(now), x - 1, y, size, accent, "700"),
        draw("day streak", at, y, 14, TEXT),
        draw("longest", side - 7 - measure("longest", 14), y, 14, MUTED),
        draw(str(most), side, y, 14, TEXT, "700"),
    ]
    step, colors = (w + 2) / LAP, (accent, *LAPS)
    cell = lambda i, fill, extra="": rect(round(x + i * step, 2), y + 10, round(step - 2, 2), 5, fill, extra)
    full = max(now - 1, 0) // LAP  # 埋まった周の数。30 日目は 1 周目の最後で、31 日目から次の色
    filled = now - full * LAP
    under = (colors[(full - 1) % len(colors)], "") if full else ("#fff", ' fill-opacity=".14"')
    out += [cell(i, *under) for i in range(LAP)]
    # 今の周だけが 1 日目から順に点く。動かさない環境では、はじめから全部点いている
    out += [
        cell(i, colors[full % len(colors)], f' class="d" style="animation-delay:{0.3 + 1.2 * i / filled:.2f}s"')
        for i in range(filled)
    ]
    return "".join(out)


def label(stats):
    shares = ", ".join(f"{name} {share:.1f}%" for name, share, _ in _rows(stats))
    days = stats["streak"]
    streaks = f'Current streak: {days["current"]} days, longest: {days["longest"]} days'
    return f'{stats["total"]:,} {" ".join(PHRASE)}. {streaks}. Languages: {shares}'


def wide(stats, accent, density=WIDE_LIGHT):
    width, pad, side = 846, 32, 246
    rows = len(stats["languages"]["rows"])  # Other の分は高さを足さず、行間を詰めて入れる
    height = max(250, 74 + 36 * rows + 8)
    left = width - pad - side
    scope, *times = _notes(stats)
    body = (
        slab(width, height, density) + _total(stats, accent, pad, 54, 36, True)
        + _streak(stats, accent, left - 44 - 238, 54, 238, 36)
        + _trend(stats, accent, pad, height - 82, left - pad - 44, height - 82 - 98, 1)
        + draw(scope, pad, height - 35, 12, MUTED) + draw(" ".join(times), pad, height - 17, 12, MUTED)
        + draw("Languages", left, 44, 15, TEXT, "700")
        + _languages(stats, accent, left, 76, side, 31 if stats["languages"].get("other") else 36)
    )
    return document(width, height, body, label(stats), CSS)


def narrow(stats, accent):
    width, pad = 390, 22
    span, rows = width - 2 * pad, len(stats["languages"]["rows"])
    height = 262 + 38 * rows + 40
    body = (
        slab(width, height, NARROW) + _total(stats, accent, pad, 50, 32, False)
        + _streak(stats, accent, pad, 84, span, 24)
        + _trend(stats, accent, pad, 180, span, 58, 2)
        + draw("Languages", pad, 234, 15, TEXT, "700")
        + _languages(stats, accent, pad, 264, span, 30 if stats["languages"].get("other") else 38)
        + "".join(draw(note, pad, height - 46 + 16 * i, 12, MUTED) for i, note in enumerate(_notes(stats)))
    )
    return document(width, height, body, label(stats), CSS)
