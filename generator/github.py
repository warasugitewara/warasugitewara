"""GitHub から、草・リポジトリ・言語の数字を集める。

言語は、本人と org のリポジトリを private も含めて合計する。外へ出すのは合計した比率だけで、
リポジトリの名前や内訳は、返り値にもログにもエラー文にも入れない（ログも公開されるため）。
"""
import base64
import json
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone

API = "https://api.github.com"
JST = timezone(timedelta(hours=9))
_CALENDAR = "contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }"
CALENDAR = f"query($user: String!) {{ user(login: $user) {{ contributionsCollection {{ {_CALENDAR} }} }} }}"
CALENDAR_OF = f"""query($user: String!, $start: DateTime!, $end: DateTime!) {{ user(login: $user) {{
  contributionsCollection(from: $start, to: $end) {{ {_CALENDAR} }}
}} }}"""

YEARS = "query($user: String!) { user(login: $user) { contributionsCollection { contributionYears } } }"
_REPO = "(maxRepositories: 100) { repository { nameWithOwner isPrivate } }"
JOINED = f"""query($user: String!, $start: DateTime!, $end: DateTime!) {{ user(login: $user) {{
  contributionsCollection(from: $start, to: $end) {{
    commitContributionsByRepository{_REPO} pullRequestContributionsByRepository{_REPO}
  }}
}} }}"""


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
            if error.code == 409:  # 空のリポジトリ
                return []
            raise Unreadable(f"HTTP {error.code}") from None
        except (urllib.error.URLError, TimeoutError, ValueError):
            raise Unreadable("つながりませんでした") from None

    return fetch


