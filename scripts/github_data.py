"""
Fetches everything the profile shows from the GitHub GraphQL API.

Needs GITHUB_USER and GITHUB_TOKEN (the Actions workflow provides both).
"""
import datetime as dt
import json
import urllib.request

API = "https://api.github.com/graphql"

REPO_FIELDS = """
  name description url stargazerCount forkCount isArchived isFork
  primaryLanguage { name color }
  openGraphImageUrl
"""


class GitHub:
    def __init__(self, user, token):
        self.user, self.token = user, token

    def gql(self, query, **variables):
        req = urllib.request.Request(
            API, data=json.dumps({"query": query, "variables": variables}).encode(),
            headers={"Authorization": f"Bearer {self.token}", "User-Agent": "charlie-profile"})
        with urllib.request.urlopen(req, timeout=30) as r:
            body = json.loads(r.read())
        if body.get("errors"):
            raise RuntimeError(body["errors"])
        return body["data"]

    # -------------------------------------------------------------- pieces
    def profile(self):
        q = f"""query($l:String!){{ user(login:$l){{
              createdAt
              pullRequests {{ totalCount }}
              contributionsCollection {{ contributionYears
                contributionCalendar {{ weeks {{ contributionDays {{ date contributionCount }} }} }} }}
              pinnedItems(first:6, types:REPOSITORY) {{ nodes {{ ... on Repository {{ {REPO_FIELDS} }} }} }}
            }} }}"""
        return self.gql(q, l=self.user)["user"]

    def owned_repos(self):
        q = f"""query($l:String!, $c:String){{ user(login:$l){{
              repositories(first:100, after:$c, ownerAffiliations:OWNER, isFork:false,
                           orderBy:{{field:STARGAZERS, direction:DESC}}) {{
                pageInfo {{ hasNextPage endCursor }}
                nodes {{ {REPO_FIELDS} pushedAt }} }} }} }}"""
        repos, cursor = [], None
        while True:
            page = self.gql(q, l=self.user, c=cursor)["user"]["repositories"]
            repos += page["nodes"]
            if not page["pageInfo"]["hasNextPage"]:
                return repos
            cursor = page["pageInfo"]["endCursor"]

    def year(self, y):
        start = dt.datetime(y, 1, 1).isoformat() + "Z"
        end = dt.datetime(y, 12, 31, 23, 59, 59).isoformat() + "Z"
        q = """query($l:String!, $f:DateTime!, $t:DateTime!){ user(login:$l){
              contributionsCollection(from:$f, to:$t){ totalCommitContributions
                contributionCalendar { weeks { contributionDays { date contributionCount } } } } } }"""
        return self.gql(q, l=self.user, f=start, t=end)["user"]["contributionsCollection"]

    # -------------------------------------------------------------- all
    def collect(self):
        p = self.profile()
        repos = self.owned_repos()

        commits, all_days = 0, {}
        for y in p["contributionsCollection"]["contributionYears"]:
            c = self.year(y)
            commits += c["totalCommitContributions"]
            for w in c["contributionCalendar"]["weeks"]:
                for d in w["contributionDays"]:
                    all_days[d["date"]] = d["contributionCount"]

        best = run = 0
        for day in sorted(all_days):
            run = run + 1 if all_days[day] else 0
            best = max(best, run)

        last_year = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]]
                     for w in p["contributionsCollection"]["contributionCalendar"]["weeks"]]

        pinned = [r for r in p["pinnedItems"]["nodes"] if r]
        if pinned:
            showcase = pinned[:4]
        else:
            own = [r for r in repos if r["name"].lower() != self.user.lower() and not r["isArchived"]]
            own.sort(key=lambda r: (r["stargazerCount"], r.get("pushedAt") or ""), reverse=True)
            showcase = own[:4]

        return {
            "stats": [
                ("Commits", commits),
                ("Pull reqs", p["pullRequests"]["totalCount"]),
                ("Stars", sum(r["stargazerCount"] for r in repos)),
                ("Best streak", f"{best}D"),
            ],
            "weeks": last_year,
            "projects": showcase,
        }
