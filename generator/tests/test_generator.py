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

from generator import cards, closing, github, header, page, stats, svg
from generator.__main__ import ROOT, build
from generator.portfolio import Portfolio

SOURCE = Path(os.environ.get("PORTFOLIO_DIR", ROOT.parent / "portfolio"))
CONFIG = json.loads((ROOT / "generator/config.json").read_text(encoding="utf-8"))
NUMBERS = {
    "total": 2106,
    "days": [[(date(2025, 12, 21) + timedelta(days=i)).isoformat(), i * 7 % 13] for i in range(368)],
    "streak": {"current": 15, "longest": 30},
    "languages": {"rows": [["TypeScript", 52.4], ["Jupyter Notebook", 20.0], ["C++", 1.2]], "scope": "all", "date": "2026-12-24"},
    "today": "2026-12-24",
    "updated": "2026-12-24T07:05+09:00",
    "update_times": "06:00, 12:00, 18:00",
}
REPOS = [
    {"name": "Some-Game", "url": "https://github.com/u/Some-Game", "about": "ブラウザで遊ぶ <放置> ゲーム & 工場。", "language": "TypeScript", "stars": 1200, "forks": 0, "commits": 9},
    {"name": "team/no-about", "url": "https://github.com/team/no-about", "about": "", "language": "", "stars": 0, "forks": 0, "commits": 0},
]
AVATAR = "data:image/png;base64,iVBORw0KGgo="


class WithPortfolio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.portfolio = Portfolio(SOURCE, CONFIG)
        cls.files, cls.block = build(cls.portfolio, NUMBERS, REPOS, AVATAR, CONFIG)

    def test_every_image_is_valid_and_loads_nothing(self):
        for name, text in self.files.items():
            for element in ET.fromstring(text).iter():
                self.assertNotIn(element.tag.split("}")[1], ("script", "foreignObject"), name)
                for key, value in element.attrib.items():
                    if key.endswith("href") and not value.startswith("#"):  # 同じ画像の中への参照はよい
                        self.assertEqual(value, AVATAR, name)  # 埋め込んだアイコンだけ

    def test_header_works_without_an_avatar(self):
        for draw in (header.wide, header.narrow):
            self.assertIn("<image", draw(self.portfolio, "", AVATAR))
            self.assertNotIn("<image", draw(self.portfolio, ""))

    def test_only_games_are_offered_to_play(self):
        demos = [p for p in json.loads((SOURCE / "public/data/featured.json").read_text(encoding="utf-8"))["featured"] if p.get("demo")]
        lines = self.block.split("\n\n")
        play = next(line for line in lines if "Play in your browser" in line)
        links = next(line for line in lines if CONFIG["links"][0][1] in line and "<picture>" not in line)
        for demo in demos:
            game = demo["demo_label"].startswith("Play")
            self.assertEqual((demo["demo"] in play, demo["demo"] in links), (game, not game), demo["title"])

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


