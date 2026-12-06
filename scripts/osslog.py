"""Rewrite the README's open-source log from the GitHub search API.

Usage: python scripts/osslog.py <github-user> README.md

Finds every pull request the user opened on repositories they don't own, merged,
open or closed, and replaces the text between the OSS-LOG markers in the README
with a table of them. Uses GITHUB_TOKEN if set (the Action provides one), but
works without it at a lower rate limit. Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
import urllib.request

START = "<!-- OSS-LOG:START -->"
END = "<!-- OSS-LOG:END -->"
MAX_ROWS = 15
BADGE = "https://bitbadges.vercel.app/badge"
STATUS = {  # PICO-8 colours
    "Merged": f'<img src="{BADGE}/Merged/83769C" alt="Merged" height="20">',
    "Open": f'<img src="{BADGE}/Open/00E436?textColor=black" alt="Open" height="20">',
    "Closed": f'<img src="{BADGE}/Closed/FF004D" alt="Closed" height="20">',
}
EMPTY = (
    "No pull requests to other projects yet. The first one is planned for "
    "[IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) / Bonsai."
)


def search(query: str, per_page: int = 100) -> dict:
    url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
        {"q": query, "per_page": per_page, "sort": "created", "order": "desc"}
    )
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "osslog"}
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def n(count: int, word: str) -> str:
    return f"**{count}** {word}{'' if count == 1 else 's'}"


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def build(user: str) -> str:
    base = f"author:{user} -user:{user}"
    prs = search(f"type:pr {base}")
    items = prs["items"]
    if not items:
        return EMPTY

    merged = search(f"type:pr is:merged {base}", per_page=1)["total_count"]
    issues = search(f"type:issue {base}", per_page=1)["total_count"]
    repos = {i["repository_url"].split("/repos/")[1] for i in items}

    lines = [
        f"{n(prs['total_count'], 'pull request')} · **{merged}** merged · "
        f"{n(len(repos), 'project')} · {n(issues, 'issue')} opened",
        "",
        "| Project | Pull request | Status | Opened |",
        "|---|---|---|---|",
    ]
    for i in items[:MAX_ROWS]:
        repo = i["repository_url"].split("/repos/")[1]
        if i["pull_request"].get("merged_at"):
            status = "Merged"
        else:
            status = "Open" if i["state"] == "open" else "Closed"
        lines.append(
            f"| [{repo}](https://github.com/{repo}) "
            f"| [#{i['number']} {cell(i['title'])}]({i['html_url']}) "
            f"| {STATUS[status]} | {i['created_at'][:10]} |"
        )
    if prs["total_count"] > MAX_ROWS:
        lines += ["", f"[All of them on GitHub](https://github.com/pulls?q=is%3Apr+{urllib.parse.quote(base)})"]
    return "\n".join(lines)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    user, path = sys.argv[1], sys.argv[2]
    with open(path, encoding="utf-8") as f:
        readme = f.read()
    if START not in readme or END not in readme:
        raise SystemExit(f"{path} has no {START} ... {END} block")
    new = re.sub(
        re.escape(START) + ".*?" + re.escape(END),
        lambda _: f"{START}\n{build(user)}\n{END}",
        readme,
        flags=re.S,
    )
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)


if __name__ == "__main__":
    main()
