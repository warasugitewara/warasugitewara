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
SAVED_REPOS = ROOT / "assets/repos.json"  # 最後に読めたときのカード
SAVED_AVATAR = ROOT / "assets/avatar.txt"  # 最後に読めたときのアイコン（data URI）


def build(portfolio, numbers, repos, avatar, config):
    """{ファイル名: SVG} と、README の自動更新部分を返す。"""
    files = {}

    def add(name, module, *args):
        files[f"{name}-wide.svg"] = module.wide(*args)
        files[f"{name}-wide-dark.svg"] = module.wide(*args, density=WIDE_DARK)
        files[f"{name}-narrow.svg"] = module.narrow(*args)

    add("header", header, portfolio, config["corner_note"], avatar)
    add("stats", stats, numbers, portfolio.accent)
    rows = max((cards.rows(repo) for repo in repos), default=0)  # PC では左右に並ぶので高さをそろえる
    for repo in repos:
        name = cards.key(repo)
        files[f"{name}-wide.svg"] = cards.wide(repo, rows)
        files[f"{name}-wide-dark.svg"] = cards.wide(repo, rows, WIDE_DARK)
        files[f"{name}-narrow.svg"] = cards.narrow(repo)
    for theme in closing.COLORS:
        files[f"closing-{theme}.svg"] = closing.line(theme)
    return files, page.block(portfolio, repos, header.label(portfolio), stats.label(numbers), config)


def pick(fetch, config):
    """カードにする上位のリポジトリ。読めなかった日は、前回のカードのまま。"""
    try:
        rows = github.candidates(fetch, config)
    except github.Unreadable as reason:
        if not SAVED_REPOS.exists():
            raise
        print(f"::warning::リポジトリを読めなかったので、カードは前回のままにします（{reason}）")
        return json.loads(SAVED_REPOS.read_text(encoding="utf-8"))
    for row in rows[:12]:
        print(f"候補: star {row['stars']}, fork {row['forks']}, commit {row['commits']}, {row['name']}")
    print("cards:", json.dumps(rows[: config["cards"]], ensure_ascii=False, separators=(",", ":")))
    return rows[: config["cards"]]


def icon(fetch, config):
    """名前の横に出すアイコン。読めなかった日は前回のまま。"""
    try:
        return github.avatar(fetch, config["user"])
    except github.Unreadable as reason:
        print(f"::warning::アイコンを読めなかったので、前回のままにします（{reason}）")
        return SAVED_AVATAR.read_text(encoding="utf-8").strip() if SAVED_AVATAR.exists() else None


def write(files, block, numbers, repos, avatar):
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
    SAVED_REPOS.write_text(json.dumps(repos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if avatar:
        SAVED_AVATAR.write_text(avatar + "\n", encoding="utf-8")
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
    }
    now = datetime.now(github.JST)  # 予定の時刻ではなく、実際に数字を読み終えた時刻
    numbers |= {"today": now.date().isoformat(), "updated": now.isoformat(timespec="minutes"), "update_times": config["update_times"]}
    repos = pick(clients["public"], config)
    avatar = icon(clients["public"], config)
    print("numbers:", json.dumps(numbers, separators=(",", ":")))  # どれもページに出る数字
    files, block = build(portfolio, numbers, repos, avatar, config)
    write(files, block, numbers, repos, avatar)
    print(f"{len(files)} 枚の画像と README.md を書き出しました")


if __name__ == "__main__":
    main()
