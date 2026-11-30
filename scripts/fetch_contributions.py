"""Scrape the public contribution calendar (no token needed) and derive stats.

Writes data/contributions.json with every day plus: total, current streak,
longest streak, best day and monthly totals.

Usage:
    python scripts/fetch_contributions.py [username]
"""
import json
import os
import re
import sys
from collections import OrderedDict
from datetime import date, timedelta
from pathlib import Path

import requests
from bs4 import BeautifulSoup

USERNAME = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GH_USER", "RAJVYAS72002")).strip()
OUT = Path("data/contributions.json")

# Rough counts for each level, used only if GitHub stops shipping tooltips
LEVEL_FALLBACK = {0: 0, 1: 1, 2: 3, 3: 6, 4: 10}


def fetch_html(user: str) -> str:
    url = f"https://github.com/users/{user}/contributions"
    resp = requests.get(
        url,
        headers={"User-Agent": "profile-readme-bot", "X-Requested-With": "XMLHttpRequest"},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.text


def parse(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    tooltips = {}
    for tip in soup.find_all("tool-tip"):
        target = tip.get("for")
        text = tip.get_text(" ", strip=True)
        if not target:
            continue
        if text.lower().startswith("no contribution"):
            tooltips[target] = 0
        else:
            m = re.match(r"([\d,]+)\s+contribution", text)
            if m:
                tooltips[target] = int(m.group(1).replace(",", ""))

    days = []
    for td in soup.select("td.ContributionCalendar-day[data-date]"):
        level = int(td.get("data-level", 0))
        count = tooltips.get(td.get("id"))
        if count is None:
            count = LEVEL_FALLBACK.get(level, 0)
        days.append({"date": td["data-date"], "count": count, "level": level})
    days.sort(key=lambda d: d["date"])
    if not days:
        raise SystemExit("no contribution cells found - GitHub markup may have changed")
    return days


def stats(days: list[dict]) -> dict:
    today = date.today().isoformat()
    days = [d for d in days if d["date"] <= today]

    longest = run = 0
    for d in days:
        run = run + 1 if d["count"] > 0 else 0
        longest = max(longest, run)

    # Current streak: today may still be empty, so start from yesterday then
    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["count"] > 0:
        current += 1
        idx -= 1

    best = max(days, key=lambda d: d["count"])
    months: "OrderedDict[str, int]" = OrderedDict()
    for d in days:
        months[d["date"][:7]] = months.get(d["date"][:7], 0) + d["count"]

    return {
        "total": sum(d["count"] for d in days),
        "current_streak": current,
        "longest_streak": longest,
        "best_day": {"date": best["date"], "count": best["count"]},
        "active_days": sum(1 for d in days if d["count"] > 0),
        "months": months,
    }


def main() -> None:
    days = parse(fetch_html(USERNAME))
    payload = {"user": USERNAME, "updated": date.today().isoformat(), "days": days, "stats": stats(days)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    s = payload["stats"]
    print(
        f"{USERNAME}: {len(days)} days, {s['total']} contributions, "
        f"streak {s['current_streak']} (best {s['longest_streak']})"
    )


if __name__ == "__main__":
    main()
