"""GitHub から、草・リポジトリ・言語の数字を集める。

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


def _pages(fetch, path):
    page = 1
    while True:
        items = fetch(f"{path}&per_page=100&page={page}")
        yield from items
        if len(items) < 100:
            return
        page += 1


def _commits(fetch, repo, config, today):
    """直近 365 日に、既定のブランチに入ったコミットの数。数え方は org-stats と同じ:
    マージと、bot・AI のアカウントが作成者のものは数えず、アカウントに結びつかないものは数える。"""
    since = today - timedelta(days=364)
    start = datetime(since.year, since.month, since.day, tzinfo=JST).astimezone(timezone.utc)
    skip = {name.lower() for name in config["exclude_accounts"]}
    count = 0
    try:
        for commit in _pages(fetch, f"/repos/{repo}/commits?since={start:%Y-%m-%dT%H:%M:%SZ}"):
            author = commit["author"]
            if len(commit["parents"]) > 1 or author and (author.get("type") == "Bot" or author["login"].lower() in skip):
                continue
            day = datetime.fromisoformat(commit["commit"]["author"]["date"].replace("Z", "+00:00")).astimezone(JST).date()
            count += since <= day <= today
    except Unreadable as reason:
        if str(reason) != "HTTP 409":  # 409 は空のリポジトリ
            raise
    return count


def top_repos(fetch, config, today=None):
    """カードにする公開リポジトリ。star の多い順、同じならコミットの多い順、それも同じなら A-Z。"""
    today = today or datetime.now(JST).date()
    found = [
        {
            "name": repo["name"], "url": repo["html_url"], "about": (repo["description"] or "").strip(),
            "language": repo["language"] or "", "stars": repo["stargazers_count"], "forks": repo["forks_count"],
            "commits": _commits(fetch, repo["full_name"], config, today),
        }
        for repo in _pages(fetch, f"/users/{config['user']}/repos?type=owner")
        if not repo["private"] and not repo["fork"] and repo["full_name"] not in config["exclude_repos"]
    ]
    return sorted(found, key=lambda repo: (-repo["stars"], -repo["commits"], repo["name"].lower()))[: config["cards"]]


def _add(fetch, path, config, sizes, need_private):
    """path で並ぶリポジトリの言語を sizes に足す。"""
    repos = [repo for repo in _pages(fetch, path) if not repo["fork"]]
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
