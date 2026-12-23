"""README.md のうち、目印の間だけを書き換える。外側は手で直したものがそのまま残る。"""
from html import escape

from . import cards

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


def _row(links):
    """名前の途中では折り返さない。"""
    return "&emsp;".join(_link(url, escape(name).replace(" ", "&nbsp;")) for name, url in links)


def block(portfolio, repos, header_label, stats_label, config):
    site, assets, full = config["site"], config["assets_url"], ' width="100%"'
    grid = "\n".join(_link(r["url"], _picture(assets, cards.key(r), cards.label(r))) for r in repos)
    links = [row for entry in config["links"] for row in (portfolio.apps if entry == "apps" else [entry])]
    return "\n\n".join([
        START,
        f'<p align="center">{_link(site, _picture(assets, "header", header_label, full))}</p>',
        f'<p align="center">\n{grid}\n</p>',
        f'<p align="center">{_picture(assets, "stats", stats_label, full)}</p>',
        f'<p align="center">Play in your browser:&emsp;{_row(portfolio.games)}</p>' if portfolio.games else "",
        f'<p align="center">{_row(links)}</p>',
        END,
    ])


def replace(page, new_block):
    if page.count(START) != 1 or page.count(END) != 1 or page.index(START) > page.index(END):
        raise ValueError("README.md に目印の 2 行がそろっていません")
    head, rest = page.split(START)
    return head + new_block + rest.split(END)[1]
