"""名前と一言。右のランプは自宅サーバーで、1 つが CT / VM 1 台（灰色は停止中）。"""
from .svg import MUTED, NARROW, TEXT, WIDE_LIGHT, clean, document, draw, fit, measure, rect, slab

ON, OFF = "#7dffb0", "#5f6673"
# 動きを減らす設定の人と、動かない環境では、点いたまま止まって見える
CSS = (
    "@media (prefers-reduced-motion:no-preference){"
    ".b0{animation:k 2.1s steps(1) infinite}.b1{animation:k 3.7s steps(1) -1s infinite}"
    ".b2{animation:k 5.3s steps(1) -2s infinite}}"
    "@keyframes k{0%,100%{opacity:1}46%{opacity:.35}54%{opacity:1}}"
)


def _names(portfolio):
    return max(measure(clean(node["name"]), 12) for node in portfolio.nodes) + 14


def _rack(portfolio, x, y, pitch, line):
    """x は左端。名前の列をそろえて、その右にランプを並べる。"""
    left = x + _names(portfolio)
    out = []
    for row, node in enumerate(portfolio.nodes):
        base = y + row * line
        out.append(draw(clean(node["name"]), x, base, 12, MUTED))
        for i, on in enumerate(node["guests"]):
            blink = f' class="b{i % 4}"' if on and i % 4 < 3 else ""
            out.append(rect(left + i * pitch, base - 8.5, pitch - 4, pitch - 4, ON if on else OFF, blink))
    return "".join(out)


def _homelab(portfolio):
    return f"{portfolio.running()} CTs & VMs running on {len(portfolio.nodes)} Proxmox VE nodes"


def label(portfolio):
    return f"{portfolio.name}: {', '.join(portfolio.bio)}. {_homelab(portfolio)}"


def wide(portfolio, note, density=WIDE_LIGHT):
    width, height, pad, pitch = 846, 148, 32, 13
    rack = _names(portfolio) + max(len(node["guests"]) for node in portfolio.nodes) * pitch - 4
    body = (
        slab(width, height, density)
        + draw(clean(portfolio.name), pad - 2, 62, 40, TEXT, "700")
        + draw(fit(clean(" / ".join(portfolio.bio)), 540, 15), pad, 94, 15, TEXT)
        + draw(_homelab(portfolio), pad, 118, 14, MUTED)
        + _rack(portfolio, width - pad - rack, 46, pitch, 20)
        + draw(note, width - pad - measure(note, 12), 118, 12, MUTED)
    )
    return document(width, height, body, label(portfolio), CSS)


def narrow(portfolio, note):
    width, pad = 390, 22
    lines = [fit(clean(part), width - 2 * pad, 15) for part in portfolio.bio]
    after = 92 + 23 * len(lines)
    height = after + 82
    body = (
        slab(width, height, NARROW)
        + draw(clean(portfolio.name), pad - 2, 58, 38, TEXT, "700")
        + "".join(draw(line, pad, 90 + 23 * i, 15, TEXT) for i, line in enumerate(lines))
        + _rack(portfolio, pad, after + 14, 13, 20)
        + draw(note, width - pad - measure(note, 12), after + 54, 12, MUTED)
    )
    return document(width, height, body, label(portfolio), CSS)
