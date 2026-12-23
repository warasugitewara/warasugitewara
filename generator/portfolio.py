"""Portfolio リポジトリから、プロフィールに出す分だけを読み出す。

計算のしかた（台数など）は Portfolio の src/utils/infraStats.ts に合わせてある。
項目の名前が変わったときは KeyError で止まり、公開中のページは前回のまま残る。
学校・住んでいるところ・自己紹介の文（profile.json の school と location、i18n の about）は、
プロフィールには出さないと決めてあるので読まない。
"""
import json
import re
from pathlib import Path


class Portfolio:
    def __init__(self, root, config):
        self.root = Path(root)
        profile = self._data("profile")
        self.name = profile["name"]
        # 自称の肩書きにあたる部分は出さず、作っているものだけを残す
        parts = [part.strip() for part in profile["bio"].split("|")]
        self.bio = [part for part in parts if not any(word in part.lower() for word in config["skip_bio"])]
        # ブラウザで触れるもの。[(名前, URL)]。ボタンが「Play …」のものはゲーム、それ以外は道具
        demos = [p for p in self._data("featured")["featured"] if p.get("demo")]
        named = lambda play: [
            (p["title"].split(" — ")[0], p["demo"]) for p in demos if p.get("demo_label", "").lower().startswith("play") == play
        ]
        self.games, self.apps = named(True), named(False)
        self.nodes = [
            {
                "name": node["name"],
                "guests": [guest["status"] == "running" for guest in node["workloads"] if guest["kind"] != "baremetal"],
            }
            for node in self._data("infrastructure")["infrastructure"]["nodes"] if node["kind"] == "pve"
        ]
        self.accent = self._accent()

    def _data(self, name):
        return json.loads((self.root / f"public/data/{name}.json").read_text(encoding="utf-8"))

    def _accent(self):
        """サイトの夜のテーマの差し色。読めなければ今の色。"""
        sheet = self.root / "src/styles/main.css"
        css = sheet.read_text(encoding="utf-8") if sheet.exists() else ""
        found = re.search(r'\[data-theme="dark"\]\s*\{[^}]*?--color-accent:\s*(#[0-9a-fA-F]{6})\b', css)
        return found[1] if found else "#ffd86b"

    def running(self):
        return sum(sum(node["guests"]) for node in self.nodes)
