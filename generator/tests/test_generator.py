"""python3 -m unittest discover -s generator/tests -t .   （Portfolio の場所は環境変数 PORTFOLIO_DIR）"""
import contextlib
import io
import json
import os
import re
import unittest
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

from generator import github, page, stats, svg
from generator.__main__ import ROOT, build
from generator.portfolio import Portfolio

SOURCE = Path(os.environ.get("PORTFOLIO_DIR", ROOT.parent / "portfolio"))
CONFIG = json.loads((ROOT / "generator/config.json").read_text(encoding="utf-8"))
NUMBERS = {
    "total": 2106,
    "days": [[(date(2025, 12, 21) + timedelta(days=i)).isoformat(), i * 7 % 13] for i in range(368)],
    "languages": {"rows": [["TypeScript", 52.4], ["Jupyter Notebook", 20.0], ["C++", 1.2]], "scope": "all", "date": "2026-12-24"},
    "today": "2026-12-24",
    "update_time_label": "~06:00 JST",
}


class WithPortfolio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.portfolio = Portfolio(SOURCE, CONFIG)
        cls.files, cls.block = build(cls.portfolio, NUMBERS, CONFIG)

    def test_every_image_is_valid_and_loads_nothing(self):
        for name, text in self.files.items():
            for element in ET.fromstring(text).iter():
                self.assertNotIn(element.tag.split("}")[1], ("image", "script", "foreignObject"), name)

    def test_readme_points_at_exactly_the_images_that_exist(self):
        readme = page.replace((ROOT / "README.md").read_text(encoding="utf-8"), self.block)
        used = set(re.findall(re.escape(CONFIG["assets_url"]) + r"/([\w.-]+\.svg)", readme))
        self.assertEqual(used, set(self.files))

    def test_school_home_and_titles_never_appear(self):
        profile = json.loads((SOURCE / "public/data/profile.json").read_text(encoding="utf-8"))
        hidden = [profile[key] for key in ("school", "school_en", "location", "location_en") if profile.get(key)] + ["2027", "大学", "学生", "degree", "university", "student", "北海道", "Hokkaido", "engineer", "enthusiast"]
        readme = page.replace((ROOT / "README.md").read_text(encoding="utf-8"), self.block)
        labels = " ".join(re.findall(r"<title>(.*?)</title>", "".join(self.files.values())))
        for words in hidden:
            self.assertFalse(words in readme or words in labels, words)

    def test_nothing_is_cut_with_an_ellipsis(self):
        for project in self.portfolio.shown:
            for room, size, most in ((416 - 44, 13, 2), (390 - 44, 14, 3)):
                self.assertFalse(svg.wrap(project["tagline"], room, size, most)[-1].endswith("…"), project["id"])


class Parts(unittest.TestCase):
    def test_weekly_adds_up_seven_days(self):
        days = [[f"2026-01-{i:02}", 1] for i in range(1, 11)]
        self.assertEqual([value for _, value in stats.weekly(days)], [7, 7, 7, 7])

    CONFIG = {"user": "u", "orgs": ["o"], "exclude_repos": ["u/u"], "exclude_languages": ["HTML"], "languages": 5}

    @staticmethod
    def client(listing, sizes):
        def fetch(path):
            if path.startswith("/repos/"):
                return sizes[path.split("/")[3]]
            return [{"full_name": f"x/{name}", "private": private, "fork": fork} for name, private, fork in listing]
        return fetch

    def languages(self, user, org, saved=None):
        public = self.client([("open", False, False)], {"open": {"Lua": 1}})
        with contextlib.redirect_stdout(io.StringIO()) as log:
            got = github.languages(self.CONFIG, {"user": user, "org": org, "public": public}, saved, "2026-12-24")
        return got, log.getvalue()

    def test_languages_add_up_own_and_org_with_private(self):
        user = self.client([("secret-app", True, False), ("copy", False, True)], {"secret-app": {"Kotlin": 30, "HTML": 900}})
        org = self.client([("a", True, False), ("b", False, False)], {"a": {"Kotlin": 30}, "b": {"Java": 20}})
        got, log = self.languages(user, org)
        self.assertEqual(got, {"rows": [["Kotlin", 75.0], ["Java", 25.0]], "scope": "all", "date": "2026-12-24"})
        self.assertEqual(log, "")

    def test_numbers_stay_when_a_token_stops_working(self):
        def expired(path):
            raise github.Unreadable("HTTP 401")

        user = self.client([("secret-app", True, False)], {"secret-app": {"Kotlin": 1}})
        only_public = self.client([("b", False, False)], {"b": {"Java": 20}})
        saved = {"rows": [["Kotlin", 75.0]], "scope": "all", "date": "2026-12-20"}
        for org in (expired, None, only_public):
            got, log = self.languages(user, org, saved)
            self.assertEqual(got, saved)
            self.assertIn("::warning::", log)
            self.assertNotIn("secret-app", log)
            self.assertEqual(self.languages(user, org)[0]["scope"], "public")

    def test_text_outside_the_markers_is_kept(self):
        text = f"above\n{page.START}\nold\n{page.END}\nbelow\n"
        self.assertEqual(page.replace(text, "NEW"), "above\nNEW\nbelow\n")
        with self.assertRaises(ValueError):
            page.replace("no markers", "NEW")


if __name__ == "__main__":
    unittest.main()