class Parts(unittest.TestCase):
    def test_weekly_adds_up_seven_days(self):
        days = [[f"2026-01-{i:02}", 1] for i in range(1, 11)]
        self.assertEqual([value for _, value in stats.weekly(days)], [7, 7, 7, 7])

    def test_japanese_about_keeps_every_character(self):
        about = "ブラウザで遊ぶ放置・クリッカーゲーム。地下へ掘り進めながら、機械を並べて工場を大きくしていきます。"
        self.assertEqual("".join(svg.wrap(about, 372, 13, 3)), about)

    def test_repos_are_picked_like_org_stats(self):
        def repo(full, stars=0, **more):
            owner, name = full.split("/")
            return {"name": name, "full_name": full, "owner": {"login": owner}, "html_url": f"https://github.com/{full}", "language": "Java",
                    "description": None, "stargazers_count": stars, "forks_count": 0, "private": False, "fork": False, **more}

        def commit(day, login="u", kind="User", parents=1):
            author = login and {"login": login, "type": kind}
            return {"author": author, "parents": [{}] * parents, "commit": {"author": {"date": f"{day}T00:00:00Z"}}}

        history = {
            "u/star": [], "u/two": [commit("2026-12-01"), commit("2026-12-02", login=None)],
            "u/Alpha": [commit("2026-12-01")], "u/beta": [commit("2026-12-01")],
            "u/noise": [commit("2026-12-01", "Claude"), commit("2026-12-01", "x", "Bot"), commit("2026-12-01", parents=2), commit("2025-01-01")],
            "o/team": [commit("2026-12-01", "friend")] * 3,
            "x/merged": [commit("2026-12-01"), *[commit("2026-12-01", "friend")] * 50], "x/refused": [commit("2026-12-01", "friend")],
        }
        own = [repo(f"u/{name}") for name in ("noise", "beta", "Alpha", "two")] + [
            repo("u/star", 1), repo("u/copy", 9, fork=True), repo("u/secret", 9, private=True), repo("u/u", 9)]
        others = {"x/merged": repo("x/merged", fork=True), "x/refused": repo("x/refused", 9)}

        def fetch(path, body=None):
            if body:
                rows = [{"repository": {"nameWithOwner": name, "isPrivate": False}} for name in (*others, "u/two")]
                part = {"a": rows, "b": []} if "start" in body["variables"] else {"contributionYears": [2025, 2026]}
                return {"data": {"user": {"contributionsCollection": part}}}
            if path.startswith("/users/"):
                return own
            if path.startswith("/orgs/"):
                return [repo("o/team")]
            name = "/".join(path.split("?")[0].split("/")[2:4])
            if "/commits" not in path:
                return others[name]
            return [c for c in history[name] if "author=" not in path or c["author"] and c["author"]["login"] == "u"]

        got = github.candidates(fetch, self.CONFIG, date(2026, 12, 24))
        self.assertEqual([(r["name"], r["commits"]) for r in got], [
            ("star", 0), ("o/team", 3), ("two", 2), ("Alpha", 1), ("beta", 1), ("x/merged", 1), ("noise", 0)])

    def test_closing_reads_as_plain_words_and_mirrors_the_second_line(self):
        image = closing.line("dark")
        self.assertIn("<title>close the world, open the nExt</title>", image)
        self.assertEqual(image.count("scale(-1 1)"), 1)
        self.assertIn('alt="close the world, open the nExt"', (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_languages_without_an_icon_get_a_letter(self):
        with_icon, letter = svg.icon("Java", 0, 0, 22), svg.icon("Some New Language", 0, 0, 22)
        self.assertEqual(with_icon.count('class="s"'), 2)
        self.assertIn(svg._glyphs()["700"]["S"][1], letter)

    def test_dark_icon_colors_are_lifted(self):
        self.assertIn(svg.TEXT, svg.icon("Lua", 0, 0, 22))
        self.assertIn("#3178C6", svg.icon("TypeScript", 0, 0, 22))

    def test_zero_stars_and_forks_are_not_drawn(self):
        self.assertNotIn(cards.STAR, cards.narrow(REPOS[1]))
        self.assertNotIn(cards.FORK, cards.narrow(REPOS[0]))
        self.assertIn(cards.STAR, cards.narrow(REPOS[0]))

    CONFIG = {"user": "u", "orgs": ["o"], "exclude_repos": ["u/u"], "exclude_languages": ["HTML"], "languages": 5,
              "exclude_accounts": ["claude"], "extra_repos": []}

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
        self.assertEqual(got, {"rows": [["Kotlin", 75.0], ["Java", 25.0]], "other": 0, "scope": "all", "date": "2026-12-24"})
        self.assertEqual(log, "")

    def test_other_is_what_the_shown_languages_leave(self):
        got = github._shares({"A": 60, "B": 30, "C": 7, "D": 3}, 2)
        self.assertEqual(got, {"rows": [["A", 60.0], ["B", 30.0]], "other": 10.0})
        for languages in (got, {**got, "other": 0}):
            numbers = {**NUMBERS, "languages": {**NUMBERS["languages"], **languages}}
            shown = "Other" in stats.label(numbers)
            self.assertEqual(shown, bool(languages["other"]))
            self.assertEqual(stats._languages(numbers, "#ffd86b", 0, 0, 200, 30).count('class="r"'), 2 + shown)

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

    def test_notes_show_when_it_was_updated_and_fit_beside_the_languages(self):
        times = ["Last updated Dec 24, 07:05 JST.", "Updates daily around 06:00, 12:00, 18:00 JST"]
        self.assertEqual(stats._notes(NUMBERS), ["Languages: private and org repos included.", *times])
        old = {**NUMBERS, "languages": {**NUMBERS["languages"], "date": "2026-11-30"}}  # 言語だけ前回のまま
        notes = stats._notes(old)
        self.assertEqual(notes, ["Languages as of Nov 30, private and org included.", *times])
        self.assertLess(svg.measure(" ".join(times), 12), 846 - 32 * 2 - 246 - 24)  # 右の言語一覧に重ならない
        self.assertLess(max(svg.measure(note, 12) for note in notes), 390 - 22 * 2)

    def test_streaks_count_every_year_and_today_may_still_be_zero(self):
        def run(counts, first=date(2026, 1, 1)):
            got = github.streak([[(first + timedelta(days=i)).isoformat(), c] for i, c in enumerate(counts)])
            return got["current"], got["longest"]

        self.assertEqual(run([1, 1, 1, 0, 2, 5]), (2, 3))
        self.assertEqual(run([1, 1, 1, 0, 2, 5, 0]), (2, 3))  # 今日がまだ 0
        self.assertEqual(run([1, 1, 1, 0, 2, 5, 0, 0]), (0, 3))
        self.assertEqual(run([0]), (0, 0))

        def days(*rows):
            return {"totalContributions": 7, "weeks": [{"contributionDays": [{"date": d, "contributionCount": c} for d, c in rows]}]}

        year = {
            "2024-01-01T00:00:00Z": days(("2024-12-30", 1), ("2024-12-31", 1)),  # 2025 は contributions が無い年
            "2026-01-01T00:00:00Z": days(("2026-12-29", 1), ("2026-12-30", 1), ("2026-12-31", 1)),
            "2027-01-01T00:00:00Z": days(("2027-01-01", 1), ("2027-01-02", 0), ("2027-01-03", 0)),  # まだ来ていない日
        }

        def fetch(path, body):
            start = body["variables"].get("start")
            part = {"contributionCalendar": year.get(start) or days(("2026-12-31", 1), ("2027-01-01", 1), ("2027-01-02", 0))}
            if "contributionYears" in body["query"]:
                part = {"contributionYears": [2027, 2026, 2024]}
            return {"data": {"user": {"contributionsCollection": part}}}

        got = github.contributions(fetch, "u")
        self.assertEqual(got["streak"], {"current": 4, "longest": 4})
        self.assertEqual((got["total"], len(got["days"])), (7, 3))  # 合計とグラフは直近 1 年のまま

    def test_streak_paints_over_in_the_next_color_every_thirty_days(self):
        first, (second, third, *_, last) = "#ffd86b", stats.LAPS
        self.assertEqual(len({first, *stats.LAPS}), 12)

        def bar(now, most=400):
            """(今の周で点く数, その色, 下に見えている色)。"""
            drawn = stats._streak({"streak": {"current": now, "longest": most}}, first, 0, 50, 238, 36)
            cells = [(e.get("x"), e.get("fill"), e.get("class")) for e in ET.fromstring(f"<svg>{drawn}</svg>").iter("rect")]
            under, lit = [c for c in cells if not c[2]], [c for c in cells if c[2]]
            self.assertEqual(len(under), 30)
            self.assertEqual([c[0] for c in lit], [c[0] for c in under[:len(lit)]])  # 1 個目から、同じ位置に重なる
            return len(lit), lit[0][1] if lit else None, under[-1][1]

        self.assertEqual(bar(0, 0), (0, None, "#fff"))
        self.assertEqual(bar(3), (3, first, "#fff"))  # 途切れたあとは、最長が何日でも 1 周目から
        self.assertEqual(bar(30), (30, first, "#fff"))
        self.assertEqual(bar(31), (1, second, first))
        self.assertEqual(bar(60), (30, second, first))
        self.assertEqual(bar(61), (1, third, second))
        self.assertEqual(bar(360), (30, last, stats.LAPS[-2]))
        self.assertEqual(bar(361), (1, first, last))  # 使い切ったら最初の色から
        self.assertEqual(bar(391), (1, second, first))

    def test_streak_words_never_overlap(self):
        for width, size in ((238, 36), (346, 24)):
            left = svg.measure("365", size, "700") + 9 + svg.measure("day streak", 14)
            self.assertLess(left + 7, width - svg.measure("365", 14, "700") - 7 - svg.measure("longest", 14))

    def test_rolling_digits_start_and_stop_on_the_real_number(self):
        for total in ("0", "999", "2,443", "12,345"):
            drawn = stats._digits(total, 0, 0, 36, "#fff")
            columns = [re.findall(r'href="#n(\d)"', column) for column in drawn.split('class="n"')[1:]]
            digits = [c for c in total if c.isdigit()]
            self.assertEqual([c[0] for c in columns], digits)  # 動かないときと、回りはじめ
            self.assertEqual([c[-1] for c in columns], digits)  # 回りおわり
            self.assertEqual([len(set(c)) for c in columns], [10] * len(digits))

    def test_everything_that_moves_stops_for_reduced_motion(self):
        for draw in (stats.wide, stats.narrow):
            css = "".join(re.findall(r"<style>(.*?)</style>", draw(NUMBERS, "#ffd86b")))
            outside = re.sub(r"@media \(prefers-reduced-motion:no-preference\)\{(?:[^{}]*\{[^{}]*\})*\}", "", css)
            self.assertNotIn("animation:", outside)

    def test_text_outside_the_markers_is_kept(self):
        text = f"above\n{page.START}\nold\n{page.END}\nbelow\n"
        self.assertEqual(page.replace(text, "NEW"), "above\nNEW\nbelow\n")
        with self.assertRaises(ValueError):
            page.replace("no markers", "NEW")


if __name__ == "__main__":
    unittest.main()
