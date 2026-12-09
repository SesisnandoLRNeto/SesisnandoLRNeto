"""Render GitHub stats cards as SVG from a GraphQL JSON reply.

Usage: gh api graphql -F login=USER -f query="$(cat scripts/query.graphql)" | python3 scripts/stats.py OUT_DIR
"""
import json, os, sys
from collections import Counter
from datetime import date

BG, BORDER, TITLE, TEXT, MUTED, ACCENT = "#0d1117", "#30363d", "#58a6ff", "#c9d1d9", "#8b949e", "#f78166"
W, H = 360, 170
FONT = "font-family='Segoe UI,Ubuntu,Helvetica,Arial,sans-serif'"


def card(title, body):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' viewBox='0 0 {W} {H}'>"
            f"<rect x='0.5' y='0.5' width='{W-1}' height='{H-1}' rx='6' fill='{BG}' stroke='{BORDER}'/>"
            f"<text x='20' y='32' fill='{TITLE}' font-size='16' font-weight='600' {FONT}>{title}</text>"
            f"{body}</svg>")


def stats_card(u):
    cc = u["contributionsCollection"]
    stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
    rows = [("Contributions (last year)", cc["contributionCalendar"]["totalContributions"]),
            ("Commits (last year)", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
            ("Pull requests", u["pullRequests"]["totalCount"]),
            ("Public repos", u["repositories"]["totalCount"]),
            ("Stars earned", stars)]
    body = "".join(
        f"<text x='20' y='{62+i*22}' fill='{TEXT}' font-size='13' {FONT}>{k}</text>"
        f"<text x='{W-20}' y='{62+i*22}' fill='{TEXT}' font-size='13' font-weight='600' text-anchor='end' {FONT}>{v}</text>"
        for i, (k, v) in enumerate(rows))
    return card("GitHub Stats", body)


def streak_card(u):
    days = [d for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    days = [d for d in days if d["date"] <= date.today().isoformat()]
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    current = 0
    for i, d in enumerate(reversed(days)):
        if d["contributionCount"]:
            current += 1
        elif i > 0:  # today without contributions does not break the streak yet
            break
    active = sum(1 for d in days if d["contributionCount"])
    cols = [("Current streak", current), ("Longest streak", longest), ("Active days", active)]
    body = "".join(
        f"<text x='{60+i*120}' y='95' fill='{ACCENT if i == 0 else TEXT}' font-size='28' font-weight='700' text-anchor='middle' {FONT}>{v}</text>"
        f"<text x='{60+i*120}' y='122' fill='{MUTED}' font-size='12' text-anchor='middle' {FONT}>{k}</text>"
        for i, (k, v) in enumerate(cols))
    body += f"<text x='20' y='{H-14}' fill='{MUTED}' font-size='11' {FONT}>Last 12 months, in days</text>"
    return card("Streak", body)


def langs_card(u):
    size, color = Counter(), {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            size[e["node"]["name"]] += e["size"]
            color[e["node"]["name"]] = e["node"]["color"] or MUTED
    top = size.most_common(6)
    total = sum(s for _, s in top) or 1
    x, bar = 20, ""
    for name, s in top:
        w = (W - 40) * s / total
        bar += f"<rect x='{x:.1f}' y='48' width='{w:.1f}' height='8' fill='{color[name]}'/>"
        x += w
    items = "".join(
        f"<circle cx='{26+(i%2)*165}' cy='{82+(i//2)*24}' r='5' fill='{color[n]}'/>"
        f"<text x='{38+(i%2)*165}' y='{86+(i//2)*24}' fill='{TEXT}' font-size='12' {FONT}>{n} {100*s/total:.1f}%</text>"
        for i, (n, s) in enumerate(top))
    return card("Top Languages", f"<clipPath id='c'><rect x='20' y='48' width='{W-40}' height='8' rx='4'/></clipPath><g clip-path='url(#c)'>{bar}</g>{items}")


def main():
    out = sys.argv[1]
    u = json.load(sys.stdin)["data"]["user"]
    os.makedirs(out, exist_ok=True)
    for name, fn in (("stats", stats_card), ("streak", streak_card), ("langs", langs_card)):
        with open(os.path.join(out, f"{name}.svg"), "w") as f:
            f.write(fn(u))


if __name__ == "__main__":
    main()
