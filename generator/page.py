"""README.md のうち、目印の間だけを書き換える。外側は手で直したものがそのまま残る。"""
from html import escape

from .cards import name_of

START = "<!-- portfolio:start 自動更新。ここから portfolio:end までは generator が書き換えます -->"
END = "<!-- portfolio:end -->"


def _picture(assets, name, alt, size=""):
    url = f"{assets}/{name}"
    return (
        "<picture>"
        f'<source media="(max-width: 640px)" srcset="{url}-narrow.svg">'
        f'<source media="(prefers-color-scheme: dark)" srcset="{url}-wide-dark.svg">'
        f'<img src="{url}-wide.svg"{size} alt="{escape(alt)}">'
        "</picture>"
    )


def _link(url, text):
    return f'<a href="{escape(url)}">{text}</a>'


def block(portfolio, projects, header_label, stats_label, config):
    site, assets, full = config["site"], config["assets_url"], ' width="100%"'
    cards = "\n".join(
        _link(
            f"{site}/en{p['link']}" if p["link"].startswith("/") else p["link"],
            _picture(assets, f"card-{p['id']}", f"{name_of(p)}: {p['tagline']}"),
        )
        for p in projects
    )
    playable = "&emsp;".join(_link(p["demo"], escape(name_of(p))) for p in portfolio.featured if p.get("demo"))
    return "\n\n".join([
        START,
        f'<p align="center">{_link(site, _picture(assets, "header", header_label, full))}</p>',
        f'<p align="center">\n{cards}\n</p>',
        f'<p align="center">{_picture(assets, "stats", stats_label, full)}</p>',
        f'<p align="center"><sub>Play in your browser:&emsp;{playable}</sub></p>' if playable else "",
        END,
    ])


def replace(page, new_block):
    if page.count(START) != 1 or page.count(END) != 1 or page.index(START) > page.index(END):
        raise ValueError("README.md に目印の 2 行がそろっていません")
    head, rest = page.split(START)
    return head + new_block + rest.split(END)[1]
