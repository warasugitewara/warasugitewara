"""README.md のうち、目印の間だけを書き換える。外側は手で直したものがそのまま残る。"""
from html import escape

from .cards import name_of

START = "<!-- portfolio:start 自動更新。ここから portfolio:end までは generator が書き換えます -->"
END = "<!-- portfolio:end -->"


def _picture(assets, name, alt, size=""):
    url = f"{assets}/{name}"
    return (
        "<picture>"
        f'<source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="{url}-narrow-dark.svg">'
        f'<source media="(max-width: 640px)" srcset="{url}-narrow-light.svg">'
        f'<source media="(prefers-color-scheme: dark)" srcset="{url}-wide-dark.svg">'
        f'<img src="{url}-wide-light.svg"{size} alt="{escape(alt)}">'
        "</picture>"
    )


def _absolute(link, site):
    return f"{site}/en{link}" if link.startswith("/") else link


def block(portfolio, projects, hero_label, config):
    site, assets = config["site"], config["assets_url"]
    link = lambda url, text: f'<a href="{escape(url)}">{text}</a>'
    cards = "\n".join(
        link(_absolute(p["link"], site), _picture(assets, f"card-{p['id']}", f"{name_of(p)}: {p['tagline']}")) for p in projects
    )
    playable = "&emsp;".join(link(p["demo"], escape(name_of(p))) for p in portfolio.featured if p.get("demo"))
    social = portfolio.profile["socials"]
    places = [(site, "Portfolio"), (f"{site}/en/infrastructure", "Homelab"), (social.get("twitter"), "X"), (social.get("discord"), "Discord")]
    hero = _picture(assets, "hero", hero_label, ' width="100%"')
    parts = [
        START,
        f'<p align="center">{link(site, hero)}</p>',
        f'<p align="center">{escape(portfolio.about["ja"])}<br><sub>{escape(portfolio.about["en"])}</sub></p>',
        f'<p align="center">\n{cards}\n</p>',
        f'<p align="center">{"&emsp;".join(link(url, f"<b>{text}</b>") for url, text in places if url)}'
        + (f"<br><sub>Play in your browser:&emsp;{playable}</sub>" if playable else "") + "</p>",
        END,
    ]
    return "\n\n".join(parts)


def replace(page, new_block):
    if page.count(START) != 1 or page.count(END) != 1 or page.index(START) > page.index(END):
        raise ValueError("README.md に目印の 2 行がそろっていません")
    head, rest = page.split(START)
    return head + new_block + rest.split(END)[1]