def avatar(fetch, user, size=168):
    """アイコンの画像を data URI で返す。"""
    url = fetch(f"/users/{user}")["avatar_url"]
    request = urllib.request.Request(f"{url}{'&' if '?' in url else '?'}s={size}", headers={"User-Agent": "profile-generator"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            kind, data = response.headers.get_content_type(), response.read(200_001)
    except (urllib.error.URLError, TimeoutError):
        raise Unreadable("つながりませんでした") from None
    if kind not in ("image/png", "image/jpeg", "image/gif", "image/webp") or len(data) > 200_000:
        raise Unreadable("画像ではないか、大きすぎます")
    return f"data:{kind};base64,{base64.b64encode(data).decode()}"


def _days(calendar):
    return [[day["date"], day["contributionCount"]] for week in calendar["weeks"] for day in week["contributionDays"]]


def _years(fetch, user):
    return _ask(fetch, YEARS, user=user)["contributionsCollection"]["contributionYears"]


def _span(year):
    return {"start": f"{year}-01-01T00:00:00Z", "end": f"{year}-12-31T23:59:59Z"}


def contributions(fetch, user):
    """本人が関わった全部のリポジトリ（org や他の人のものも）の合計。private は、
    GitHub の設定でプロフィールに含めている分が入る。連続日数だけは、最初の年からの全部で数える。"""
    calendar = _ask(fetch, CALENDAR, user=user)["contributionsCollection"]["contributionCalendar"]
    days = _days(calendar)
    every = {}
    for year in _years(fetch, user):
        every |= _days(_ask(fetch, CALENDAR_OF, user=user, **_span(year))["contributionsCollection"]["contributionCalendar"])
    # 年ごとに聞くと年末までの 0 の日も返るので、直近 1 年の最後の日（GitHub の今日）で切る
    every = sorted((every | dict(days)).items())
    return {
        "total": calendar["totalContributions"],
        "days": days,
        "streak": streak([row for row in every if row[0] <= days[-1][0]]),
    }


def streak(days):
    """contributions が 1 つ以上ある日が続いた日数の、今と最長。
    最後の日は GitHub の今日で、まだ終わっていない。0 でも途切れたとは数えず、前の日までの日数にする。"""
    longest = current = before = 0
    last = None
    for name, count in days:
        day = date.fromisoformat(name)
        if last and day - last != timedelta(days=1):  # contributions が無い年は返ってこない
            current = 0
        last, before = day, current
        current = current + 1 if count else 0
        longest = max(longest, current)
    return {"current": current or before, "longest": longest}


def _pages(fetch, path):
    page = 1
    while True:
        items = fetch(f"{path}&per_page=100&page={page}")
        yield from items
        if len(items) < 100:
            return
        page += 1


def _commits(fetch, repo, config, today, by=""):
    """直近 365 日に、既定のブランチに入ったコミットの数。数え方は org-stats と同じ:
    マージと、bot・AI のアカウントが作成者のものは数えず、アカウントに結びつかないものは数える。
    by を渡すと、その人が作成者のものだけを数える。"""
    since = today - timedelta(days=364)
    start = datetime(since.year, since.month, since.day, tzinfo=JST).astimezone(timezone.utc)
    skip = {name.lower() for name in config["exclude_accounts"]}
    count = 0
    for commit in _pages(fetch, f"/repos/{repo}/commits?since={start:%Y-%m-%dT%H:%M:%SZ}" + (f"&author={by}" if by else "")):
        author = commit["author"]
        if len(commit["parents"]) > 1 or author and (author.get("type") == "Bot" or author["login"].lower() in skip):
            continue
        day = datetime.fromisoformat(commit["commit"]["author"]["date"].replace("Z", "+00:00")).astimezone(JST).date()
        count += since <= day <= today
    return count


def _ask(fetch, query, **variables):
    answer = fetch("/graphql", {"query": query, "variables": variables})
    if answer.get("errors"):
        raise Unreadable("GraphQL のエラー")
    return answer["data"]["user"]


def _joined(fetch, user):
    """これまでにコミットか PR をした、公開リポジトリの名前。年ごとに聞いて全部を合わせる。"""
    names = set()
    for year in _years(fetch, user):
        got = _ask(fetch, JOINED, user=user, **_span(year))["contributionsCollection"]
        names |= {
            row["repository"]["nameWithOwner"]
            for rows in got.values() for row in rows if not row["repository"]["isPrivate"]
        }
    return names


def candidates(fetch, config, today=None):
    """関わっている公開リポジトリの全部を、star の多い順、同じならコミットの多い順、それも同じなら A-Z で返す。

    本人のもの（フォークは除く）、org のもの、本人のコミットが既定のブランチに入っている他の人のもの。
    他の人のものは、コミットの数を本人の分だけにする。
    """
    today, user = today or datetime.now(JST).date(), config["user"]
    skip = {name.lower() for name in config["exclude_repos"]}
    found = {repo["full_name"]: repo for repo in _pages(fetch, f"/users/{user}/repos?type=owner")}
    for org in config["orgs"]:
        found |= {repo["full_name"]: repo for repo in _pages(fetch, f"/orgs/{org}/repos?type=public")}
    home = {name.lower() for name in (user, *config["orgs"])}
    for name in sorted(_joined(fetch, user) | set(config["extra_repos"])):
        if name.split("/")[0].lower() not in home and fetch(f"/repos/{name}/commits?author={user}&per_page=1"):
            found[name] = fetch(f"/repos/{name}")
    rows = []
    for name, repo in found.items():
        mine = name.split("/")[0].lower() in home
        if repo["private"] or name.lower() in skip or mine and repo["fork"]:
            continue
        rows.append({
            "name": repo["name"] if repo["owner"]["login"] == user else name,
            "url": repo["html_url"], "about": (repo["description"] or "").strip(), "language": repo["language"] or "",
            "stars": repo["stargazers_count"], "forks": repo["forks_count"],
            "commits": _commits(fetch, name, config, today, by="" if mine else user),
        })
    return sorted(rows, key=lambda row: (-row["stars"], -row["commits"], row["name"].lower()))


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
    rows = [[name, round(size * 100 / whole, 1)] for name, size in ranked]
    # 見えている数字を足して 100 になるように、残りは引き算で出す
    other = max(0, round(100 - sum(share for _, share in rows), 1)) if len(sizes) > most else 0
    return {"rows": rows, "other": other}


def languages(config, clients, saved, today=None):
    """{"rows", "other", "scope", "date"}。clients は {"user", "org", "public"}。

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
        return {**_shares(result, config["languages"]), "scope": "all", "date": today}
    print(f"::warning::言語の数字を新しくできませんでした（{'、'.join(problems)}）")
    if saved and saved["scope"] == "all":
        return saved
    result = {}
    _add(clients["public"], f"/users/{config['user']}/repos?type=owner", config, result, need_private=False)
    for org in config["orgs"]:
        _add(clients["public"], f"/orgs/{org}/repos?type=public", config, result, need_private=False)
    return {**_shares(result, config["languages"]), "scope": "public", "date": today}
