"""python3 -m generator <Portfolio の場所>

Portfolio のデータから assets/ の SVG と README.md を作り直す。
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import cards, closing, hero, page
from .contributions import daily_counts
from .portfolio import Portfolio

ROOT = Path(__file__).resolve().parent.parent
JST = timezone(timedelta(hours=9))


def build(portfolio, config, days, today):
    """{ファイル名: SVG} と README の自動更新部分を返す。"""
    projects = portfolio.featured[: config["cards"]]
    fortune = portfolio.fortunes[today.toordinal() % len(portfolio.fortunes)]
    files = {}
    for theme in ("dark", "light"):
        files[f"hero-wide-{theme}.svg"] = hero.wide(portfolio, theme, days, fortune, config["corner_note"])
        files[f"hero-narrow-{theme}.svg"] = hero.narrow(portfolio, theme, days, fortune, config["corner_note"])
        files[f"closing-{theme}.svg"] = closing.line(portfolio, theme)
        for project in projects:
            for shape in (cards.wide, cards.narrow):
                files[f"card-{project['id']}-{shape.__name__}-{theme}.svg"] = shape(portfolio, theme, project, config["crops"])
    return files, page.block(portfolio, projects, hero.label(portfolio), config)


def main():
    config = json.loads((ROOT / "generator/config.json").read_text(encoding="utf-8"))
    portfolio = Portfolio(sys.argv[1])
    days = daily_counts(config["user"], os.environ.get("GITHUB_TOKEN"))
    files, block = build(portfolio, config, days, datetime.now(JST).date())
    readme = ROOT / "README.md"
    text = page.replace(readme.read_text(encoding="utf-8"), block)
    # ここまで失敗しなかったときだけ書き込む
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    for old in assets.glob("*.svg"):
        if old.name not in files:
            old.unlink()
    for name, svg in files.items():
        (assets / name).write_text(svg, encoding="utf-8")
    readme.write_text(text, encoding="utf-8")
    print(f"{len(files)} 枚の画像と README.md を書き出しました")


if __name__ == "__main__":
    main()
