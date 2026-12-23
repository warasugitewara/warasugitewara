"""GitHub から、草と言語の数字を集める。

言語は、本人と org のリポジトリを private も含めて合計する。外へ出すのは合計した比率だけで、
リポジトリの名前や内訳は、返り値にもログにもエラー文にも入れない（ログも公開されるため）。
"""
import json
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.github.com"
JST = timezone(timedelta(hours=9))
CALENDAR = """query($user: String!) { user(login: $user) { contributionsCollection { contributionCalendar {
  totalContributions weeks { contributionDays { date contributionCount } }
} } } }"""


class Unreadable(Exception):
    """リポジトリ名を含まない、ログに出してよい理由。"""


def client(token):
    """GET（body があれば POST）して JSON を返す関数。"""
    def fetch(path, body=None):
        request = urllib.request.Request(
            API + path,
            data=json.dumps(body).encode() if body else None,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "User-Agent": "profile-generator",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise Unreadable(f"HTTP {error.code}") from None
        except (urllib.error.URLError, TimeoutError, ValueError):
            raise Unreadable("つながりませんでした") from None

    return fetch


def contributions(fetch, user):
    """本人が関わった全部のリポジトリ（org や他の人のものも）の合計。private は、
    GitHub の設定でプロフィールに含めている分が入る。"""
    answer = fetch("/graphql", {"query": CALENDAR, "variables": {"user": user}})
    if answer.get("errors"):
        raise Unreadable("GraphQL のエラー")
    calendar = answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return {
        "total": calendar["totalContributions"],
        "days": [[day["date"], day["contributionCount"]] for week in calendar["weeks"] for day in week["contributionDays"]],
    }


def _repos(fetch, path):
    page = 1
    while True:
        items = fetch(f"{path}&per_page=100&page={page}")
        yield from items
        if len(items) < 100:
            return
        page += 1


def _add(fetch, path, config, sizes, need_private):
    """path で並ぶリポジトリの言語を sizes に足す。"""
    repos = [repo for repo in _repos(fetch, path) if not repo["fork"]]
    # 権限の足りない鍵はエラーにならず、公開の分だけを返してくる。それを全部だと思わないように確かめる
    if need_private and not any(repo["private"] for repo in repos):
        raise Unreadable("private が読めません")
    for repo in repos:
        if repo["full_name"] in config["exclude_repos"]:
            continue
        for name, size in fetch(f"/repos/{repo['full_name']}/languages").items():
            if name not in config["exclude_languages"]:
                sizes[name] = sizes.get(name, 0) + size


def _shares(sizes, most):
    whole = sum(sizes.values()) or 1
    ranked = sorted(sizes.items(), key=lambda item: (-item[1], item[0]))[:most]
    return [[name, round(size * 100 / whole, 1)] for name, size in ranked]


def languages(config, clients, saved, today=None):
    """{"rows", "scope", "date"}。clients は {"user", "org", "public"}。

    全部を読めたときだけ数字を入れ替える。読めなければ前回の数字のまま、それも無ければ公開の分だけ。
    """
    today = today or datetime.now(JST).date().isoformat()
    result, problems = {}, []
    sources = [("本人の分", clients["user"], "/user/repos?affiliation=owner")]
    sources += [("org の分", clients["org"], f"/orgs/{org}/repos?type=all") for org in config["orgs"]]
    for label, fetch, path in sources:
        try:
            if fetch is None:
                raise Unreadable("鍵がありません")
            _add(fetch, path, config, result, need_private=True)
        except Unreadable as reason:
            problems.append(f"{label}: {reason}")
    if not problems:
        return {"rows": _shares(result, config["languages"]), "scope": "all", "date": today}
    print(f"::warning::言語の数字を新しくできませんでした（{'、'.join(problems)}）")
    if saved and saved["scope"] == "all":
        return saved
    result = {}
    _add(clients["public"], f"/users/{config['user']}/repos?type=owner", config, result, need_private=False)
    for org in config["orgs"]:
        _add(clients["public"], f"/orgs/{org}/repos?type=public", config, result, need_private=False)
    return {"rows": _shares(result, config["languages"]), "scope": "public", "date": today}
