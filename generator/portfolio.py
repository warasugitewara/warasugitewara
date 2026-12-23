"""Portfolio リポジトリから、プロフィールに出す分だけを読み出す。

計算のしかた（台数など）は Portfolio の src/utils/infraStats.ts に合わせてある。
項目の名前が変わったときは KeyError で止まり、公開中のページは前回のまま残る。
"""
import json
import re
from pathlib import Path

from . import png

DRAWING = (480, 256)  # room.json の座標の単位

# main.css の配色を読めなかったときの色
COLORS = {
    "dark": {"surface": "#211b47", "text": "#f3eefb", "text-secondary": "#cdc2e4", "accent": "#ffd86b", "border": "#40366f"},
    "light": {"surface": "#fffaf4", "text": "#3a2440", "text-secondary": "#694b5f", "accent": "#a8321f", "border": "#e6c5ad"},
}


class Portfolio:
    def __init__(self, root):
        self.root = Path(root)
        self.profile = self._data("profile")
        self.featured = self._data("featured")["featured"]
        self.nodes = self._data("infrastructure")["infrastructure"]["nodes"]
        self.room = self._data("room")["room"]
        self.fortunes = [entry["en"] for entry in self._data("fortunes")["fortunes"]]
        self.about = {lang: self._data(f"i18n-{lang}")["about"]["description"] for lang in ("ja", "en")}
        self.colors = self._colors()
        self.scenes = {theme: self._scene(name) for theme, name in (("dark", "night"), ("light", "day"))}

    def _data(self, name):
        return json.loads((self.root / f"public/data/{name}.json").read_text(encoding="utf-8"))

    def _scene(self, name):
        image = png.read((self.root / f"src/assets/room/room-{name}.png").read_bytes())
        if image[0] % DRAWING[0] or image[1] * DRAWING[0] != image[0] * DRAWING[1]:
            raise ValueError(f"room-{name}.png の大きさが {DRAWING} の倍数ではありません")
        return png.shrink(image, image[0] // DRAWING[0])

    def _colors(self):
        sheet = self.root / "src/styles/main.css"
        css = sheet.read_text(encoding="utf-8") if sheet.exists() else ""
        found = {}
        for theme, defaults in COLORS.items():
            block = re.search(r'\[data-theme="%s"\]\s*\{(.*?)\}' % theme, css, re.S)
            tokens = dict(re.findall(r"--color-([\w-]+):\s*(#[0-9a-fA-F]{3,6})\b", block[1])) if block else {}
            found[theme] = {name: tokens.get(name, color) for name, color in defaults.items()}
        return found

    def guests(self, node_id=None):
        """クラスターで動く CT / VM。止めてあるものも含む。"""
        return [
            guest for node in self.nodes if node["kind"] == "pve" and node_id in (None, node["id"])
            for guest in node["workloads"] if guest["kind"] != "baremetal"
        ]

    def stats(self):
        """[(数, 英語のラベル)]。profile.json の並びのまま。"""
        derived = {
            "pveNodes": sum(node["kind"] == "pve" for node in self.nodes),
            "runningGuests": sum(guest["status"] == "running" for guest in self.guests()),
            "credentials": len(self.profile.get("credentials", [])),
        }
        rows = [(derived.get(stat.get("derive"), stat.get("value")), stat["label"]) for stat in self.profile["stats"]]
        return [(str(value), label) for value, label in rows if value is not None]

    def lights(self):
        """サーバー前面のランプ [(x, y, 動いているか, 番目)]。並べ方は RoomScene.tsx と同じ。"""
        return [
            (thing["box"][0] + 6 + i % 5 * 5, thing["box"][1] + 22 + i // 5 * 6, guest["status"] == "running", i)
            for thing in self.room["objects"] if thing.get("node")
            for i, guest in enumerate(self.guests(thing["node"]))
        ]

    def box_for(self, project):
        """作品のリンクを持つ、部屋の中の物の位置。見つからなければモニター。"""
        links = {project.get("link"), project.get("demo")} - {None}
        objects = self.room["objects"]
        for thing in objects:
            if links & {item.get("link") for item in thing.get("items", [])}:
                return thing["box"]
        return next(thing["box"] for thing in objects if thing["id"] == "monitor")
