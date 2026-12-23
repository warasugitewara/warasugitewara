"""モニターに出す草。Actions の GITHUB_TOKEN で読める、公開の分だけを使う。"""
import json
import urllib.error
import urllib.request

QUERY = """query($user: String!) {
  user(login: $user) { contributionsCollection { contributionCalendar { weeks { contributionDays { contributionCount } } } } }
}"""


def daily_counts(user, token):
    """日曜始まりの日ごとの数。取れなければ None（モニターは元の絵のまま）。"""
    if not token:
        return None
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"user": user}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-generator"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            weeks = json.load(response)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        return [day["contributionCount"] for week in weeks for day in week["contributionDays"]]
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, TypeError) as error:
        print(f"::warning::草を読めなかったので、モニターは元の絵のままにします ({type(error).__name__})")
        return None
