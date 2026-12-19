#!/usr/bin/env python3
"""
Rebuilds every live section of the profile from GitHub:
  About stats  -> commits, pull requests, stars, best streak (all time)
  Projects     -> pinned repos (or top repos by stars), real stars/forks/language/preview
  City         -> last year's contribution calendar

Run by .github/workflows/profile.yml. Locally:
    GITHUB_USER=you GITHUB_TOKEN=ghp_... python scripts/build_all.py
"""
import os
import sys

import generate_about
import generate_city
import generate_projects
from github_data import GitHub


def main():
    user, token = os.environ.get("GITHUB_USER"), os.environ.get("GITHUB_TOKEN")
    if not (user and token):
        sys.exit("GITHUB_USER and GITHUB_TOKEN are required")

    data = GitHub(user, token).collect()   # fails loudly rather than publish wrong numbers

    generate_about.write(data["stats"])
    print("about:", ", ".join(f"{k} {v}" for k, v in data["stats"]))

    projects = [generate_projects.from_repo(i, r) for i, r in enumerate(data["projects"])]
    if not projects:
        projects = [{"slug": "next-mission", "desc": "The first public repo lands here.",
                     "stars": 0, "forks": 0, "lang": ("Code", None, "#5B6B92"),
                     "preview": "terminal", "headline": "Next mission", "url": ""}]
    generate_projects.write_cards(projects)
    print("projects:", ", ".join(p["slug"] for p in projects))

    generate_city.write(data["weeks"], live=True)
    print("city: rebuilt from", sum(len(w) for w in data["weeks"]), "days")


if __name__ == "__main__":
    main()
