"""python3 -m unittest discover -s generator/tests -t .   （Portfolio の場所は環境変数 PORTFOLIO_DIR）"""
import json
import os
import re
import unittest
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

from generator import cards, hero, page, png, svg
from generator.__main__ import ROOT, build
from generator.portfolio import Portfolio
from generator.svg import clean

SOURCE = Path(os.environ.get("PORTFOLIO_DIR", ROOT.parent / "portfolio"))
CONFIG = json.loads((ROOT / "generator/config.json").read_text(encoding="utf-8"))


class WithPortfolio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.portfolio = Portfolio(SOURCE)

    def test_every_image_is_valid_and_loads_nothing_from_outside(self):
        days = [i % 9 for i in range(53 * 7 - 3)]
        files, _ = build(self.portfolio, CONFIG, days, date(2026, 12, 24))
        self.assertEqual(len(files), 6 + 4 * CONFIG["cards"])
        for name, text in files.items():
            for element in ET.fromstring(text).iter():
                link = element.get("href", "data:")
                self.assertTrue(link.startswith("data:"), f"{name}: {link[:60]}")

    def test_readme_points_only_at_images_that_exist(self):
        files, block = build(self.portfolio, CONFIG, None, date(2026, 12, 24))
        readme = page.replace((ROOT / "README.md").read_text(encoding="utf-8"), block)
        used = set(re.findall(re.escape(CONFIG["assets_url"]) + r"/([\w.-]+\.svg)", readme))
        self.assertEqual(used, set(files))

    def test_every_fortune_fits_without_being_cut(self):
        for fortune in self.portfolio.fortunes:
            self.assertFalse(svg.wrap(fortune, 446, 13, 2)[-1].endswith("…"), fortune)
            self.assertFalse(svg.wrap(fortune, 326, 14.5, 4)[-1].endswith("…"), fortune)

    def test_the_numbers_are_not_cut(self):
        labels = [clean(label) for _, label in self.portfolio.stats()]
        shown = []
        original, hero.fit = hero.fit, lambda *args: shown.append(original(*args)) or shown[-1]
        self.addCleanup(setattr, hero, "fit", original)
        for shape in (hero.wide, hero.narrow):
            shape(self.portfolio, "dark", None, "")
        self.assertEqual(shown, labels * 2)

    def test_a_project_without_a_place_in_the_room_gets_the_monitor(self):
        box = self.portfolio.box_for({"link": "https://example.com/new"})
        self.assertEqual(box, next(o["box"] for o in self.portfolio.room["objects"] if o["id"] == "monitor"))

    def test_guest_count_ignores_stopped_and_bare_metal(self):
        self.portfolio.nodes, kept = [
            {"id": "a", "kind": "pve", "workloads": [
                {"kind": "lxc", "status": "running"}, {"kind": "qemu", "status": "stopped"}]},
            {"id": "b", "kind": "baremetal", "workloads": [{"kind": "baremetal", "status": "running"}]},
        ], self.portfolio.nodes
        self.addCleanup(setattr, self.portfolio, "nodes", kept)
        numbers = dict((label, value) for value, label in self.portfolio.stats())
        self.assertEqual(numbers["Proxmox VE nodes"], "1")
        self.assertEqual(numbers["CTs & VMs running 24/7"], "1")


class Parts(unittest.TestCase):
    def test_png_survives_a_round_trip(self):
        rows = [bytes((x * 40 + y) % 256 for x in range(9)) for y in range(4)]
        import base64
        data = base64.b64decode(png.data_uri((3, 4, rows)).split(",")[1])
        self.assertEqual(png.read(data), (3, 4, rows))

    def test_crop_stays_inside_the_drawing(self):
        for box in ([0, 0, 10, 10], [470, 250, 10, 6], [337, 85, 88, 56], [0, 0, 400, 10]):
            x, y, w, h = cards.crop_box(box)
            self.assertTrue(x >= 0 and y >= 0 and x + w <= 480 and y + h <= 256 and w == h, box)

    def test_text_outside_the_markers_is_kept(self):
        text = f"above\n{page.START}\nold\n{page.END}\nbelow\n"
        self.assertEqual(page.replace(text, "NEW"), "above\nNEW\nbelow\n")
        with self.assertRaises(ValueError):
            page.replace("no markers", "NEW")


if __name__ == "__main__":
    unittest.main()
