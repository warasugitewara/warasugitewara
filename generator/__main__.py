"""python3 -m generator <Portfolio の場所>

Portfolio のデータと GitHub の数字から、assets/ の SVG と README.md を作り直す。
環境変数:
  GITHUB_TOKEN     草と、公開のリポジトリを読む（Actions の標準のもの）
  STATS_TOKEN      本人のリポジトリを private も含めて読む
  STATS_ORG_TOKEN  org のリポジトリを private も含めて読む
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from . import cards, closing, github, header, page, stats
from .portfolio import Portfolio
from .svg import WIDE_DARK

ROOT = Path(__file__).resolve().parent.parent
SAVED = ROOT / "assets/languages.json"  # 最後に全部を読めたときの比率。読めない日はこれを使う


def build(portfolio, numbers, repos, config):
    """{ファイル名: SVG} と、README の自動更新部分を返す。"""
    files = {}

    def add(name, module, *args):
        files[f"{name}-wide.svg"] = module.wide(*args)
        files[f"{name}-wide-dark.svg"] = module.wide(*args, density=WIDE_DARK)
        files[f"{name}-narrow.svg"] = module.narrow(*args)

    add("header", header, portfolio, config["corner_note"])
    add("stats", stats, numbers, portfolio.accent)
    rows = max((cards.rows(repo) for repo in repos), default=0)  # PC では左右に並ぶので高さをそろえる
    for repo in repos:
        name = f"card-{repo['name'].lower()}"
        files[f"{name}-wide.svg"] = cards.wide(repo, rows)
        files[f"{name}-wide-dark.svg"] = cards.wide(repo, rows, WIDE_DARK)
        files[f"{name}-narrow.svg"] = cards.narrow(repo)
    for theme in closing.COLORS:
        files[f"closing-{theme}.svg"] = closing.line(theme)
    return files, page.block(portfolio, repos, header.label(portfolio), stats.label(numbers), config)


def write(files, block, numbers):
    readme, assets = ROOT / "README.md", ROOT / "assets"
    text = page.replace(readme.read_text(encoding="utf-8"), block)
    # ここまで失敗しなかったときだけ書き込む
    assets.mkdir(exist_ok=True)
    for old in assets.glob("*.svg"):
        if old.name not in files:
            old.unlink()
    for name, svg in files.items():
        (assets / name).write_text(svg, encoding="utf-8")
    SAVED.write_text(json.dumps(numbers["languages"], ensure_ascii=False) + "\n", encoding="utf-8")
    readme.write_text(text, encoding="utf-8")


def main():
    config = json.loads((ROOT / "generator/config.json").read_text(encoding="utf-8"))
    portfolio = Portfolio(sys.argv[1], config)
    tokens = {"public": "GITHUB_TOKEN", "user": "STATS_TOKEN", "org": "STATS_ORG_TOKEN"}
    clients = {name: github.client(os.environ[key]) if os.environ.get(key) else None for name, key in tokens.items()}
    saved = json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else None
    numbers = {
        **github.contributions(clients["public"], config["user"]),
        "languages": github.languages(config, clients, saved),
        "today": datetime.now(github.JST).date().isoformat(),
        "update_time_label": config["update_time_label"],
    }
    repos = github.top_repos(clients["public"], config)
    print("cards:", json.dumps(repos, ensure_ascii=False, separators=(",", ":")))
    print("numbers:", json.dumps(numbers, separators=(",", ":")))  # どれもページに出る数字
    files, block = build(portfolio, numbers, repos, config)
    write(files, block, numbers)
    print(f"{len(files)} 枚の画像と README.md を書き出しました")


if __name__ == "__main__":
    main()
